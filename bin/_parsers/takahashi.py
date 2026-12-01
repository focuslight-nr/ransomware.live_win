import os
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


def main():
    group = "takahashi"
    for file_path in sorted(tmp_dir.glob("takahashi-*.html")):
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
            cards = soup.select("div#victimGrid.victim-grid a.victim-card[href]")
            if not cards:
                errlog(f"{group} - no victim cards found in {file_path.name}")
                continue

            for card in cards:
                victim_element = card.select_one(".victim-name")
                victim = (
                    victim_element.get_text(" ", strip=True)
                    if victim_element
                    else ""
                )
                if not victim:
                    continue

                description_element = card.select_one(".card-stats")
                description = (
                    " ".join(description_element.get_text(" ", strip=True).split())
                    if description_element
                    else ""
                )
                deadline_element = card.select_one(".countdown-sm[data-deadline]")
                deadline = (
                    deadline_element.get("data-deadline", "").strip()
                    if deadline_element
                    else ""
                )

                appender(
                    victim=victim,
                    group_name=group,
                    description=description,
                    post_url=urljoin(source_url, card["href"]),
                    extra_infos={"deadline": deadline} if deadline else {},
                )
        except Exception as exc:
            errlog(f"{group} - parsing failed for {file_path.name}: {exc}")


if __name__ == "__main__":
    main()
