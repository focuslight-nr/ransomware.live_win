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


def main():
    group = "puppeteer"
    for file_path in sorted(tmp_dir.glob("puppeteer-*.html")):
        try:
            stdlog(f"Parsing: {file_path}")
            source_url = find_slug_by_md5(
                group, extract_md5_from_filename(file_path.name)
            )
            if not source_url:
                errlog(f"{group} - no location found for {file_path.name}")
                continue

            soup = BeautifulSoup(
                file_path.read_text(encoding="utf-8", errors="ignore"), "html.parser"
            )
            section = soup.select_one('section.cards[aria-label="Posts"]')
            if section is None:
                continue

            for card in section.select("button.card"):
                victim_element = card.select_one(".card-id .domain")
                victim = (
                    victim_element.get_text(" ", strip=True) if victim_element else ""
                )
                if not victim:
                    continue

                description_element = card.select_one("p.description")
                description = (
                    description_element.get_text(" ", strip=True)
                    if description_element
                    else ""
                )
                published = ""
                updated = card.select_one("time.updated[datetime]")
                if updated:
                    try:
                        published = datetime.fromisoformat(
                            updated["datetime"].replace("Z", "+00:00")
                        ).strftime("%Y-%m-%d %H:%M:%S.%f")
                    except (TypeError, ValueError):
                        pass

                appender(
                    victim=victim,
                    group_name=group,
                    description=description,
                    published=published,
                    post_url=source_url,
                )
        except Exception as exc:
            errlog(f"{group} - parsing failed for {file_path.name}: {exc}")


if __name__ == "__main__":
    main()
