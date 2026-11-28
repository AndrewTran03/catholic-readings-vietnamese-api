"""Yearly generator script for 2027 Vietnamese Catholic Mass readings (starts at loi-chua-733)."""

import argparse
from dataclasses import dataclass

from src.scraper import REQUEST_DELAY, scrape_year


@dataclass
class CONSTANTS:
    YEAR = 2027
    START_SLUG = 733


def main():
    parser = argparse.ArgumentParser(description=f"Generate/update {CONSTANTS.YEAR} Vietnamese Catholic readings.")
    parser.add_argument("--force", action="store_true", help="Re-scrape existing thanhlinh.net pages.")
    parser.add_argument("--delay", type=float, default=REQUEST_DELAY, help="Seconds between requests.")
    args = parser.parse_args()
    scrape_year(year=CONSTANTS.YEAR, start_slug=CONSTANTS.START_SLUG, force=args.force, delay=args.delay)


if __name__ == "__main__":
    main()
