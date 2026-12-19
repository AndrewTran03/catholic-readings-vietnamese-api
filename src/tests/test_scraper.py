"""Comprehensive tests covering real HTML fixtures, book mappings, Option B ktcgkpv matching, and validator."""

from datetime import date
from pathlib import Path

import pytest

from src.scraper import (
    book_and_chapter,
    easter_sunday,
    is_holy_week,
    normalize_citation,
    parse_ktcgkpv_payload,
    parse_thanhlinh_html,
    rebuild_index,
    resolve_book,
    sync_ktcgkpv_year,
)
from src.validate import validate_bible_books, validate_file, validate_index

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def _load_fixture(slug: int) -> str:
    return (FIXTURES_DIR / f"loi-chua-{slug}.html").read_text(encoding="utf-8")


@pytest.mark.unit()
def test_bible_books_crosswalk_psa_numbering_and_multiword_usccb():
    assert validate_bible_books() == []

    psa = resolve_book("Tv 66, 2-3", source="thanhlinh")
    assert psa is not None and psa["code"] == "PSA"
    assert psa["numberingSystem"]["usccb"] == "hebrew"
    assert psa["numberingSystem"]["ktcgkpv"] == "lxx"
    assert psa["numberingSystem"]["thanhlinh"] == "lxx"

    # Multi-word USCCB book names (Song of Songs, Acts of the Apostles, Wisdom of Solomon, numbered books)
    assert resolve_book("Song of Songs 2:8-14", source="usccb")["code"] == "SNG"  # type: ignore[index]
    assert resolve_book("Acts of the Apostles 2:1-11", source="usccb")["code"] == "ACT"  # type: ignore[index]
    assert resolve_book("Wisdom of Solomon 9:13-18", source="usccb")["code"] == "WIS"  # type: ignore[index]
    assert resolve_book("1 Corinthians 13:1-8", source="usccb")["code"] == "1CO"  # type: ignore[index]
    assert resolve_book("Esther C:12", source="usccb")["code"] == "EST"  # type: ignore[index]
    assert book_and_chapter("Song of Songs 2:8-14", source="usccb") == ("SNG", "2")
    assert book_and_chapter("Dc 2,8-14", source="ktcgkpv") == ("SNG", "2")

    # Namespace collisions & normalization
    assert resolve_book("Dt 1, 1-2", source="thanhlinh")["code"] == "HEB"  # type: ignore[index]
    assert resolve_book("Đnl 30, 15-20", source="thanhlinh")["code"] == "DEU"  # type: ignore[index]
    assert resolve_book("Dt 30:15-20", source="usccb")["code"] == "DEU"  # type: ignore[index]
    assert resolve_book("Xh 17, 3-7", source="thanhlinh")["code"] == "EXO"  # type: ignore[index]
    assert resolve_book("Xp 2, 3", source="thanhlinh")["code"] == "ZEP"  # type: ignore[index]
    assert normalize_citation("(Năm II): 1 1 V 18, 20-39") == "1 V 18, 20-39"
    assert normalize_citation("1Jo 2,22-28") == "1 Ga 2,22-28"
    assert normalize_citation("Hebrews 1:1-2") == "Hr 1:1-2"
    assert normalize_citation("Judic 13, 2-7") == "Tl 13, 2-7"


@pytest.mark.unit()
def test_holy_week_computus():
    assert easter_sunday(2026) == date(2026, 4, 5)
    assert easter_sunday(2027) == date(2027, 3, 28)
    assert is_holy_week(date(2026, 3, 28)) is False
    assert is_holy_week(date(2026, 3, 29)) is True  # Palm Sunday
    assert is_holy_week(date(2026, 4, 4)) is True  # Holy Saturday / Easter Vigil
    assert is_holy_week(date(2026, 4, 5)) is False  # Easter Sunday


@pytest.mark.unit()
def test_fixture_solemnity_jan_1_2026():
    parsed_date, rec = parse_thanhlinh_html(_load_fixture(368), slug=368)
    assert parsed_date == date(2026, 1, 1) and rec is not None
    assert rec["season"] == "Christmas"
    assert rec["title"] == "Thánh Ma-ri-a Mẹ Thiên Chúa"
    r = rec["readings"]
    assert r["firstReading"] == "Ds 6, 22-27"
    assert r["firstReadingText"].startswith('"Họ sẽ kêu cầu danh Ta')
    assert "Trích sách Dân Số." in r["firstReadingText"]
    assert r["firstReadingText"].endswith("Đó là lời Chúa.")
    assert "\n" in r["firstReadingText"]
    assert "\u00d0" not in r["firstReadingText"]
    assert r["psalm"] == "Tv 66, 2-3. 5. 6 và 8"
    assert r["psalmRefrain"] == "Xin Thiên Chúa xót thương và ban phúc lành cho chúng con (c. 2a)."
    assert r["psalmText"].startswith("Đáp: Xin Thiên Chúa")
    assert "\u00d0" not in r["psalmText"]
    assert r["secondReading"] == "Gl 4, 4-7"
    assert r["secondReadingText"].startswith('"Thiên Chúa đã sai Con Ngài')
    assert r["secondReadingText"].endswith("Đó là lời Chúa.")
    assert r["gospelAcclamation"] == "Hr 1, 1-2"
    assert r["gospel"] == "Lc 2, 16-21"
    assert r["gospelText"].startswith('"Họ đã gặp thấy Maria')
    assert r["gospelText"].endswith("Đó là lời Chúa.")
    assert "\u00d0" not in r["gospelText"]
    assert list(r.keys()) == [
        "firstReading",
        "firstReadingText",
        "psalm",
        "psalmRefrain",
        "psalmText",
        "secondReading",
        "secondReadingText",
        "gospelAcclamation",
        "gospelAcclamationText",
        "gospel",
        "gospelText",
    ]


@pytest.mark.unit()
def test_fixture_ash_wednesday_stops_before_mung_2_tet():
    parsed_date, rec = parse_thanhlinh_html(_load_fixture(416), slug=416)
    assert parsed_date == date(2026, 2, 18) and rec is not None
    assert rec["season"] == "Lent"
    assert rec["title"] == "Thứ Tư lễ tro"
    r = rec["readings"]
    assert r["firstReading"] == "Ge 2, 12-18"
    assert "Trích sách Tiên tri Giô-en." in r["firstReadingText"]
    assert r["secondReading"] == "2 Cr 5, 20 – 6,2"
    assert "Cô-rin-tô" in r["secondReadingText"]
    assert r["gospelAcclamation"] == "Tv 95:8"
    assert r["gospel"] == "Mt 6, 1-6. 16-18"
    assert r["gospelText"].startswith("“Cha ngươi, Đấng thấu suốt mọi bí ẩn")
    assert "Mùng 2 Tết" not in r["gospelText"]
    assert "Hc 44" not in r["gospelText"]


@pytest.mark.unit()
def test_fixture_palm_sunday_holy_week_and_passion_gospel():
    parsed_date, rec = parse_thanhlinh_html(_load_fixture(455), slug=455)
    assert parsed_date == date(2026, 3, 29) and rec is not None
    assert rec["season"] == "Holy Week"
    r = rec["readings"]
    assert r["firstReading"] == "Is 50, 4-7"
    assert "Tôi đã đưa lưng cho kẻ đánh tôi" in r["firstReadingText"]
    assert "con lừa mẹ" not in r["firstReadingText"]
    assert r["secondReading"] == "Pl 2, 6-11"
    assert "thân phận tôi đòi" in r["secondReadingText"]
    assert r["gospel"] == "Mt 26, 14 – 27, 66 (bài dài)"
    assert "Giuđa Iscariô" in r["gospelText"]
    assert "Hoặc đọc bài vắn này" not in r["gospelText"]
    assert r["gospelText"].count("Quan lại hỏi:") == 1


@pytest.mark.unit()
def test_fixture_easter_vigil_all_seven_readings_and_holy_week():
    parsed_date, rec = parse_thanhlinh_html(_load_fixture(461), slug=461)
    assert parsed_date == date(2026, 4, 4) and rec is not None
    assert rec["season"] == "Holy Week"
    r = rec["readings"]
    assert r["firstReading"] == "St 1, 1 – 2, 2 {hoặc 1, 1. 26-31a}"
    assert "Hoặc bài vắn này" not in r["firstReadingText"]
    assert "qua một buổi chiều" in r["firstReadingText"].lower()
    assert r["secondReading"] == "St 22, 1-18 (Bài dài)"
    assert "Áp-ra-ham dậy sớm" in r["secondReadingText"]
    assert "Hoặc đọc bài vắn này" not in r["secondReadingText"]
    add = r["additionalReadings"]
    assert add["secondPsalm"] == "Tv 15, 5 và 8. 9-10. 11"
    assert add["thirdReading"] == "Xh 14, 15 – 15, 1"
    assert "giữa lòng biển khô cạn" in add["thirdReadingText"]
    assert add["fourthReading"] == "Is 54, 5-14"
    assert "Tiên tri Isaia" in add["fourthReadingText"]
    assert add["fifthReading"] == "Is 55, 1-11"
    assert "tất cả những ai khát nước" in add["fifthReadingText"]
    assert add["sixthReading"] == "Br 3, 9-15. 32 – 4, 4"
    assert "Ba-rúc" in add["sixthReadingText"]
    assert add["seventhReading"] == "Ed 36, 16-17a. 18-28"
    assert "quả tim bằng thịt" in add["seventhReadingText"]
    assert "quả tim trong sạch" not in add["seventhPsalmText"]
    assert add["epistle"] == "Rm 6, 3-11"
    assert "chịu phép rửa trong Đức Giê-su Ki-tô" in add["epistleText"]
    assert (
        "secondPsalm" not in r
        and "thirdReading" not in r
        and "thirdReadingText" not in r
        and "epistle" not in r
        and "epistleText" not in r
    )
    assert list(r.keys()).index("additionalReadings") < list(r.keys()).index("gospelAcclamation")
    assert r["gospelAcclamation"] == "Tv 117, 1-2. 16ab-17. 22-23"
    assert "1. Hãy cảm tạ Chúa" in r["gospelAcclamationText"]
    assert r["gospel"] == "Mt 28, 1-10"
    assert "Ma-ri-a Ma-đa-lê-na" in r["gospelText"]


@pytest.mark.unit()
def test_fixture_may_1_discards_unstructured_preamble():
    parsed_date, rec = parse_thanhlinh_html(_load_fixture(488), slug=488)
    assert parsed_date == date(2026, 5, 1) and rec is not None
    assert rec["season"] == "Easter"
    r = rec["readings"]
    assert r["firstReading"] == "Cv 13, 26-33"
    assert "bác thợ mộc" not in r["firstReadingText"]
    assert "Antiôkia thuộc xứ Pisiđia" in r["firstReadingText"]
    assert r["psalm"] == "Tv 2, 6-7. 8-9. 10-11"
    assert r["psalmRefrain"] == "Con là thái tử của Cha, hôm nay Cha đã sinh thành ra Con (c. 7)."
    assert r["gospel"] == "Ga 14, 1-6"
    assert "Ông Tôma thưa Người" in r["gospelText"]


@pytest.mark.unit()
def test_fixture_colonless_gospel_heading():
    parsed_date, rec = parse_thanhlinh_html(_load_fixture(512), slug=512)
    assert parsed_date == date(2026, 5, 25) and rec is not None
    r = rec["readings"]
    assert r["firstReading"] == "St 3,9-15.20"
    assert "Sau khi Ađam ăn trái cấm" in r["firstReadingText"]
    assert "Các Tông đồ đồng tâm" not in r["firstReadingText"]
    assert r["gospel"] == "Ga 19, 25-27"
    assert "Đứng gần thập giá Đức Giê-su" in r["gospelText"]
    assert "Tin Mừng" not in r["gospelAcclamationText"]


@pytest.mark.unit()
def test_colonless_alleluia_heading():
    html = (
        '<div class="sub-heading"><h4>Thứ tư 28/10/2026</h4><h4>Mùa thường niên</h4></div>'
        '<div class="article-body-content"><div class="field--name-body">'
        "<p>Bài Đọc I: Ep 2, 19-22</p>"
        "<p>Đáp Ca: Tv 18, 2-3</p><p>Đáp: Tiếng họ vang.</p><p>1. Trời xanh.</p>"
        "<p>Alleluia Mc 10:45</p>"
        "<p>Alleluia, alleluia! - Con Người đến để phục vụ, và hiến mạng sống làm giá chuộc muôn người. - Alleluia.</p>"
        "<p>Phúc Âm: Lc 6, 12-19</p>"
        "</div></div>"
    )
    _, rec = parse_thanhlinh_html(html, slug=275)
    assert rec is not None
    r = rec["readings"]
    assert r["gospelAcclamation"] == "Mc 10:45"
    assert "Con Người đến để phục vụ" in r["gospelAcclamationText"]
    assert "Alleluia Mc 10:45" not in r["psalmText"]


@pytest.mark.unit()
def test_fixture_christmas_eve_captures_additional_masses():
    parsed_date, rec = parse_thanhlinh_html(_load_fixture(725), slug=725)
    assert parsed_date == date(2026, 12, 24) and rec is not None
    assert rec["readings"]["firstReading"] == "Is 62, 1-5"
    assert "triều thiên vinh hiển" in rec["readings"]["firstReadingText"]
    assert rec["readings"]["gospel"] == "Mt 1, 1-25 (bài dài)"
    assert "Sách gia phả của Chúa Giêsu Kitô" in rec["readings"]["gospelText"]
    assert "Hoặc đọc bài vắn này" not in rec["readings"]["gospelText"]
    assert rec["readings"]["gospelText"].count("Giuse bạn của bà") == 0
    additional = rec.get("additionalMasses") or []
    names = [m["name"] for m in additional]
    assert "Lễ Nửa Đêm" in names
    assert "Lễ Rạng Đông" in names
    midnight = next(m for m in additional if m["name"] == "Lễ Nửa Đêm")
    assert midnight["readings"]["firstReading"] == "Is 9, 2-4. 6-7 (Hr 1-3. 5-6)"
    assert "Dân tộc bước đi trong u tối" in midnight["readings"]["firstReadingText"]
    assert "Ân sủng của Thiên Chúa" in midnight["readings"]["secondReadingText"]
    assert midnight["readings"]["gospel"] == "Lc 2, 1-14"
    assert "hoàng đế Cêsarê Augustô" in midnight["readings"]["gospelText"]


@pytest.mark.unit()
def test_inline_tags_do_not_inject_stray_spaces():
    html = (
        '<div class="sub-heading"><h4>Thứ hai 02/02/2026</h4><h4>Mùa thường niên</h4></div>'
        '<div class="article-body-content"><div class="field--name-body">'
        "<p><strong>Bài Đọc I: Ml 3, 1-4</strong></p>"
        "<p><strong>Đáp Ca: Tv 23, 7. 8</strong></p>"
        "<p><strong>Đáp: Vua vinh hiển.</strong></p><p>1. Hỡi cửa thành.</p>"
        "<p><strong>Alleluia: Lc 2, 32</strong></p><p>Alleluia!</p>"
        "<p><strong>Phúc Âm: Lc 2, 22-32 [<span>hoặc 22-40</span>]</strong></p>"
        "</div></div>"
    )
    _, rec = parse_thanhlinh_html(html, slug=400)
    assert rec is not None
    assert rec["readings"]["gospel"] == "Lc 2, 22-32 [hoặc 22-40]"


@pytest.mark.unit()
def test_option_b_ktcgkpv_matches_us_aligned_option_and_rejects_vn_mismatch():
    # 11-21: ktcg[0] is Presentation proper, ktcg[1] is Ngày thường (matches USCCB & thanhlinh)
    payload_nov21 = {
        "success": True,
        "data": {
            "mass_reading": [
                {
                    "date_info": {"season": "ORD", "rank": "lễ nhớ bắt buộc"},
                    "display_text": "Đức Mẹ dâng mình",
                    "reading1": [{"INDEXING": "Dcr 2,14-17", "INDEXING_2": "Lc 1,46-55"}],
                    "gospel": [{"INDEXING": "Mt 12,46-50", "CONTENT_2": "<p>Ha-lê-lui-a.</p>"}],
                    "is_special": False,
                },
                {
                    "date_info": {"season": "ORD"},
                    "display_text": "Ngày thường",
                    "reading1": [{"INDEXING": "Kh 11,4-12", "INDEXING_2": "Tv 143,1-2"}],
                    "gospel": [{"INDEXING": "Lc 20,27-40", "CONTENT_2": "<p>Ha-lê-lui-a.</p>"}],
                    "is_special": False,
                },
            ]
        },
    }
    rec = parse_ktcgkpv_payload(
        payload_nov21,
        date(2026, 11, 21),
        reference_readings={"firstReading": "Kh 11, 4-12", "gospel": "Lc 20, 27-40"},
    )
    assert rec is not None
    assert rec["title"] == "Ngày thường"
    assert rec["readings"]["firstReading"] == "Kh 11,4-12"
    assert rec["readings"]["gospel"] == "Lc 20,27-40"

    # 11-24: Vietnam Solemnity (2 Mcb 7 / Lc 9) has no match for USCCB weekday (Kh 14 / Lc 21) -> returns None
    payload_nov24 = {
        "success": True,
        "data": {
            "mass_reading": [
                {
                    "date_info": {"season": "ORD", "rank": "lễ trọng"},
                    "display_text": "THÁNH AN-RÊ TRẦN AN DŨNG LẠC",
                    "reading1": [{"INDEXING": "2 Mcb 7,1.20-23", "INDEXING_2": "Tv 125,1-6"}],
                    "gospel": [{"INDEXING": "Lc 9,23-26", "CONTENT_2": "<p>Ha-lê-lui-a.</p>"}],
                    "is_special": False,
                }
            ]
        },
    }
    assert (
        parse_ktcgkpv_payload(
            payload_nov24,
            date(2026, 11, 24),
            reference_readings={"firstReading": "Kh 14, 14-19", "gospel": "Lc 21, 5-11"},
        )
        is None
    )

    # 01-10: Baptism of the Lord -> picks reading1[1] (Is 42) and reading2[1] (Cv 10) matching USCCB/thanhlinh
    payload_jan10 = {
        "success": True,
        "data": {
            "mass_reading": [
                {
                    "date_info": {"season": "CHR", "rank": "lễ kính"},
                    "display_text": "LỄ CHÚA GIÊ-SU CHỊU PHÉP RỬA",
                    "reading1": [
                        {"INDEXING": "Is 55,1-11", "INDEXING_2": "Is 12,2-6"},
                        {"INDEXING": "Is 42,1-4.6-7", "INDEXING_2": "Tv 28,1a-4"},
                    ],
                    "reading2": [{"INDEXING": "1 Ga 5,1-9"}, {"INDEXING": "Cv 10,34-38"}],
                    "gospel": [{"INDEXING": "Mc 1,7-11", "CONTENT_2": "<p>Ha-lê-lui-a.</p>"}],
                    "is_special": False,
                }
            ]
        },
    }
    rec_jan10 = parse_ktcgkpv_payload(
        payload_jan10,
        date(2027, 1, 10),
        reference_readings={
            "firstReading": "Is 42, 1-4. 6-7",
            "secondReading": "Cv 10, 34-38",
            "gospel": "Mc 1, 6b-11",
        },
    )
    assert rec_jan10 is not None
    assert rec_jan10["readings"]["firstReading"] == "Is 42,1-4.6-7"
    assert rec_jan10["readings"]["secondReading"] == "Cv 10,34-38"


@pytest.mark.unit()
def test_ktcgkpv_christmas_eve_and_day_preserve_additional_masses():
    payload_dec24 = {
        "success": True,
        "data": {
            "mass_reading": [
                {
                    "date_info": {"season": "ADV"},
                    "display_text": "Thánh lễ Ban Sáng",
                    "reading1": [{"INDEXING": "2 Sm 7,1-5", "INDEXING_2": "Tv 88,2-5"}],
                    "gospel": [{"INDEXING": "Lc 1,67-79", "CONTENT_2": "<p>Ha-lê-lui-a.</p>"}],
                    "is_special": False,
                },
                {
                    "date_info": {"season": "CHR", "rank": "lễ trọng"},
                    "display_text": "LỄ GIÁNG SINH - Thánh lễ Vọng",
                    "reading1": [{"INDEXING": "Is 62,1-5", "INDEXING_2": "Tv 88,4-5"}],
                    "reading2": [{"INDEXING": "Cv 13,16-17"}],
                    "gospel": [{"INDEXING": "Mt 1,1-25", "CONTENT_2": "<p>Ha-lê-lui-a.</p>"}],
                    "is_special": False,
                },
                {
                    "date_info": {"season": "CHR", "rank": "lễ trọng"},
                    "display_text": "LỄ GIÁNG SINH - Thánh lễ Ban Đêm",
                    "reading1": [{"INDEXING": "Is 9,1-6", "INDEXING_2": "Tv 95,1-3"}],
                    "reading2": [{"INDEXING": "Tt 2,11-14"}],
                    "gospel": [{"INDEXING": "Lc 2,1-14", "CONTENT_2": "<p>Ha-lê-lui-a.</p>"}],
                    "is_special": False,
                },
            ]
        },
    }
    rec = parse_ktcgkpv_payload(
        payload_dec24,
        date(2026, 12, 24),
        thanhlinh_link="https://thanhlinh.net/loi-chua-725",
    )
    assert rec is not None
    assert rec["title"] == "Thánh lễ Ban Sáng"
    assert rec["readings"]["firstReading"] == "2 Sm 7,1-5"
    assert len(rec["additionalMasses"]) == 2
    assert rec["additionalMasses"][0]["readings"]["firstReading"] == "Is 62,1-5"
    assert rec["additionalMasses"][1]["readings"]["firstReading"] == "Is 9,1-6"
    keys = list(rec.keys())
    assert (
        keys.index("source")
        < keys.index("title")
        < keys.index("readings")
        < keys.index("sourceLink")
        < keys.index("thanhlinhLink")
        < keys.index("apiEndpoint")
        < keys.index("additionalMasses")
    )


@pytest.mark.unit()
def test_multi_mass_solemnity_prefers_day_mass_and_baptism_is_christmas():
    html_jun29 = (
        '<div class="sub-heading"><h4>Thứ hai 29/06/2026</h4><h4>Mùa thường niên</h4></div>'
        '<div class="article-body-content"><div class="field--name-body">'
        "<p><strong>Lễ Vọng</strong></p>"
        "<p>Bài Đọc I: Cv 3, 1-10</p><p>Đáp Ca: Tv 18, 2-3</p><p>Đáp: Tiếng họ vang.</p><p>1. Trời xanh.</p>"
        "<p>Alleluia: Ga 21, 17</p><p>Alleluia!</p><p>Phúc Âm: Ga 21, 15-19</p>"
        "<p><strong>Lễ Chính Ngày</strong></p>"
        "<p>Bài Đọc I: Cv 12, 1-11</p><p>Đáp Ca: Tv 33, 2-3</p><p>Đáp: Chúa giải thoát.</p><p>1. Tôi chúc tụng.</p>"
        "<p>Alleluia: Mt 16, 18</p><p>Alleluia!</p><p>Phúc Âm: Mt 16, 13-19</p>"
        "</div></div>"
    )
    _, rec = parse_thanhlinh_html(html_jun29, slug=547)
    assert rec is not None
    assert rec["readings"]["firstReading"] == "Cv 12, 1-11"
    assert rec["readings"]["gospel"] == "Mt 16, 13-19"
    assert len(rec["additionalMasses"]) == 1
    assert rec["additionalMasses"][0]["name"] == "Lễ Vọng"
    assert rec["additionalMasses"][0]["readings"]["firstReading"] == "Cv 3, 1-10"

    html_baptism = (
        '<div class="sub-heading"><h4>Chủ nhật 11/01/2026</h4>'
        "<h4>Tuần 1 Mùa thường niên Năm A</h4><h4>Lễ Chúa Giêsu Chịu Phép Rửa</h4></div>"
        '<div class="article-body-content"><div class="field--name-body">'
        "<p>Bài Đọc I: Is 42, 1-4</p><p>Đáp Ca: Tv 28, 1a</p><p>Đáp: Chúa ban bình an.</p><p>1. Hãy dâng Chúa.</p>"
        "<p>Alleluia: Mc 9, 6</p><p>Alleluia!</p><p>Phúc Âm: Mt 3, 13-17</p>"
        "</div></div>"
    )
    _, rec_bap = parse_thanhlinh_html(html_baptism, slug=397)
    assert rec_bap is not None and rec_bap["season"] == "Christmas"


@pytest.mark.unit()
def test_sync_ktcgkpv_skips_dates_without_thanhlinh_baseline(tmp_path: Path, monkeypatch):
    def fail_if_called(*args, **kwargs):  # pragma: no cover - must never hit network
        raise AssertionError("Should not call ktcgkpv without a thanhlinh baseline")

    monkeypatch.setattr("src.scraper._request_with_retry", fail_if_called)
    written = sync_ktcgkpv_year(2026, delay=0.0, readings_dir=tmp_path, reference_date=date(2026, 6, 10))
    assert written == 0


@pytest.mark.unit()
def test_overrides_applied_and_validator_catches_errors(tmp_path: Path):
    html_727 = (
        '<div class="sub-heading"><h4>Thứ bảy 26/12/2026</h4><h4>Mùa giáng sinh</h4></div>'
        '<div class="article-body-content"><div class="field--name-body">'
        "<p>Bài Đọc I:</p><p>Đáp Ca: Tv 30, 3cd-4</p><p>Đáp: Lạy Chúa.</p><p>1. Xin Chúa.</p>"
        "<p>Alleluia: Tv 117, 26a</p><p>Alleluia!</p><p>Phúc Âm: Mt 10, 17-22</p>"
        "</div></div>"
    )
    _, rec = parse_thanhlinh_html(html_727, slug=727)
    assert rec is not None and rec["readings"]["firstReading"] == "Cv 6, 8-10; 7, 54-59"

    bad = tmp_path / "01-03.json"
    bad.write_text(
        '{"date":"2026-01-03","monthDay":"1/3","season":"Christmas","source":"thanhlinh",'
        '"readings":{"firstReading":"Sirarch 2,29-3,","firstReadingText":"Ðọc sách.","psalm":"Tv 97, 1-4",'
        '"psalmRefrain":"A","psalmText":"Ðáp: A","epistleText":"Top level","gospelAcclamationText":"Alleluia.",'
        '"gospel":"Ga 1, 29-34"},'
        '"sourceLink":"https://thanhlinh.net/loi-chua-370",'
        '"apiEndpoint":"https://andrewtran03.github.io/catholic-readings-vietnamese-api/readings/2026/01-03.json"}',
        encoding="utf-8",
    )
    errs, warns = validate_file(2026, bad)
    assert any("Unknown Bible book" in e for e in errs)
    assert any("U+00D0" in e for e in errs)
    assert any("additionalReadings" in e for e in errs)
    assert any("gospelText" in w for w in warns)

    # Index consistency check catches stale index.json
    r_dir = tmp_path / "readings"
    y_dir = r_dir / "2026"
    y_dir.mkdir(parents=True)
    (y_dir / "12-26.json").write_text(
        '{"date":"2026-12-26","monthDay":"12/26","season":"Christmas","source":"thanhlinh",'
        '"readings":{"firstReading":"Cv 6, 8-10","psalm":"Tv 30, 3cd-4","gospel":"Mt 10, 17-22"},'
        '"sourceLink":"https://thanhlinh.net/loi-chua-727","thanhlinhLink":"https://thanhlinh.net/loi-chua-727",'
        '"apiEndpoint":"https://andrewtran03.github.io/catholic-readings-vietnamese-api/readings/2026/12-26.json"}',
        encoding="utf-8",
    )
    idx_file = r_dir / "index.json"
    rebuild_index(r_dir, idx_file)
    assert validate_index(r_dir, idx_file) == []
    idx_file.write_text('{"years": {}}', encoding="utf-8")
    assert validate_index(r_dir, idx_file) != []


@pytest.mark.unit()
def test_reading_text_edge_cases_sequence_bare_header_and_ktcgkpv():
    # Sequence (Ca Tiếp Liên) must not bleed into secondReadingText; bare Bài Đọc I still captures text
    html = (
        '<div class="sub-heading"><h4>Chủ nhật 05/04/2026</h4><h4>Mùa phục sinh</h4></div>'
        '<div class="article-body-content"><div class="field--name-body">'
        "<p>Bài Đọc I:</p>"
        "<p>Trích sách Công Vụ.</p>"
        "<p>Ông Phêrô lên tiếng.</p>"
        "<p>-----------</p>"
        "<p>Hoặc (bài vắn): Cv 10, 34a</p><p>Bài vắn bỏ qua.</p>"
        "<p>Đáp Ca: Tv 117, 1-2</p><p>Đáp: Đây là ngày.</p><p>1. Hãy cảm tạ.</p>"
        "<p>Bài Đọc II: Cl 3, 1-4</p>"
        "<p>Trích thư Côlôsê.</p><p>Anh em đã được trỗi dậy.</p>"
        "<p>Ca Tiếp Liên</p><p>Nào dâng lời ca ngợi.</p>"
        "<p>Alleluia: 1 Cr 5, 7b-8a</p><p>Alleluia!</p>"
        "<p>Phúc Âm: Ga 20, 1-9</p>"
        "<p>Tin Mừng theo Thánh Gioan.</p><p>Sáng sớm ngày thứ nhất.</p>"
        "</div></div>"
    )
    _, rec = parse_thanhlinh_html(html, slug=727)
    assert rec is not None
    r = rec["readings"]
    assert r["firstReading"] == "Cv 6, 8-10; 7, 54-59"
    assert r["firstReadingText"] == "Trích sách Công Vụ.\nÔng Phêrô lên tiếng."
    assert "Bài vắn" not in r["firstReadingText"]
    assert r["secondReadingText"] == "Trích thư Côlôsê.\nAnh em đã được trỗi dậy."
    assert "Ca Tiếp Liên" not in r["secondReadingText"]
    assert "Nào dâng lời ca ngợi" not in r["secondReadingText"]
    assert r["gospelText"] == "Tin Mừng theo Thánh Gioan.\nSáng sớm ngày thứ nhất."

    # ktcgkpv payload extracts EPITOMIZE, LEAD (without holycross glyph), and CONTENT paragraphs/poems
    payload = {
        "success": True,
        "data": {
            "mass_reading": [
                {
                    "date_info": {"season": "ADV"},
                    "display_text": "Thứ Ba tuần 3 Mùa Vọng",
                    "reading1": [
                        {
                            "INDEXING": "Xp 3,1-2.9-13",
                            "EPITOMIZE": "Ơn cứu độ thời Đấng Mê-si-a.",
                            "LEAD": "Bài trích sách ngôn sứ Xô-phô-ni-a.",
                            "CONTENT": (
                                "<p><sup>1</sup> Đức Chúa phán như sau :</p>"
                                '<p class="poem"><sup></sup><span>Khốn cho thành phản loạn,</span><br />'
                                "<sup>2</sup><span>không nghe tiếng kêu mời.</span></p>"
                            ),
                            "INDEXING_2": "Tv 33,2-3",
                            "CONTENT_2": '<p class="response"><span class="pre">Đ.</span><span class="body">Kẻ nghèo kêu xin.</span></p><p class="leading"><sup>2</sup><span>Tôi chúc tụng.</span></p>',
                        }
                    ],
                    "reading2": [
                        {
                            "INDEXING": "Tt 3,4-7",
                            "EPITOMIZE": "Vì thương xót.",
                            "LEAD": "Bài trích thư ông Ti-tô.",
                            "CONTENT": "<p><sup>4</sup> Anh thân mến.<sup>5</sup> Người đã cứu.</p>",
                        }
                    ],
                    "gospel": [
                        {
                            "INDEXING": "Mt 21,28-32",
                            "EPITOMIZE": "Ông Gio-an đã đến.",
                            "LEAD": '<span class="holycross">&#x2720;</span>Tin Mừng theo thánh Mát-thêu.',
                            "CONTENT": "<p><sup>28</sup> Khi ấy, Đức Giê-su nói :</p><p><sup>29</sup> Nó đáp : Không muốn!</p>",
                            "CONTENT_2": "<p>Ha-lê-lui-a.</p>",
                        }
                    ],
                    "is_special": False,
                }
            ]
        },
    }
    ktcg_rec = parse_ktcgkpv_payload(payload, date(2026, 12, 15))
    assert ktcg_rec is not None
    kr = ktcg_rec["readings"]
    assert kr["firstReadingText"] == (
        "Ơn cứu độ thời Đấng Mê-si-a.\n"
        "Bài trích sách ngôn sứ Xô-phô-ni-a.\n"
        "Đức Chúa phán như sau:\n"
        "Khốn cho thành phản loạn,\n"
        "không nghe tiếng kêu mời."
    )
    assert kr["secondReadingText"] == "Vì thương xót.\nBài trích thư ông Ti-tô.\nAnh thân mến. Người đã cứu."
    assert kr["gospelText"] == (
        "Ông Gio-an đã đến.\nTin Mừng theo thánh Mát-thêu.\nKhi ấy, Đức Giê-su nói:\nNó đáp: Không muốn!"
    )


@pytest.mark.unit()
def test_2025_thanhlinh_edge_cases_and_override():
    assert normalize_citation("NĂM I St 18, 1-15") == "St 18, 1-15"
    assert normalize_citation("x2 Tx 2:14") == "x. 2 Tx 2:14"
    assert normalize_citation("Xh 3, 13-20") == "Xh 3, 13-20"

    # Alleluia – Alleluia prose body, combined Lenten acclamation header, Đọc Bài I, and prose safety
    html_accl = (
        '<div class="sub-heading"><h4>Thứ năm 13/02/2025</h4><h4>Mùa thường niên</h4></div>'
        '<div class="article-body-content"><div class="field--name-body">'
        "<p>Đọc Bài I: Cv 14, 18-27</p>"
        "<p>Đọc bài văn này để suy niệm.</p>"
        "<p>Đáp Ca: Tv 144, 10-11</p><p>Đáp: Lạy Chúa.</p><p>1. Mọi công cuộc.</p>"
        "<p>Alleluia</p>"
        "<p>Alleluia – Alleluia – Lạy Chúa, xin hãy phán; Chúa có lời ban sự sống đời đời – Alleluia.</p>"
        "<p>Phúc Âm: Mc 7, 24-30</p><p>Tin Mừng theo Thánh Marcô.</p>"
        "</div></div>"
    )
    _, rec_accl = parse_thanhlinh_html(html_accl, slug=16)
    assert rec_accl is not None
    r_accl = rec_accl["readings"]
    assert r_accl["firstReading"] == "Cv 14, 18-27"
    assert "Đọc bài văn này" in r_accl["firstReadingText"]
    assert "gospelAcclamation" not in r_accl
    assert r_accl["gospelAcclamationText"].startswith("Alleluia – Alleluia – Lạy Chúa")

    # Combined Alleluia hoặc Câu Xướng Trước Phúc Âm + x2 Tx + unparenthesized NĂM I + headerless Alleluia body
    html_lenten = (
        '<div class="sub-heading"><h4>Thứ hai 24/03/2025</h4><h4>Mùa chay</h4></div>'
        '<div class="article-body-content"><div class="field--name-body">'
        "<p>BÀI ĐỌC I: NĂM I St 18, 1-15</p><p>Trích sách Sáng Thế.</p>"
        "<p>Đáp Ca: Tv 39, 7-8a</p><p>Đáp: Này con xin đến.</p><p>1. Hy sinh.</p>"
        "<p>Alleluia hoặc Câu Xướng Trước Phúc Âm: Ga 1, 14ab</p>"
        "<p>(Mùa Chay: bỏ Alleluia)</p><p>Ngôi Lời đã hoá thành nhục thể.</p>"
        "<p>Phúc Âm: Lc 1, 26-38</p><p>Tin Mừng theo Thánh Luca.</p>"
        "</div></div>"
    )
    _, rec_lenten = parse_thanhlinh_html(html_lenten, slug=86)
    assert rec_lenten is not None
    assert rec_lenten["readings"]["firstReading"] == "St 18, 1-15"
    assert rec_lenten["readings"]["gospelAcclamation"] == "Ga 1, 14ab"
    assert "Ngôi Lời đã hoá thành nhục thể." in rec_lenten["readings"]["gospelAcclamationText"]

    # Headerless Alleluia body after psalm + Alleluia: Gc 1:21bc with dash body + 2025-12-26 override
    html_no_hdr = (
        '<div class="sub-heading"><h4>Thứ sáu 26/12/2025</h4><h4>Mùa giáng sinh</h4></div>'
        '<div class="article-body-content"><div class="field--name-body">'
        "<p>Bài Đọc I:</p><p>Trích sách Tông Đồ Công Vụ.</p>"
        "<p>Đáp Ca: Tv 30, 3cd-4</p><p>Đáp: Lạy Chúa.</p><p>1. Xin Chúa nên núi đá.</p>"
        '<p>Alleluia, alleluia!"Người đã gánh lấy các bệnh tật của chúng ta". Alleluia.</p>'
        "<p>Phúc Âm: Mt 10, 17-22</p><p>Tin Mừng theo Thánh Matthêu.</p>"
        "</div></div>"
    )
    _, rec_361 = parse_thanhlinh_html(html_no_hdr, slug=361)
    assert rec_361 is not None
    r_361 = rec_361["readings"]
    assert r_361["firstReading"] == "Cv 6, 8-10; 7, 54-59"
    assert "Alleluia" not in r_361["psalmText"]
    assert r_361["gospelAcclamationText"].startswith("Alleluia, alleluia!")

    # Pre-Oct 16, 2025 shifted sub-headings prefer the embedded USCCB link date (including suffixed/yearless URLs)
    html_shifted_sunday = (
        '<div class="sub-heading"><h4>Thứ bảy 07/06/2025</h4><h4>Mùa phục sinh Năm C</h4></div>'
        '<div class="article-body-content"><div class="field--name-body">'
        '<p><a href="https://bible.usccb.org/bible/readings/060825-Day.cfm">USCCB</a></p>'
        "<p>Bài Đọc I: Cv 2, 1-11</p><p>Chúa Thánh Thần.</p>"
        "<p>Đáp Ca: Tv 103, 1ab</p><p>Đáp: Lạy Chúa.</p><p>1. Chúc tụng Chúa.</p>"
        "<p>Bài Đọc II: 1 Cr 12, 3b-7</p><p>Không ai có thể.</p>"
        "<p>Alleluia: Ga 14, 16</p><p>Alleluia!</p>"
        "<p>Phúc Âm: Ga 20, 19-23</p><p>Vào chiều ngày thứ nhất.</p>"
        "</div></div>"
    )
    shifted_date, rec_shifted = parse_thanhlinh_html(html_shifted_sunday, slug=163)
    assert shifted_date == date(2025, 6, 8) and rec_shifted is not None
    assert rec_shifted["readings"]["secondReading"] == "1 Cr 12, 3b-7"

    html_yearless_usccb = (
        '<div class="sub-heading"><h4>Thứ tư 30/04/2025</h4><h4>Mùa phục sinh</h4></div>'
        '<div class="article-body-content"><div class="field--name-body">'
        '<p><a href="https://bible.usccb.org/bible/readings/0501-memorial-joseph-worker.cfm">USCCB</a></p>'
        "<p>Bài Đọc I: St 1, 26 – 2, 3</p><p>Thiên Chúa phán.</p>"
        "<p>Đáp Ca: Tv 89, 2</p><p>Đáp: Lạy Chúa.</p><p>1. Trước khi.</p>"
        "<p>Phúc Âm: Mt 13, 54-58</p><p>Người về quê.</p>"
        "</div></div>"
    )
    may1_date, _ = parse_thanhlinh_html(html_yearless_usccb, slug=123)
    assert may1_date == date(2025, 5, 1)


@pytest.mark.unit()
def test_title_extraction_for_ktcgkpv_and_thanhlinh():
    # thanhlinh normalizes U+00D0 ('Ð') in sub-heading titles (loi-chua-512: 'Ðức Trinh Nữ Maria, Mẹ Hội Thánh')
    _, rec_512 = parse_thanhlinh_html(_load_fixture(512), slug=512)
    assert rec_512 is not None
    assert rec_512["title"] == "Đức Trinh Nữ Maria, Mẹ Hội Thánh"
    assert "\u00d0" not in rec_512["title"]

    # thanhlinh single non-date subheading uses that heading cleanly (loi-chua-488: 'Tuần 4 Mùa phục sinh Năm chẵn')
    _, rec_488 = parse_thanhlinh_html(_load_fixture(488), slug=488)
    assert rec_488 is not None
    assert rec_488["title"] == "Tuần 4 Mùa phục sinh Năm chẵn"

    # thanhlinh multi-Mass page appends the selected primary Mass name (loi-chua-725: 'Lễ Vọng')
    _, rec_725 = parse_thanhlinh_html(_load_fixture(725), slug=725)
    assert rec_725 is not None
    assert rec_725["title"] == "Tuần 4 Mùa vọng Năm lẻ - Lễ Vọng"

    # ktcgkpv prefers daily_title when display_text is generic 'Ngày thường'
    payload_daily = {
        "success": True,
        "data": {
            "mass_reading": [
                {
                    "date_info": {"season": "ADV", "daily_title": "Chúa Nhật Tuần IV - Mùa Vọng"},
                    "display_text": "Ngày thường",
                    "reading1": [{"INDEXING": "Mk 5,1-4a", "INDEXING_2": "Tv 79,2-3"}],
                    "gospel": [{"INDEXING": "Lc 1,39-45", "CONTENT_2": "<p>Ha-lê-lui-a.</p>"}],
                    "is_special": False,
                }
            ]
        },
    }
    rec_daily = parse_ktcgkpv_payload(payload_daily, date(2026, 12, 20))
    assert rec_daily is not None
    assert rec_daily["title"] == "Chúa Nhật Tuần IV - Mùa Vọng"

    # ktcgkpv combines main_title and sub_title when distinct
    payload_jan1 = {
        "success": True,
        "data": {
            "mass_reading": [
                {
                    "date_info": {
                        "season": "CHR",
                        "main_title": "Cuối tuần Bát Nhật Giáng Sinh",
                        "sub_title": "THÁNH MA-RI-A, ĐỨC MẸ CHÚA TRỜI",
                    },
                    "display_text": "THÁNH MA-RI-A",
                    "reading1": [{"INDEXING": "Ds 6,22-27", "INDEXING_2": "Tv 66,2-3"}],
                    "gospel": [{"INDEXING": "Lc 2,16-21", "CONTENT_2": "<p>Ha-lê-lui-a.</p>"}],
                    "is_special": False,
                }
            ]
        },
    }
    rec_jan1 = parse_ktcgkpv_payload(payload_jan1, date(2027, 1, 1))
    assert rec_jan1 is not None
    assert rec_jan1["title"] == "Cuối tuần Bát Nhật Giáng Sinh - THÁNH MA-RI-A, ĐỨC MẸ CHÚA TRỜI"
