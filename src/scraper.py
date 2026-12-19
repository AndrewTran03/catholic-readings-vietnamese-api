"""Core Vietnamese Catholic Mass readings scraper (US-aligned ktcgkpv.org primary + thanhlinh.net backup).

Uses only `requests` and `beautifulsoup4` (no Playwright, SQL, or ORM dependencies).
"""

import calendar
import json
import os
import re
import time
from datetime import date, datetime, timedelta
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, NamedTuple, Optional, Sequence, Tuple
from zoneinfo import ZoneInfo

import requests
from bs4 import BeautifulSoup, Comment, NavigableString, Tag

PROJECT_ROOT = Path(__file__).resolve().parents[1]
READINGS_DIR = PROJECT_ROOT / "readings"
INDEX_FILE = READINGS_DIR / "index.json"
BIBLE_BOOKS_FILE = PROJECT_ROOT / "mappings" / "bible_books.json"
OVERRIDES_FILE = PROJECT_ROOT / "src" / "overrides.json"

KTCG_URL = "https://ktcgkpv.org/readings/mass-reading"
THANHLINH_BASE = "https://thanhlinh.net"
API_BASE = "https://andrewtran03.github.io/catholic-readings-vietnamese-api"
USER_AGENT = (
    "Mozilla/5.0 (compatible; CatholicReadingsVietnameseAPI/1.0; "
    "+https://github.com/AndrewTran03/catholic-readings-vietnamese-api)"
)

VIETNAM_TZ = ZoneInfo("Asia/Ho_Chi_Minh")
REQUEST_TIMEOUT = 20
REQUEST_DELAY = 0.2
MAX_RETRIES = 4
MAX_CONSECUTIVE_404 = 15
MAX_CONSECUTIVE_FUTURE_YEAR = 25


class ReadingSlot(NamedTuple):
    reading: str
    reading_text: str
    psalm: str
    psalm_refrain: str
    psalm_text: str


# Maps Easter Vigil / regular reading slot (1..7) -> ReadingSlot keys.
READING_SLOTS: Dict[int, ReadingSlot] = {
    1: ReadingSlot("firstReading", "firstReadingText", "psalm", "psalmRefrain", "psalmText"),
    2: ReadingSlot("secondReading", "secondReadingText", "secondPsalm", "secondPsalmRefrain", "secondPsalmText"),
    3: ReadingSlot("thirdReading", "thirdReadingText", "thirdPsalm", "thirdPsalmRefrain", "thirdPsalmText"),
    4: ReadingSlot("fourthReading", "fourthReadingText", "fourthPsalm", "fourthPsalmRefrain", "fourthPsalmText"),
    5: ReadingSlot("fifthReading", "fifthReadingText", "fifthPsalm", "fifthPsalmRefrain", "fifthPsalmText"),
    6: ReadingSlot("sixthReading", "sixthReadingText", "sixthPsalm", "sixthPsalmRefrain", "sixthPsalmText"),
    7: ReadingSlot("seventhReading", "seventhReadingText", "seventhPsalm", "seventhPsalmRefrain", "seventhPsalmText"),
}
CITATION_FIELDS: Tuple[str, ...] = (
    "firstReading",
    "psalm",
    "secondReading",
    "secondPsalm",
    "thirdReading",
    "thirdPsalm",
    "fourthReading",
    "fourthPsalm",
    "fifthReading",
    "fifthPsalm",
    "sixthReading",
    "sixthPsalm",
    "seventhReading",
    "seventhPsalm",
    "epistle",
    "gospelAcclamation",
    "gospel",
)
PRIMARY_READING_KEYS: Tuple[str, ...] = tuple(READING_SLOTS[1]) + (
    READING_SLOTS[2].reading,
    READING_SLOTS[2].reading_text,
)
ADDITIONAL_READING_KEYS: Tuple[str, ...] = (
    (READING_SLOTS[2].psalm, READING_SLOTS[2].psalm_refrain, READING_SLOTS[2].psalm_text)
    + tuple(k for slot in range(3, 8) for k in READING_SLOTS[slot])
    + ("epistle", "epistleText")
)
CLOSING_READING_KEYS: Tuple[str, ...] = ("gospelAcclamation", "gospelAcclamationText", "gospel", "gospelText")
ROMAN_TO_INT: Dict[str, int] = {
    "I": 1,
    "1": 1,
    "II": 2,
    "2": 2,
    "III": 3,
    "3": 3,
    "IV": 4,
    "4": 4,
    "V": 5,
    "5": 5,
    "VI": 6,
    "6": 6,
    "VII": 7,
    "7": 7,
}
KTCG_SEASONS = {
    "ADV": "Advent",
    "CHR": "Christmas",
    "LEN": "Lent",
    "EAS": "Easter",
    "PAS": "Easter",
    "ORD": "Ordinary Time",
}
VIET_SEASONS = (
    ("mùa vọng", "Advent"),
    ("mùa giáng sinh", "Christmas"),
    ("mùa chay", "Lent"),
    ("mùa phục sinh", "Easter"),
    ("mùa thường niên", "Ordinary Time"),
)

DATE_DMY_RE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")
USCCB_DATE_RE = re.compile(
    r"bible\.usccb\.org/bible/readings/(\d{2})(\d{2})(\d{2})?(?:-[A-Za-z0-9-]+)?\.cfm",
    re.I,
)
THANHLINH_SHIFTED_SUBHEADING_END = date(2025, 10, 15)
SLUG_RE = re.compile(r"/loi-chua-(\d+)\b")
CF_PREFIX_RE = re.compile(r"^(?:x\.|cf\.|(?:x|cf)\s+|(?:x|cf)(?=[1-3]\s*[A-Za-zĐđ]))\s*", re.I)
BOOK_TOKEN_RE = re.compile(r"^((?:[1-3]\s*)?[A-Za-zĐđÔôƠơƯưĂăÂâÊêà-ỹ]+\.?)(?=\s*\d|\s*$)")
CHAPTER_SPLIT_RE = re.compile(r"\s+(?=\d)")
CHAPTER_NUM_RE = re.compile(r"(\d+)")
YEAR_TAG_RE = re.compile(
    r"^(?:\(\s*Năm\s+(?:I{1,2}|[ABC]|chẵn|lẻ)\s*\)|Năm\s+(?:I{1,2}|[ABC]|chẵn|lẻ)\b)\s*[:.\-–]?\s*",
    re.I,
)
DOUBLED_NUM_RE = re.compile(r"^([1-3])\s+\1\s+(?=[A-ZĐ])")

_READING_PREFIX = r"(?:Bài\s+Đọc|Đọc\s+Bài)"
NUMBERED_READING_RE = re.compile(
    rf"^{_READING_PREFIX}\s*(VII|VI|IV|III|II|I|V|[1-7])(?!\w)\s*[:.\-–]?\s*(.*)$",
    re.I,
)
FIRST_READING_RE = re.compile(rf"^{_READING_PREFIX}\s*(?:I|1)(?!\w)\s*[:.\-–]?\s*(.*)$", re.I)
BARE_READING_RE = re.compile(rf"^{_READING_PREFIX}\s*:\s*(.*)$", re.I)
EPISTLE_RE = re.compile(r"^(?:Bài\s+Đọc\s+)?(?:Thánh\s+Thư|Thư\s+Thánh\s+Phao[\-\s]?lô)\s*[:.\-–]?\s*(.*)$", re.I)
PSALM_HEADER_RE = re.compile(r"^(?:Thánh\s+Vịnh\s+)?Đáp\s+Ca(?:\s*[:.\-–]\s*(.*)|\s+(?=[^\n]*\d)(.*)|\s*)$", re.I)
REFRAIN_RE = re.compile(r"^(?:Đáp|R\.)\s*:?\s*(.+)$", re.I)
ALT_PSALM_RE = re.compile(r"^Hoặc(?:\s*\([^)]*\))?\s*:\s*(?:Tv|Is|Xh|Lc|Đn|1\s*Sm|1\s*Sb|Gc|Kh)\b", re.I)
ALT_ALLELUIA_RE = re.compile(r"^Hoặc\s+đọc\s*:?\s*Alleluia\.?$", re.I)
ALT_READING_RE = re.compile(r"^Hoặc(?:\s*\([^)]*\))?(?:\s+(?:đọc|bài)\b|\s*:)", re.I)
SEQUENCE_RE = re.compile(r"^Ca\s+Tiếp\s+Liên\b", re.I)
_ACCL_LABEL = r"(?:Câu\s+Xướng\s+Trước\s+(?:Phúc\s+Âm|Tin\s+Mừng)|Tung\s+Hô\s+(?:Tin\s+Mừng|Phúc\s+Âm))"
ACCL_VERSE_RE = re.compile(rf"^{_ACCL_LABEL}\s*[:.\-–]?\s*(.*)$", re.I)
ALLELUIA_HEADER_RE = re.compile(
    rf"^(?:Alleluia|Hal[eê]luia)(?:\s+hoặc\s+{_ACCL_LABEL})?"
    r"(?:\s*:\s*(.*)|\s*[.\-–—]\s*(?=[^\n]*\d)(.*)|\s+(?=[^\n]*\d)(.*)|\s*)$",
    re.I,
)
ALLELUIA_BODY_RE = re.compile(
    r"^(?:Alleluia|Hal[eê]luia)\s*(?:[,!.]+|[-–—]\s*(?:(?:Alleluia|Hal[eê]luia)\b|[^\n\d]+$))",
    re.I,
)
PROCESSION_RE = re.compile(r"^Công\s+bố\s+Tin\s+Mừng\b", re.I)
GOSPEL_HEADER_RE = re.compile(
    r"^(?:Phúc\s+Âm|Tin\s+Mừng|Bài\s+Thương\s+Khó)(?:\s+Năm\s+[ABC])?"
    r"(?:\s*:\s*(.*)|\s+((?:[1-3]\s*)?[A-ZĐ][a-zA-ZđĐà-ỹ\.]{0,5}\s*\d.*))$",
    re.I,
)
SEPARATOR_RE = re.compile(r"^(?:\+{3,}|[-–—\s]{5,}|\*{3,}|={3,})$")
NAMED_MASS_HEADER_RE = re.compile(
    r"^(?:Thánh\s+)?(Lễ\s+(?:Vọng|Nửa\s+Đêm|Ban\s+Đêm|Rạng\s+Đông|Ban\s+Ngày|Chính\s+Ngày))\b",
    re.I,
)
DAY_MASS_NAME_RE = re.compile(r"^Lễ\s+(?:Ban\s+Ngày|Chính\s+Ngày)\b", re.I)
SECONDARY_MASS_RE = re.compile(
    r"^(?:Lễ\s+Nửa\s+Đêm|Lễ\s+Rạng\s+Đông|Lễ\s+Ban\s+Ngày|Lễ\s+Chính\s+Ngày|Ngày\s+M[ồu]ng\s+\d+\s+Tết|Thánh\s+Lễ\s+Cầu\s+Cho)\b",
    re.I,
)
BLOCK_TAGS = ("p", "h2", "h3", "h4", "h5", "h6", "div", "blockquote", "li")


def easter_sunday(year: int) -> date:
    """Compute Gregorian Easter Sunday using the Anonymous Gregorian Computus."""
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    ell = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * ell) // 451
    month, day = divmod(h + ell - 7 * m + 114, 31)
    return date(year, month, day + 1)


def is_holy_week(target_date: date) -> bool:
    """Return True for Palm Sunday (Easter - 7) through Holy Saturday / Easter Vigil (Easter - 1)."""
    easter = easter_sunday(target_date.year)
    return (easter - timedelta(days=7)) <= target_date <= (easter - timedelta(days=1))


def normalize_d(text: str) -> str:
    """Fold U+00D0/U+00F0 (Icelandic Eth) to proper Vietnamese U+0110/U+0111 ('Đ'/'đ')."""
    return text.replace("\u00d0", "\u0110").replace("\u00f0", "\u0111")


def clean_line(text: str) -> str:
    cleaned = re.sub(r"[ \t\r\u00a0]+", " ", normalize_d(text)).strip()
    cleaned = re.sub(r"\s+([,.;:!?])", r"\1", cleaned)
    cleaned = re.sub(r"([“\"(\[{])\s+", r"\1", cleaned)
    cleaned = re.sub(r"\s+([”\")\]}])", r"\1", cleaned)
    return cleaned


@lru_cache(maxsize=1)
def load_book_indexes(path: Path = BIBLE_BOOKS_FILE) -> Dict[str, Dict[str, Dict[str, Any]]]:
    """Load `mappings/bible_books.json` into lookup dicts keyed by normalized alias per source."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    usccb_map: Dict[str, Dict[str, Any]] = {}
    ktcg_map: Dict[str, Dict[str, Any]] = {}
    thanhlinh_map: Dict[str, Dict[str, Any]] = {}

    def key(token: str) -> str:
        return re.sub(r"\s+", " ", normalize_d(token).strip().rstrip(".")).casefold()

    for book in raw["books"]:
        for alias in [book["usccb"]["name"], *book["usccb"]["aliases"]]:
            usccb_map[key(alias)] = book
        ktcg_abbr = book["ktcgkpv"]["abbr"]
        ktcg_map[key(ktcg_abbr)] = book
        ktcg_map[key(ktcg_abbr.replace(" ", ""))] = book
        for alias in [book["thanhlinh"]["abbr"], *book["thanhlinh"]["aliases"], ktcg_abbr]:
            thanhlinh_map[key(alias)] = book
            thanhlinh_map[key(alias.replace(" ", ""))] = book

    return {"usccb": usccb_map, "ktcgkpv": ktcg_map, "thanhlinh": thanhlinh_map}


def resolve_book(citation: str, source: str = "thanhlinh") -> Optional[Dict[str, Any]]:
    """Resolve a scripture citation's book name/abbreviation (including multi-word USCCB names)."""
    text = CF_PREFIX_RE.sub("", normalize_d(citation).strip())
    if not text:
        return None
    idx = load_book_indexes()

    def lookup(raw_token: str) -> Optional[Dict[str, Any]]:
        token_key = re.sub(r"\s+", " ", raw_token.strip().rstrip(".")).casefold()
        if source == "usccb":
            return idx["usccb"].get(token_key)
        if source == "ktcgkpv":
            return idx["ktcgkpv"].get(token_key) or idx["thanhlinh"].get(token_key)
        return idx["thanhlinh"].get(token_key) or idx["ktcgkpv"].get(token_key) or idx["usccb"].get(token_key)

    # First try splitting before the first chapter digit (handles "Song of Songs 2:8-14",
    # "Acts of the Apostles 2:1-11", "1 Samuel 3:1-10", "Wisdom of Solomon 9:13-18").
    parts = CHAPTER_SPLIT_RE.split(text, maxsplit=1)
    if parts and (found := lookup(parts[0])) is not None:
        return found

    # Fallback for compact tokens with no space before chapter (e.g. "1Ga 2,22-28", "Esther C:12")
    if m := BOOK_TOKEN_RE.match(text):
        return lookup(m.group(1))
    # Handle USCCB Esther additions like "Esther C:12" where chapter is a letter A-F
    if source == "usccb" and (m_est := re.match(r"^([A-Za-z ]+?)\s+[A-F]:\d+", text)):
        return lookup(m_est.group(1))
    return None


def book_and_chapter(citation: Optional[str], source: str) -> Optional[Tuple[str, str]]:
    """Return `(USFM_CODE, chapter_str)` for cross-source reading alignment."""
    if not citation:
        return None
    book = resolve_book(citation, source=source)
    if not book:
        return None
    text = CF_PREFIX_RE.sub("", normalize_d(citation).strip())
    # Strip the leading book token (including optional leading book digit like "1 " or "2 ")
    parts = CHAPTER_SPLIT_RE.split(text, maxsplit=1)
    remainder = parts[1] if len(parts) > 1 else re.sub(BOOK_TOKEN_RE, "", text, count=1)
    m = CHAPTER_NUM_RE.search(remainder)
    return (book["code"], m.group(1)) if m else None


def normalize_citation(raw: str, source: str = "thanhlinh") -> Optional[str]:
    """Clean a citation and normalize its book abbreviation to official `ktcgkpv.abbr`."""
    cleaned = clean_line(raw).lstrip(":-–— ").strip()
    cleaned = YEAR_TAG_RE.sub("", cleaned).lstrip(":-–— ").strip()
    cleaned = DOUBLED_NUM_RE.sub(r"\1 ", cleaned)
    if not cleaned:
        return None

    cf = "x. " if CF_PREFIX_RE.match(cleaned) else ""
    body = CF_PREFIX_RE.sub("", cleaned)
    m = BOOK_TOKEN_RE.match(body)
    if not m:
        return cleaned
    book = resolve_book(cleaned, source=source)
    if not book:
        return cleaned
    remainder = body[m.end() :].lstrip()
    abbr = book["ktcgkpv"]["abbr"]
    return f"{cf}{abbr} {remainder}".strip() if remainder else f"{cf}{abbr}"


@lru_cache(maxsize=1)
def load_override_entries(path: Path = OVERRIDES_FILE) -> List[Dict[str, Any]]:
    if not path.exists():
        return []
    raw = json.loads(path.read_text(encoding="utf-8"))
    return list(raw.get("thanhlinh", []))


def _request_with_retry(session: requests.Session, method: str, url: str, **kwargs: Any) -> Optional[requests.Response]:
    last_exc: Optional[Exception] = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            res = session.request(method, url, timeout=REQUEST_TIMEOUT, **kwargs)
            if res.status_code == 404:
                return None
            res.raise_for_status()
            return res
        except requests.RequestException as exc:
            last_exc = exc
            if attempt < MAX_RETRIES:
                time.sleep(float(2 ** (attempt - 1)))
    raise RuntimeError(f"Request failed after {MAX_RETRIES} attempts ({url}): {last_exc}")


# ---------------------------------------------------------------------------
# Primary Source: ktcgkpv.org (US-aligned matching over rolling -7..+45 window)
# ---------------------------------------------------------------------------


def _html_to_text(html: Optional[str]) -> str:
    if not html:
        return ""
    soup = BeautifulSoup(html, "html.parser")
    for sup in soup.find_all("sup"):
        sup.decompose()
    for br in soup.find_all("br"):
        br.replace_with(" ")
    return clean_line(soup.get_text(" "))


def _parse_ktcg_psalm(html: Optional[str]) -> Tuple[Optional[str], Optional[str]]:
    if not html:
        return None, None
    soup = BeautifulSoup(html, "html.parser")
    refrain: Optional[str] = None
    first_resp = soup.select_one("p.response")
    if first_resp:
        body_span = first_resp.select_one("span.body")
        refrain = _html_to_text(str(body_span or first_resp))
        refrain = re.sub(r"^(?:Đáp|Đ\.)\s*:?\s*", "", refrain, flags=re.I).strip() or None

    lines = [f"Đáp: {refrain}"] if refrain else []
    for idx, leading in enumerate(soup.select("p.leading"), start=1):
        stanza = _html_to_text(str(leading))
        if stanza:
            lines.append(f"{idx}. {stanza}")
    return refrain, ("\n".join(lines) if lines else (_html_to_text(html) or None))


def _parse_ktcg_reading_text(item: Optional[Dict[str, Any]]) -> Optional[str]:
    """Extract full Vietnamese reading text (`EPITOMIZE`, `LEAD`, `CONTENT`) joined by newlines."""
    if not item:
        return None
    lines: List[str] = []

    if epitomize := _html_to_text(item.get("EPITOMIZE")):
        lines.append(epitomize)

    if raw_lead := item.get("LEAD"):
        lead_soup = BeautifulSoup(str(raw_lead), "html.parser")
        for tag in lead_soup.select("span.holycross, sup"):
            tag.decompose()
        if lead := clean_line(lead_soup.get_text(" ")):
            lines.append(lead)

    if raw_content := item.get("CONTENT"):
        content_soup = BeautifulSoup(str(raw_content), "html.parser")
        for sup in content_soup.find_all("sup"):
            sup.replace_with(" ")
        lines.extend(_extract_lines(content_soup, strip_english_link=False))

    return "\n".join(lines).strip() or None


def _build_ktcg_readings(
    r1: Dict[str, Any],
    r2: Optional[Dict[str, Any]],
    gospel: Dict[str, Any],
) -> Optional[Dict[str, str]]:
    first_reading = normalize_citation(r1.get("INDEXING") or "", source="ktcgkpv")
    gospel_cit = normalize_citation(gospel.get("INDEXING") or "", source="ktcgkpv")
    if not first_reading or not gospel_cit:
        return None

    refrain, psalm_text = _parse_ktcg_psalm(r1.get("CONTENT_2"))
    second_reading = normalize_citation(r2.get("INDEXING") or "", source="ktcgkpv") if r2 else None
    raw_readings = {
        "firstReading": first_reading,
        "firstReadingText": _parse_ktcg_reading_text(r1),
        "psalm": normalize_citation(r1.get("INDEXING_2") or "", source="ktcgkpv"),
        "psalmRefrain": refrain,
        "psalmText": psalm_text,
        "secondReading": second_reading,
        "secondReadingText": _parse_ktcg_reading_text(r2) if second_reading else None,
        "gospelAcclamation": normalize_citation(gospel.get("INDEXING_2") or "", source="ktcgkpv"),
        "gospelAcclamationText": _html_to_text(gospel.get("CONTENT_2")) or None,
        "gospel": gospel_cit,
        "gospelText": _parse_ktcg_reading_text(gospel),
    }
    return {k: v for k, v in raw_readings.items() if v}


def _match_ktcg_mass_to_reference(
    masses: Sequence[Dict[str, Any]],
    ref_readings: Dict[str, Any],
    ref_source: str = "thanhlinh",
) -> Optional[Tuple[int, Dict[str, str]]]:
    """Search all `mass_reading[]` entries and reading option arrays for an exact US-aligned match."""
    ref_r1 = book_and_chapter(ref_readings.get("firstReading"), source=ref_source)
    ref_r2 = book_and_chapter(ref_readings.get("secondReading"), source=ref_source)
    ref_g = book_and_chapter(ref_readings.get("gospel"), source=ref_source)
    if not ref_r1 or not ref_g:
        return None

    for idx, mass in enumerate(masses):
        if mass.get("is_special"):
            continue
        r1_opts = mass.get("reading1") or []
        r2_opts = mass.get("reading2") or []
        g_opts = mass.get("gospel") or []

        matched_r1 = next(
            (opt for opt in r1_opts if book_and_chapter(opt.get("INDEXING"), source="ktcgkpv") == ref_r1),
            None,
        )
        matched_g = next(
            (opt for opt in g_opts if book_and_chapter(opt.get("INDEXING"), source="ktcgkpv") == ref_g),
            None,
        )
        if not matched_r1 or not matched_g:
            continue

        matched_r2: Optional[Dict[str, Any]] = None
        if r2_opts:
            matched_r2 = next(
                (
                    opt
                    for opt in r2_opts
                    if ref_r2 and book_and_chapter(opt.get("INDEXING"), source="ktcgkpv") == ref_r2
                ),
                r2_opts[0],
            )
        built = _build_ktcg_readings(matched_r1, matched_r2, matched_g)
        if built:
            return idx, built

    return None


def _build_ktcg_title(mass: Dict[str, Any]) -> str:
    """Build a clean liturgical day title from a `ktcgkpv.org` mass entry."""
    date_info = mass.get("date_info") or {}
    main_title = clean_line(str(date_info.get("main_title") or ""))
    sub_title = clean_line(str(date_info.get("sub_title") or ""))
    daily_title = clean_line(str(date_info.get("daily_title") or ""))
    display_text = clean_line(str(mass.get("display_text") or ""))

    if main_title and sub_title:
        if sub_title.lower() in main_title.lower():
            return main_title
        if main_title.lower() in sub_title.lower():
            return sub_title
        return f"{main_title} - {sub_title}"
    return daily_title or sub_title or main_title or display_text


def parse_ktcgkpv_payload(
    payload: Dict[str, Any],
    target_date: date,
    reference_readings: Optional[Dict[str, Any]] = None,
    reference_source: str = "thanhlinh",
    thanhlinh_link: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """Parse a `ktcgkpv.org/readings/mass-reading` JSON payload.

    When `reference_readings` (from `thanhlinh.net` or a prior aligned record) is provided, selects
    the `mass_reading[]` entry and reading options matching the reference's 1st reading and Gospel
    (book + chapter), returning None on calendar mismatches so US-aligned readings stay intact.
    On Dec 24 and Dec 25, also preserves secondary Christmas Masses under `additionalMasses`.
    """
    if not payload.get("success"):
        return None
    masses = (payload.get("data") or {}).get("mass_reading") or []
    if not masses:
        return None

    selected_idx: Optional[int] = None
    selected_readings: Optional[Dict[str, str]] = None

    if (target_date.month, target_date.day) == (12, 24):
        # USCCB Dec 24 primary page is Morning Mass (masses[0]: 2 Sam 7 / Lk 1); Vigil & Midnight go to additionalMasses
        m0 = masses[0]
        if not m0.get("is_special") and m0.get("reading1") and m0.get("gospel"):
            selected_idx = 0
            selected_readings = _build_ktcg_readings(
                m0["reading1"][0],
                m0["reading2"][0] if m0.get("reading2") else None,
                m0["gospel"][0],
            )
    elif (target_date.month, target_date.day) == (12, 25):
        for i, m in enumerate(masses):
            label = f"{m.get('display_text') or ''} {(m.get('date_info') or {}).get('sub_title') or ''}".lower()
            if "ban ngày" in label and not m.get("is_special") and m.get("reading1") and m.get("gospel"):
                selected_idx = i
                selected_readings = _build_ktcg_readings(
                    m["reading1"][0],
                    m["reading2"][0] if m.get("reading2") else None,
                    m["gospel"][0],
                )
                break
    elif reference_readings is not None:
        matched = _match_ktcg_mass_to_reference(masses, reference_readings, ref_source=reference_source)
        if matched is None:
            return None
        selected_idx, selected_readings = matched
    else:
        # No thanhlinh reference available: default strictly to masses[0] (plain primary entry)
        m0 = masses[0]
        if not m0.get("is_special") and m0.get("reading1") and m0.get("gospel"):
            selected_idx = 0
            selected_readings = _build_ktcg_readings(
                m0["reading1"][0],
                m0["reading2"][0] if m0.get("reading2") else None,
                m0["gospel"][0],
            )

    if selected_idx is None or not selected_readings:
        return None

    selected_mass = masses[selected_idx]
    date_info = selected_mass.get("date_info") or {}
    season = (
        "Holy Week"
        if is_holy_week(target_date)
        else KTCG_SEASONS.get(str(date_info.get("season") or "").upper().strip(), "Ordinary Time")
    )
    title = _build_ktcg_title(selected_mass)

    record: Dict[str, Any] = {
        "date": target_date.isoformat(),
        "monthDay": f"{target_date.month}/{target_date.day}",
        "season": season,
        "source": "ktcgkpv",
    }
    if title:
        record["title"] = title
    record["readings"] = selected_readings
    record["sourceLink"] = KTCG_URL
    if thanhlinh_link:
        record["thanhlinhLink"] = thanhlinh_link
    record["apiEndpoint"] = f"{API_BASE}/readings/{target_date.year}/{target_date.month:02d}-{target_date.day:02d}.json"

    # Preserve additional Christmas Eve / Christmas Day Masses (Vigil, Midnight, Dawn) cleanly
    if (target_date.month, target_date.day) in ((12, 24), (12, 25)) and len(masses) > 1:
        additional: List[Dict[str, Any]] = []
        for i, m in enumerate(masses):
            if i == selected_idx or m.get("is_special") or not m.get("reading1") or not m.get("gospel"):
                continue
            built = _build_ktcg_readings(
                m["reading1"][0],
                m["reading2"][0] if m.get("reading2") else None,
                m["gospel"][0],
            )
            if built:
                name = clean_line(
                    str(m.get("display_text") or (m.get("date_info") or {}).get("sub_title") or f"Mass {i + 1}")
                )
                additional.append({"name": name, "readings": built})
        if additional:
            record["additionalMasses"] = additional

    return record


def sync_ktcgkpv_year(
    year: int,
    delay: float = REQUEST_DELAY,
    readings_dir: Path = READINGS_DIR,
    reference_date: Optional[date] = None,
    force: bool = False,
) -> int:
    """Upgrade dates of `year` inside ktcgkpv.org's rolling -7..+45 day window when US-aligned."""
    today_vn = reference_date or datetime.now(VIETNAM_TZ).date()
    dates = [today_vn + timedelta(days=o) for o in range(-7, 46) if (today_vn + timedelta(days=o)).year == year]
    if not dates:
        return 0

    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT, "X-Requested-With": "XMLHttpRequest"})
    written = 0
    print(f"[{year}] Checking ktcgkpv.org primary window ({dates[0]} .. {dates[-1]})...")

    for target_date in dates:
        out_path = readings_dir / str(year) / f"{target_date.month:02d}-{target_date.day:02d}.json"
        existing = json.loads(out_path.read_text(encoding="utf-8")) if out_path.exists() else None
        if existing and existing.get("source") == "ktcgkpv" and not force:
            continue

        # Never write an unverified Vietnam-calendar record ahead of thanhlinh.net (except Christmas 12-24/12-25)
        if existing is None and (target_date.month, target_date.day) not in ((12, 24), (12, 25)):
            print(f"  [SKIP] {target_date}: waiting for thanhlinh.net US-aligned baseline before ktcgkpv upgrade")
            continue

        ref_readings = existing.get("readings") if existing else None
        ref_source = str(existing.get("source") or "thanhlinh") if existing else "thanhlinh"
        tl_link = existing.get("thanhlinhLink") if existing else None
        try:
            res = _request_with_retry(
                session, "POST", KTCG_URL, data={"day": target_date.day, "month": target_date.month, "year": year}
            )
            record = (
                parse_ktcgkpv_payload(
                    res.json(),
                    target_date,
                    reference_readings=ref_readings,
                    reference_source=ref_source,
                    thanhlinh_link=tl_link,
                )
                if res
                else None
            )
        except Exception as exc:
            print(f"  [WARN] ktcgkpv error on {target_date}: {exc}")
            time.sleep(delay)
            continue

        if record:
            if _write_json(out_path, record):
                written += 1
                print(
                    f"  Upgraded {record['date']} <- ktcgkpv "
                    f"({record['season']} | {record['readings']['firstReading']} | {record['readings']['gospel']})"
                )
        elif res is None:
            print(f"  [SKIP] {target_date}: ktcgkpv unavailable; keeping {ref_source}")
        else:
            print(f"  [SKIP] {target_date}: ktcgkpv readings differ from US-aligned baseline; keeping {ref_source}")
        time.sleep(delay)

    return written


# ---------------------------------------------------------------------------
# Backup & Full-Year Source: thanhlinh.net (HTML scraping by numeric slug)
# ---------------------------------------------------------------------------


def _extract_lines(body: Tag, *, strip_english_link: bool = True) -> List[str]:
    """Extract cleaned lines preserving inline spacing (no stray spaces around inline tags)."""
    lines: List[str] = []

    def append_line(raw: str):
        cleaned = clean_line(raw)
        if cleaned and not (strip_english_link and "đọc lời chúa tiếng anh" in cleaned.lower()):
            lines.append(cleaned)

    def emit(block: Tag):
        parts: List[str] = []
        for desc in block.descendants:
            if isinstance(desc, Comment):
                continue
            if isinstance(desc, Tag) and desc.name == "br":
                parts.append("\n")
            elif isinstance(desc, NavigableString):
                parent = desc.parent
                if isinstance(parent, Tag) and parent.name in ("script", "style", "audio"):
                    continue
                parts.append(str(desc))
        for seg in "".join(parts).split("\n"):
            append_line(seg)

    def walk(container: Tag):
        if not container.find(BLOCK_TAGS):
            emit(container)
            return
        for child in container.children:
            if isinstance(child, NavigableString):
                append_line(str(child))
                continue
            if not isinstance(child, Tag) or child.name in ("script", "style", "audio"):
                continue
            if child.name in BLOCK_TAGS:
                if child.find(BLOCK_TAGS):
                    walk(child)
                else:
                    emit(child)
            else:
                emit(child)

    walk(body)
    return lines


def _order_readings(fields: Dict[str, Any]) -> Dict[str, Any]:
    """Order a readings dictionary canonically, nesting slots 3..7 and epistle under `additionalReadings`."""
    nested = fields.get("additionalReadings") if isinstance(fields.get("additionalReadings"), dict) else {}
    additional = {
        k: nested[k] if k in nested else fields[k] for k in ADDITIONAL_READING_KEYS if k in nested or k in fields
    }
    ordered: Dict[str, Any] = {k: fields[k] for k in PRIMARY_READING_KEYS if k in fields}
    if additional:
        ordered["additionalReadings"] = additional
    for k in CLOSING_READING_KEYS:
        if k in fields:
            ordered[k] = fields[k]
    return ordered


def _parse_single_mass_lines(lines: Sequence[str]) -> Dict[str, Any]:
    """Parse one Mass section's lines into an ordered Vietnamese readings dictionary."""
    fields: Dict[str, str] = {}
    reading_lines: Dict[int, List[str]] = {}
    locked_readings: set[int] = set()
    psalm_lines: Dict[int, List[str]] = {}
    locked_psalms: set[int] = set()
    epistle_lines: List[str] = []
    epistle_locked = False
    accl_lines: List[str] = []
    accl_locked = False
    gospel_lines: List[str] = []
    gospel_locked = False
    section: Optional[str] = None
    reading_slot = 1
    active_reading_slot: Optional[int] = None
    psalm_slot: Optional[int] = None
    seen_epistle = False

    def lock_reading():
        nonlocal active_reading_slot
        if active_reading_slot is not None:
            locked_readings.add(active_reading_slot)
            active_reading_slot = None

    def lock_psalm():
        nonlocal psalm_slot
        if psalm_slot is not None:
            locked_psalms.add(psalm_slot)
            psalm_slot = None

    def lock_active_sections():
        nonlocal epistle_locked
        lock_reading()
        lock_psalm()
        if section == "epistle":
            epistle_locked = True

    for line in lines:
        if SEPARATOR_RE.match(line):
            if "firstReading" not in fields and not reading_lines:
                fields.clear()
                reading_lines.clear()
                locked_readings.clear()
                psalm_lines.clear()
                locked_psalms.clear()
                epistle_lines.clear()
                accl_lines.clear()
                gospel_lines.clear()
                epistle_locked = False
                accl_locked = False
                gospel_locked = False
                seen_epistle = False
                section, reading_slot, active_reading_slot, psalm_slot = None, 1, None, None
                continue
            if "gospel" in fields:
                break
            lock_active_sections()
            section = None
            continue
        if "firstReading" in fields and "gospel" in fields:
            if SECONDARY_MASS_RE.match(line) or FIRST_READING_RE.match(line):
                break
        if PROCESSION_RE.match(line):
            lock_active_sections()
            section = "procession"
            continue
        if SEQUENCE_RE.match(line):
            lock_active_sections()
            section = "sequence"
            continue

        if m := NUMBERED_READING_RE.match(line):
            lock_active_sections()
            reading_slot = ROMAN_TO_INT[m.group(1).upper()]
            slot_keys = READING_SLOTS[reading_slot]
            if reading_slot not in locked_readings and not reading_lines.get(reading_slot):
                if slot_keys.reading not in fields and (cit := normalize_citation(m.group(2))):
                    fields[slot_keys.reading] = cit
                active_reading_slot, section = reading_slot, "reading"
            else:
                section = "other_reading"
            continue
        if m := BARE_READING_RE.match(line):
            lock_active_sections()
            if "firstReading" not in fields and 1 not in locked_readings and not reading_lines.get(1):
                if cit := normalize_citation(m.group(1)):
                    fields["firstReading"] = cit
                reading_slot, active_reading_slot, section = 1, 1, "reading"
            else:
                section = "other_reading"
            continue
        if m := EPISTLE_RE.match(line):
            lock_active_sections()
            seen_epistle = True
            if not epistle_locked and "epistle" not in fields and not epistle_lines:
                if cit := normalize_citation(m.group(1)):
                    fields["epistle"] = cit
                section = "epistle"
            else:
                section = "other_reading"
            continue
        if m := PSALM_HEADER_RE.match(line):
            lock_active_sections()
            cit = normalize_citation(m.group(1) or m.group(2) or "")
            if seen_epistle and "gospel" not in fields and not accl_lines:
                if cit and "gospelAcclamation" not in fields:
                    fields["gospelAcclamation"] = cit
                section = "vigil_alleluia"
            else:
                p_key = READING_SLOTS[reading_slot].psalm
                if reading_slot not in locked_psalms and p_key not in fields and not psalm_lines.get(reading_slot):
                    if cit:
                        fields[p_key] = cit
                    psalm_slot, section = reading_slot, "psalm"
                else:
                    section = "other_psalm"
            continue

        m_accl = ACCL_VERSE_RE.match(line) or (
            ALLELUIA_HEADER_RE.match(line) if not ALLELUIA_BODY_RE.match(line) else None
        )
        if m_accl:
            lock_active_sections()
            if not accl_locked and "gospel" not in fields:
                if (
                    (raw_c := next((g for g in m_accl.groups() if g), None))
                    and (cit := normalize_citation(raw_c))
                    and "gospelAcclamation" not in fields
                ):
                    fields["gospelAcclamation"] = cit
                section = "acclamation"
            continue
        if (
            not accl_locked
            and "gospel" not in fields
            and section not in ("acclamation", "vigil_alleluia")
            and ALLELUIA_BODY_RE.match(line)
            and re.search(r"[^\W\d_]", re.sub(r"\b(?:alleluia|hal[eê]luia)\b", "", line, flags=re.I))
        ):
            lock_active_sections()
            section = "acclamation"
            accl_lines.append(line)
            continue
        if m := GOSPEL_HEADER_RE.match(line):
            lock_active_sections()
            if section in ("acclamation", "vigil_alleluia"):
                accl_locked = True
            if (
                not gospel_locked
                and "gospel" not in fields
                and (cit := normalize_citation(m.group(1) or m.group(2) or ""))
            ):
                fields["gospel"] = cit
                section = "gospel"
            else:
                if "gospel" in fields or gospel_lines:
                    gospel_locked = True
                section = "other_gospel"
            continue

        if section == "reading" and active_reading_slot is not None:
            if ALT_PSALM_RE.match(line) or ALT_READING_RE.match(line):
                lock_reading()
                section = "alt_reading"
                continue
            reading_lines.setdefault(active_reading_slot, []).append(line)
        elif section == "epistle" and not epistle_locked:
            if ALT_PSALM_RE.match(line) or ALT_READING_RE.match(line):
                epistle_locked = True
                section = "alt_reading"
                continue
            epistle_lines.append(line)
        elif section == "psalm" and psalm_slot is not None:
            if ALT_ALLELUIA_RE.match(line):
                continue
            if ALT_PSALM_RE.match(line) or ALT_READING_RE.match(line):
                lock_psalm()
                section = "alt_psalm"
                continue
            r_key = READING_SLOTS[psalm_slot].psalm_refrain
            if r_key not in fields and (m := REFRAIN_RE.match(line)):
                fields[r_key] = clean_line(m.group(1))
            psalm_lines.setdefault(psalm_slot, []).append(line)
        elif section in ("acclamation", "vigil_alleluia") and not accl_locked:
            if ALT_PSALM_RE.match(line) or ALT_READING_RE.match(line):
                accl_locked = True
                continue
            accl_lines.append(line)
        elif section == "gospel" and not gospel_locked:
            if ALT_PSALM_RE.match(line) or ALT_READING_RE.match(line):
                gospel_locked = True
                section = "alt_gospel"
                continue
            gospel_lines.append(line)

    for slot, r_lines in reading_lines.items():
        if r_lines:
            fields[READING_SLOTS[slot].reading_text] = "\n".join(r_lines).strip()
    for slot, p_lines in psalm_lines.items():
        if p_lines:
            fields[READING_SLOTS[slot].psalm_text] = "\n".join(p_lines).strip()
    if epistle_lines:
        fields["epistleText"] = "\n".join(epistle_lines).strip()
    if accl_lines:
        fields["gospelAcclamationText"] = "\n".join(accl_lines).strip()
    if gospel_lines:
        fields["gospelText"] = "\n".join(gospel_lines).strip()

    return _order_readings(fields)


def _split_named_masses(lines: Sequence[str]) -> List[Tuple[str, List[str]]]:
    """Split a multi-Mass page (`Lễ Vọng`, `Lễ Ban Ngày`, `Lễ Chính Ngày`, `Lễ Nửa Đêm`, `Lễ Rạng Đông`) into chunks."""
    chunks: List[Tuple[str, List[str]]] = []
    cur_name: Optional[str] = None
    cur_lines: List[str] = []
    for line in lines:
        if m := NAMED_MASS_HEADER_RE.match(line):
            if cur_name and cur_lines:
                chunks.append((cur_name, cur_lines))
            cur_name = m.group(1)
            cur_lines = []
        elif cur_name is not None:
            cur_lines.append(line)
    if cur_name and cur_lines:
        chunks.append((cur_name, cur_lines))
    return chunks


def parse_thanhlinh_html(html: str, slug: int) -> Tuple[Optional[date], Optional[Dict[str, Any]]]:
    """Parse a `thanhlinh.net/loi-chua-{slug}` HTML page into (date, daily_record)."""
    soup = BeautifulSoup(html, "html.parser")
    subheadings = [clean_line(h.get_text(" ")) for h in soup.select("div.sub-heading h4") if h.get_text(strip=True)]

    sub_date: Optional[date] = None
    for h in subheadings:
        if m := DATE_DMY_RE.search(h):
            try:
                sub_date = date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
                break
            except ValueError:
                pass

    usccb_date: Optional[date] = None
    for a in soup.select("div.article-body-content a[href]"):
        href = str(a.get("href") or "")
        if m := USCCB_DATE_RE.search(href):
            year_num = (2000 + int(m.group(3))) if m.group(3) else (sub_date.year if sub_date else None)
            if year_num is not None:
                try:
                    usccb_date = date(year_num, int(m.group(1)), int(m.group(2)))
                    break
                except ValueError:
                    pass

    # Pre-Oct 16, 2025 thanhlinh.net sub-headings had a -1 day timezone offset; prefer the USCCB link date there.
    if usccb_date is not None and (sub_date is None or sub_date <= THANHLINH_SHIFTED_SUBHEADING_END):
        parsed_date = usccb_date
    else:
        parsed_date = sub_date or usccb_date
    if parsed_date is None:
        return None, None

    body = soup.select_one("div.article-body-content div.field--name-body") or soup.select_one(
        "div.article-body-content"
    )
    if body is None:
        return parsed_date, None

    lines = _extract_lines(body)
    named_chunks = _split_named_masses(lines)
    primary_idx: Optional[int] = None
    if len(named_chunks) > 1:
        # Prefer Mass during the Day (`Lễ Ban Ngày` / `Lễ Chính Ngày`) over Vigil (`Lễ Vọng`) to match USCCB,
        # except on Dec 24 where `Lễ Ban Ngày` belongs to Christmas Day (Dec 25).
        if (parsed_date.month, parsed_date.day) != (12, 24):
            for i, (mass_name, _) in enumerate(named_chunks):
                if DAY_MASS_NAME_RE.match(mass_name):
                    primary_idx = i
                    break
        if primary_idx is None:
            primary_idx = 0
        readings = _parse_single_mass_lines(named_chunks[primary_idx][1])
    else:
        readings = _parse_single_mass_lines(lines)

    # Apply declarative overrides and warn if an upstream page appears to have been fixed
    for entry in load_override_entries():
        if int(entry["slug"]) != slug:
            continue
        ov_field = str(entry["field"])
        expected_raw = entry.get("expectedRaw")
        is_additional = ov_field in ADDITIONAL_READING_KEYS
        target = readings.setdefault("additionalReadings", {}) if is_additional else readings
        current_val = target.get(ov_field)
        if expected_raw is None and current_val is not None:
            print(f"  [WARN] Stale override loi-chua-{slug}.{ov_field}: upstream now has {current_val!r}")
        elif expected_raw is not None and current_val != normalize_citation(str(expected_raw)):
            if current_val and resolve_book(current_val, source="thanhlinh") is not None:
                print(
                    f"  [WARN] Stale override loi-chua-{slug}.{ov_field}: "
                    f"expected {expected_raw!r}, upstream now has {current_val!r}"
                )
        target[ov_field] = normalize_citation(str(entry["override"])) or str(entry["override"])

    # Preserve canonical key ordering after overrides
    readings = _order_readings(readings)

    combined_sub = " ".join(h.lower() for h in subheadings)
    if is_holy_week(parsed_date):
        season = "Holy Week"
    elif "chịu phép rửa" in combined_sub:
        season = "Christmas"
    else:
        season = next((eng for vi, eng in VIET_SEASONS if vi in combined_sub), "Ordinary Time")

    non_date_subheadings = [clean_line(h) for h in subheadings if DATE_DMY_RE.search(h) is None]
    title = non_date_subheadings[-1] if non_date_subheadings else ""
    if primary_idx is not None and len(named_chunks) > 1:
        mass_name = clean_line(named_chunks[primary_idx][0])
        if mass_name and mass_name.lower() not in title.lower():
            title = f"{title} - {mass_name}" if title else mass_name

    tl_url = f"{THANHLINH_BASE}/loi-chua-{slug}"
    record: Dict[str, Any] = {
        "date": parsed_date.isoformat(),
        "monthDay": f"{parsed_date.month}/{parsed_date.day}",
        "season": season,
        "source": "thanhlinh",
    }
    if title:
        record["title"] = title
    record["readings"] = readings
    record["sourceLink"] = tl_url
    record["thanhlinhLink"] = tl_url
    record["apiEndpoint"] = f"{API_BASE}/readings/{parsed_date.year}/{parsed_date.month:02d}-{parsed_date.day:02d}.json"

    # Capture secondary Masses on multi-Mass pages (e.g., Vigil + Day on 06-24/06-29, Midnight/Dawn on 12-24)
    if primary_idx is not None and len(named_chunks) > 1:
        additional = []
        for i, (mass_name, mass_lines) in enumerate(named_chunks):
            if i == primary_idx:
                continue
            parsed_mass = _parse_single_mass_lines(mass_lines)
            if parsed_mass.get("firstReading") and parsed_mass.get("gospel"):
                additional.append({"name": mass_name, "readings": parsed_mass})
        if additional:
            record["additionalMasses"] = additional

    return parsed_date, record


def _write_json(path: Path, payload: Any) -> bool:
    path.parent.mkdir(parents=True, exist_ok=True)
    serialized = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    if path.exists() and path.read_text(encoding="utf-8") == serialized:
        return False
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(serialized, encoding="utf-8")
    os.replace(tmp, path)
    return True


def _slug_from_record(rec: Dict[str, Any]) -> Optional[int]:
    m = SLUG_RE.search(str(rec.get("thanhlinhLink") or rec.get("sourceLink") or ""))
    return int(m.group(1)) if m else None


def build_index_manifest(readings_dir: Path = READINGS_DIR) -> Dict[str, Any]:
    years_summary: Dict[str, Any] = {}
    max_slug = 0
    for y_dir in sorted(p for p in readings_dir.iterdir() if p.is_dir() and p.name.isdigit()):
        year = int(y_dir.name)
        entries = {
            date.fromisoformat(d["date"]): d
            for f in sorted(y_dir.glob("*.json"))
            for d in [json.loads(f.read_text(encoding="utf-8"))]
        }
        if not entries:
            continue
        dates = sorted(entries)
        slugs = [s for e in entries.values() if (s := _slug_from_record(e)) is not None]
        if slugs:
            max_slug = max(max_slug, max(slugs))
        sources: Dict[str, int] = {}
        for e in entries.values():
            sources[e["source"]] = sources.get(e["source"], 0) + 1
        expected = 366 if calendar.isleap(year) else 365
        gaps = [
            (dates[0] + timedelta(days=i)).isoformat()
            for i in range((dates[-1] - dates[0]).days + 1)
            if (dates[0] + timedelta(days=i)) not in entries
        ]
        years_summary[str(year)] = {
            "count": len(entries),
            "expectedDays": expected,
            "missingCount": expected - len(entries),
            "complete": len(entries) == expected,
            "firstDate": dates[0].isoformat(),
            "lastDate": dates[-1].isoformat(),
            "sources": dict(sorted(sources.items())),
            "minThanhlinhSlug": min(slugs) if slugs else None,
            "maxThanhlinhSlug": max(slugs) if slugs else None,
            "gapDates": gaps,
        }

    return {
        "primarySource": KTCG_URL,
        "backupSource": f"{THANHLINH_BASE}/",
        "apiBaseUrl": API_BASE,
        "bookMappingsEndpoint": f"{API_BASE}/mappings/bible_books.json",
        "maxKnownThanhlinhSlug": max_slug,
        "years": years_summary,
    }


def rebuild_index(readings_dir: Path = READINGS_DIR, index_file: Path = INDEX_FILE) -> Dict[str, Any]:
    manifest = build_index_manifest(readings_dir)
    _write_json(index_file, manifest)
    return manifest


def scrape_year(
    year: int,
    start_slug: int,
    force: bool = False,
    delay: float = REQUEST_DELAY,
    readings_dir: Path = READINGS_DIR,
    index_file: Path = INDEX_FILE,
) -> int:
    """Update a calendar year: thanhlinh.net US-aligned scan first, then Option B ktcgkpv.org upgrade."""
    year_dir = readings_dir / str(year)
    existing: Dict[date, Dict[str, Any]] = {}
    if year_dir.exists():
        for f in sorted(year_dir.glob("*.json")):
            rec = json.loads(f.read_text(encoding="utf-8"))
            existing[date.fromisoformat(rec["date"])] = rec

    expected = 366 if calendar.isleap(year) else 365
    written = 0

    if force or len(existing) < expected:
        existing_slugs = [s for rec in existing.values() if (s := _slug_from_record(rec)) is not None]
        slug = start_slug if (force or not existing_slugs) else max(start_slug, max(existing_slugs) + 1)
        print(f"[{year}] Scanning thanhlinh.net from loi-chua-{slug} (cached: {len(existing)}/{expected})...")

        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        consec_404, consec_future = 0, 0
        seen_in_force: Dict[date, Dict[str, Any]] = {}

        while True:
            res = _request_with_retry(session, "GET", f"{THANHLINH_BASE}/loi-chua-{slug}")
            if res is None:
                consec_404 += 1
                if consec_404 >= MAX_CONSECUTIVE_404:
                    print(f"[{year}] Stopped at loi-chua-{slug} after {consec_404} consecutive 404s.")
                    break
                slug += 1
                time.sleep(delay)
                continue

            consec_404 = 0
            res.encoding = "utf-8"
            parsed_date, record = parse_thanhlinh_html(res.text, slug)
            if parsed_date and record:
                if parsed_date.year > year:
                    consec_future += 1
                    if consec_future >= MAX_CONSECUTIVE_FUTURE_YEAR or (
                        len(existing) >= expected and consec_future >= 3
                    ):
                        break
                elif parsed_date.year == year:
                    consec_future = 0
                    cur = seen_in_force.get(parsed_date) if force else existing.get(parsed_date)
                    # Never downgrade a ktcgkpv primary record unless --force was explicitly passed
                    if not force and cur is not None and cur.get("source") == "ktcgkpv":
                        slug += 1
                        time.sleep(delay)
                        continue
                    if cur is None or len(record["readings"]) > len(cur["readings"]):
                        existing[parsed_date] = record
                        if force:
                            seen_in_force[parsed_date] = record
                        out_path = year_dir / f"{parsed_date.month:02d}-{parsed_date.day:02d}.json"
                        if _write_json(out_path, record):
                            written += 1
                            print(f"  Saved {record['date']} <- loi-chua-{slug} ({record['season']})")

            slug += 1
            time.sleep(delay)
    else:
        print(f"[{year}] thanhlinh.net cache complete ({len(existing)}/{expected} days).")

    # Upgrade rolling-window dates from ktcgkpv.org ONLY when US-aligned with thanhlinh.net
    written += sync_ktcgkpv_year(year, delay=delay, readings_dir=readings_dir, force=force)

    if written > 0 or not index_file.exists():
        rebuild_index(readings_dir, index_file)
    total_cached = len(list(year_dir.glob("*.json"))) if year_dir.exists() else 0
    print(f"[{year}] Done. Written/updated: {written} file(s); total cached: {total_cached}/{expected}.")
    return written
