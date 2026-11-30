import os
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin

from bs4 import BeautifulSoup
from dotenv import load_dotenv

from shared_utils import (
    appender,
    errlog,
    extract_md5_from_filename,
    find_slug_by_md5,
    stdlog,
)


root = Path(__file__).resolve().parent.parent.parent
load_dotenv(root / ".env")
tmp_dir = Path(os.getenv("RANSOMWARELIVE_HOME", str(root))) / os.getenv(
    "TMP_DIR", "tmp"
).strip("/")


def normalized_text(element):
    return " ".join(element.get_text(" ", strip=True).split()) if element else ""


def parse_date(value):
    for date_format in ("%d %b %Y", "%d %b, %Y"):
        try:
            return datetime.strptime(value, date_format).strftime(
                "%Y-%m-%d %H:%M:%S.%f"
            )
        except ValueError:
            pass
    return ""


def main():
    group = "black-eris"
    for file_path in sorted(tmp_dir.glob("black-eris-*.html")):
        try:
            stdlog(f"Parsing: {file_path}")
            source_url = find_slug_by_md5(
                group, extract_md5_from_filename(file_path.name)
            )
            if not source_url:
                errlog(f"{group} - no location found for {file_path.name}")
                continue

            soup = BeautifulSoup(
                file_path.read_text(encoding="utf-8", errors="ignore"),
                "html.parser",
            )
            for card in soup.select("a.lb-card[href]"):
                company = normalized_text(card.select_one(".lb-company-name"))
                victim = company.split(" / sample:", 1)[0].strip()
                industry = normalized_text(card.select_one(".industry"))
                if (
                    not victim
                    or victim.casefold().startswith("coming soon")
                    or "test.org" in industry.casefold()
                ):
                    continue

                website = ""
                if re.fullmatch(r"[A-Za-z0-9.-]+", victim) and "." in victim:
                    website = f"https://{victim}"

                description = normalized_text(card.select_one(".lb-types"))
                if not description:
                    description = normalized_text(card.select_one(".lb-desc"))

                published = ""
                for span in card.select(".lb-card-foot span"):
                    if span.select_one("i.bi-clock"):
                        published = parse_date(normalized_text(span))
                        break

                appender(
                    victim=victim,
                    group_name=group,
                    description=description,
                    website=website,
                    published=published,
                    post_url=urljoin(source_url, card["href"]),
                    country="SA" if "saudi arabia" in industry.casefold() else "",
                )
        except Exception as exc:
            errlog(f"{group} - parsing failed for {file_path.name}: {exc}")


if __name__ == "__main__":
    main()
