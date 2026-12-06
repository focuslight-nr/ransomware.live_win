import os
from datetime import datetime
from pathlib import Path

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
    try:
        return datetime.strptime(value, "%d %B %Y").strftime(
            "%Y-%m-%d %H:%M:%S.%f"
        )
    except ValueError:
        return ""


def main():
    group = "alduin"
    for file_path in sorted(tmp_dir.glob("alduin-*.html")):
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
            cards = soup.select("#list .grid article.card")
            if not cards:
                errlog(f"{group} - no publication cards found in {file_path.name}")
                continue

            for card in cards:
                victim = normalized_text(card.select_one(".card-header h3"))
                if not victim:
                    continue
                appender(
                    victim=victim,
                    group_name=group,
                    description=normalized_text(card.select_one(".card-body p")),
                    published=parse_date(
                        normalized_text(card.select_one(".card-header .date"))
                    ),
                    post_url=source_url,
                )
        except Exception as exc:
            errlog(f"{group} - parsing failed for {file_path.name}: {exc}")


if __name__ == "__main__":
    main()
