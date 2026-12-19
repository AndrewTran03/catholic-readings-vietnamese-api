# `Catholic Readings Vietnamese` API (`CRVA`)

⭐️ `Front (Landing)` Page (🏡): [`https://andrewtran03.github.io/catholic-readings-vietnamese-api/`](https://andrewtran03.github.io/catholic-readings-vietnamese-api) ⭐️

Free static JSON REST API for daily Vietnamese Catholic Mass readings hosted on GitHub Pages, inspired by [cpbjr/catholic-readings-api](https://github.com/cpbjr/catholic-readings-api) and aligned with the US Catholic (USCCB) liturgical calendar.

- **Primary source (US-aligned):** [ktcgkpv.org](https://ktcgkpv.org/readings/mass-reading) — structured JSON over its rolling `-7..+45` day window. Each day is matched across `ktcgkpv`'s `mass_reading[]` and reading option arrays against `thanhlinh.net` (1st reading + Gospel book & chapter) so US and Vietnam calendar differences (e.g., Nov 24 Vietnamese Martyrs, Dec 3 St. Francis Xavier, local Saigon feasts) never break USCCB alignment.
- **Backup & full-year source:** [thanhlinh.net](https://thanhlinh.net/) — full-year coverage, far-future lookahead beyond `+45` days, Holy Saturday / Easter Vigil, and Vietnam-vs-US divergence days.
- **Stack:** Python (`requests` + `beautifulsoup4` only — no Playwright or database tooling).

## Contributors (Built to Supplement the [`Mass-Handout`](https://github.com/thatswhatsimonsaid/MassHandout) Initiative)

- **Project Lead (and Ủy Viên `Ban Phụng Vụ`):** `Tr. Simon Nguyen`
- **Software Development (Technical):** `Tr. Andrew Tran` (**`Tech-Lead`**)
- **Consultants:**
  - **Ủy Viên `Ban Ơn Gọi`:** `Tr. Dan Dinh`
  - (And) All members of `Ban Chấp Hành Trung Ương (BCHTU) Ban Phụng Vụ`

## Endpoints

Base URL: `https://andrewtran03.github.io/catholic-readings-vietnamese-api/`

- **Daily readings:** `GET /readings/{YYYY}/{MM-DD}.json`
- **73-book crosswalk (USCCB / `ktcgkpv` / `thanhlinh`, with `PSA` `numberingSystem`):** `GET /mappings/bible_books.json`
- **Coverage manifest:** `GET /readings/index.json`

### Example Response (`/readings/2027/01-01.json`)

```json
{
  "date": "2027-01-01",
  "monthDay": "1/1",
  "season": "Christmas",
  "source": "ktcgkpv",
  "title": "Cuối tuần Bát Nhật Giáng Sinh - THÁNH MA-RI-A, ĐỨC MẸ CHÚA TRỜI",
  "readings": {
    "firstReading": "Ds 6,22-27",
    "firstReadingText": "Khi chúng kêu cầu danh Ta cho con cái Ít-ra-en, Ta sẽ ban phúc lành.\nBài trích sách Dân số.\nĐức Chúa phán với ông Mô-sê: ...",
    "psalm": "Tv 66,2-3.5.6 và 8 (Đ. c.2a)",
    "psalmRefrain": "Nguyện Chúa Trời dủ thương và chúc phúc cho chúng con.",
    "psalmText": "Đáp: Nguyện Chúa Trời dủ thương và chúc phúc cho chúng con.\n1. ...",
    "secondReading": "Gl 4,4-7",
    "secondReadingText": "Thiên Chúa đã sai Con mình tới, sinh làm con một người phụ nữ.\nBài trích thư của thánh Phao-lô tông đồ gửi tín hữu Ga-lát.\nThưa anh em, ...",
    "gospelAcclamation": "Hr 1,1-2",
    "gospelAcclamationText": "Ha-lê-lui-a. Ha-lê-lui-a. Thuở xưa, nhiều lần nhiều cách...",
    "gospel": "Lc 2,16-21",
    "gospelText": "Các người chăn chiên gặp bà Ma-ri-a, ông Giu-se và Hài Nhi. Được đủ tám ngày, người ta đặt tên cho Hài Nhi là Giê-su.\nTin Mừng Chúa Giê-su Ki-tô theo thánh Lu-ca.\nKhi ấy, ..."
  },
  "sourceLink": "https://ktcgkpv.org/readings/mass-reading",
  "thanhlinhLink": "https://thanhlinh.net/loi-chua-733",
  "apiEndpoint": "https://andrewtran03.github.io/catholic-readings-vietnamese-api/readings/2027/01-01.json"
}
```

### Example Response: Holy Saturday / Easter Vigil (`/readings/2026/04-04.json`)

```json
{
  "date": "2026-04-04",
  "monthDay": "4/4",
  "season": "Holy Week",
  "source": "thanhlinh",
  "title": "Vọng Phục Sinh",
  "readings": {
    "firstReading": "St 1, 1 – 2, 2 {hoặc 1, 1. 26-31a}",
    "firstReadingText": "“Thiên Chúa thấy mọi sự Người đã làm thật là tốt đẹp”.\nTrích sách Sáng Thế.\nTừ nguyên thuỷ ...",
    "psalm": "Tv 32, 4-5. 6-7. 12-13. 20 và 22",
    "psalmRefrain": "Địa cầu đầy ân sủng Chúa",
    "psalmText": "Đáp: Địa cầu đầy ân sủng Chúa\n1. ...",
    "secondReading": "St 22, 1-18 (Bài dài)",
    "secondReadingText": "“Của lễ hiến tế của Áp-ra-ham, Tổ phụ chúng ta”.\nTrích sách Sáng Thế.\nTrong những ngày ấy, ...",
    "additionalReadings": {
      "secondPsalm": "Tv 15, 5 và 8. 9-10. 11",
      "secondPsalmRefrain": "Lạy Chúa, xin bảo toàn con, vì con tìm nương tựa Chúa",
      "secondPsalmText": "Đáp: Lạy Chúa, xin bảo toàn con, vì con tìm nương tựa Chúa\n1. ...",
      "thirdReading": "Xh 14, 15 – 15, 1",
      "thirdReadingText": "“Con cái Israel đi vào giữa lòng biển khô cạn”.\nTrích sách Xuất Hành.\nTrong những ngày ấy, ...",
      "thirdPsalm": "Xh 15, 1-2. 3-4. 5-6. 17-18",
      "thirdPsalmRefrain": "Tôi sẽ ca tụng Chúa, vì Người uy linh cao cả",
      "thirdPsalmText": "Đáp: Tôi sẽ ca tụng Chúa, vì Người uy linh cao cả\n1. ...",
      "fourthReading": "Is 54, 5-14",
      "fourthReadingText": "“Trong tình yêu vĩnh cửu, Chúa Cứu Chuộc đã xót thương ngươi”.\nTrích sách Tiên tri Isaia.\n...",
      "fourthPsalm": "Tv 29, 2 và 4. 5-6. 11 và 12a và 13b",
      "fourthPsalmRefrain": "Lạy Chúa, con ca tụng Chúa vì đã giải thoát con",
      "fourthPsalmText": "Đáp: Lạy Chúa, con ca tụng Chúa vì đã giải thoát con\n1. ...",
      "fifthReading": "Is 55, 1-11",
      "fifthReadingText": "“Hãy đến cùng Ta và hồn các ngươi sẽ được sống.\nTa sẽ ký kết với các ngươi một giao ước vĩnh cửu”.\nTrích sách Tiên tri I-sai-a.\n...",
      "fifthPsalm": "Is 12, 2-3. 4bcd. 5-6",
      "fifthPsalmRefrain": "Các ngươi sẽ hân hoan múc nước nơi suối Đấng Cứu Độ",
      "fifthPsalmText": "Đáp: Các ngươi sẽ hân hoan múc nước nơi suối Đấng Cứu Độ\n1. ...",
      "sixthReading": "Br 3, 9-15. 32 – 4, 4",
      "sixthReadingText": "“Ngươi hãy đi trong đường ánh sáng của Chúa”.\nTrích sách Tiên tri Ba-rúc.\n...",
      "sixthPsalm": "Tv 18, 8. 9. 10. 11",
      "sixthPsalmRefrain": "Lạy Chúa, Chúa có lời ban sự sống đời đời",
      "sixthPsalmText": "Đáp: Lạy Chúa, Chúa có lời ban sự sống đời đời\n1. ...",
      "seventhReading": "Ed 36, 16-17a. 18-28",
      "seventhReadingText": "“Ta sẽ đổ trên các ngươi nước trong sạch và sẽ ban cho các ngươi quả tim mới”.\nTrích sách Tiên tri Ê-dê-ki-en.\n...",
      "seventhPsalm": "Tv 41, 3. 5bcd; Tv 42, 3. 4",
      "seventhPsalmRefrain": "Như nai rừng khát mong nguồn nước, hồn con khát Chúa, Chúa Trời ôi!",
      "seventhPsalmText": "Đáp: Như nai rừng khát mong nguồn nước, hồn con khát Chúa, Chúa Trời ôi!\n1. ...",
      "epistle": "Rm 6, 3-11",
      "epistleText": "“Chúa Ki-tô, một khi tự trong cõi chết sống lại, Người không chết nữa”.\nTrích thư Thánh Phao-lô Tông đồ gửi tín hữu Rô-ma.\n..."
    },
    "gospelAcclamation": "Tv 117, 1-2. 16ab-17. 22-23",
    "gospelAcclamationText": "Đáp: Alleluia, alleluia, alleluia.\n1. ...",
    "gospel": "Mt 28, 1-10",
    "gospelText": "“Ngài đã sống lại và sẽ đến xứ Galilêa”.\nTin Mừng Chúa Giê-su Ki-tô theo Thánh Mát-thêu.\n..."
  },
  "sourceLink": "https://thanhlinh.net/loi-chua-461",
  "thanhlinhLink": "https://thanhlinh.net/loi-chua-461",
  "apiEndpoint": "https://andrewtran03.github.io/catholic-readings-vietnamese-api/readings/2026/04-04.json"
}
```

### Special Liturgical Days & Source Formatting
- **Liturgical Season (`season`):** `"Advent" | "Christmas" | "Lent" | "Holy Week" | "Easter" | "Ordinary Time"`.
- **Holy Week** (Palm Sunday through Holy Saturday): labeled `"season": "Holy Week"`.
- **Holy Saturday / Easter Vigil** (e.g., `/readings/2026/04-04.json`): `readings.additionalReadings` nests `secondPsalm*`, `thirdReading`/`thirdReadingText`/`thirdPsalm*` through `seventhReading`/`seventhReadingText`/`seventhPsalm*`, and `epistle`/`epistleText`.
- **Full Reading Texts:** `firstReadingText`, `secondReadingText`, `gospelText` (and `additionalReadings.*Text` / `additionalMasses[].readings.*Text`) return a single `\n`-delimited string containing the full Vietnamese liturgical text (excluding short/alternative `Hoặc ...` options and verse superscripts).
- **Christmas Eve (`12-24`) & Christmas Day (`12-25`)**: top-level `readings` matches USCCB (Morning Mass on `12-24`; Mass during the Day on `12-25`), and secondary Masses (`Lễ Vọng`, `Lễ Ban Đêm`, `Lễ Rạng Đông`) are included in `additionalMasses[]`.
- **Cross-source formatting:** Check the `"source"` field (`"ktcgkpv"` vs. `"thanhlinh"`). `ktcgkpv` records use compact commas (`Ds 6,22-27`), append `(Đ. c.2a)` to `psalm`, use `Ha-lê-lui-a` / KTCGKPV psalm wording, and assemble reading texts from `EPITOMIZE`, `LEAD`, and `CONTENT`; `thanhlinh` records use spaced commas (`Ds 6, 22-27`), omit `(Đ. ...)`, and use `Alleluia` / `thanhlinh.net` reading & psalm wording. Both resolve cleanly via `mappings/bible_books.json`.

## Repository Layout

```text
├── .github/workflows/
│   ├── ci.yml                              # PR/push CI: ruff, pytest, validate.py
│   └── update-readings.yml                 # Weekly sync: runs src/generate_${YEAR}_readings.py (+ Nov reminder issue)
├── mappings/bible_books.json               # 73-book USCCB / ktcgkpv / thanhlinh crosswalk
├── src/
│   ├── overrides.json                      # Verified upstream thanhlinh.net typo fixes (checked for staleness)
│   ├── scraper.py                          # Shared US-aligned ktcgkpv primary + thanhlinh backup scraper
│   ├── generate_2025_readings.py           # 2025 yearly script (starts at loi-chua-1)
│   ├── generate_2026_readings.py           # 2026 yearly script (starts at loi-chua-368)
│   ├── generate_2027_readings.py           # 2027 yearly script (starts at loi-chua-733)
│   ├── validate.py                         # Validates bible_books.json + all reading JSONs
│   └── tests/
│       ├── fixtures/                       # Real sanitized thanhlinh.net HTML snapshots
│       └── test_scraper.py                 # Unit & fixture tests
├── readings/                               # 2025/, 2026/, 2027/, index.json
├── static/                                 # Front (Landing) page
│   ├── front-page.html
│   ├── styles.css
│   └── app.js
└── index.html
```

## Usage

```bash
python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt

# Run yearly generators
PYTHONPATH=. .venv/bin/python src/generate_2025_readings.py
PYTHONPATH=. .venv/bin/python src/generate_2026_readings.py
PYTHONPATH=. .venv/bin/python src/generate_2027_readings.py

# Validate, format, lint, and test
PYTHONPATH=. .venv/bin/python src/validate.py
.venv/bin/ruff format --line-length=120 --no-cache --check
.venv/bin/ruff check
PYTHONPATH=. .venv/bin/pytest -v
```

## GitHub Actions & Annual Maintenance

- **CI (`.github/workflows/ci.yml`):** Runs `ruff`, `pytest`, and `src/validate.py` on every push and pull request.
- **Weekly Sync (`.github/workflows/update-readings.yml`):** Runs every Sunday at `06:00 UTC` (decoupled from lint/test so style checks never block data updates). Uses Linux `date -u +%Y` to run `src/generate_${CURRENT_YEAR}_readings.py` (and `src/generate_${NEXT_YEAR}_readings.py` if present), validates with `src/validate.py`, and opens (or updates) a pull request from `bot/sync-readings` → `main` whenever `readings/` changes.
- **Annual Reminder:** Starting in **November**, if `src/generate_${NEXT_YEAR}_readings.py` is missing, the workflow opens **one** GitHub Issue with the suggested `START_SLUG`. If `src/generate_${CURRENT_YEAR}_readings.py` is still missing on **January 1**, the workflow fails loudly as a safety net.
- **Deployment Setup:** See [GITHUB_SETUP.md](GITHUB_SETUP.md) for step-by-step instructions to enable GitHub Pages, Actions PR creation, and `main` branch protection.

## License & Liturgical Text Notice

- **Code & Tooling:** Licensed under the [MIT License](LICENSE).
- **Liturgical Texts:** Scripture citations are facts, while Vietnamese reading, responsorial psalm, acclamation, and Gospel texts are cached from [ktcgkpv.org](https://ktcgkpv.org/) (*Nhóm Phiên Dịch Các Giờ Kinh Phụng Vụ*) and [thanhlinh.net](https://thanhlinh.net/) solely for personal, educational, and parish ministry reference. Those texts are **not** covered by the MIT License and remain the property of their respective copyright holders; copyright holders may open an issue to request prompt removal.
