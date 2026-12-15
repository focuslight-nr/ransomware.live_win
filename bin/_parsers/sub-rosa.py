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
        return datetime.strptime(value, "%Y-%m-%d").strftime(
            "%Y-%m-%d %H:%M:%S.%f"
        )
    except ValueError:
        return ""


def main():
    group = "sub-rosa"
    for file_path in sorted(tmp_dir.glob("sub-rosa-*.html")):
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
            entries = soup.select("details.card.leak-card")
            if not entries:
                errlog(
                    f"{group} - no published leak cards found in {file_path.name}"
                )
                continue

            for entry in entries:
                victim = normalized_text(
                    entry.select_one("summary .sum-main h3")
                )
                if not victim:
                    continue

                published = ""
                for span in entry.select("summary .sum-main p.meta span"):
                    text = normalized_text(span)
                    if text.startswith("published "):
                        published = parse_date(text.removeprefix("published "))
                        break

                status = normalized_text(
                    entry.select_one("summary .no-contact")
                )
                summary = normalized_text(
                    entry.select_one("summary .sum-teaser")
                )
                extra_infos = {
                    key: value
                    for key, value in {
                        "status": status,
                        "summary": summary,
                    }.items()
                    if value
                }
                appender(
                    victim=victim,
                    group_name=group,
                    description=normalized_text(
                        entry.select_one(".card-body")
                    )[:4000],
                    published=published,
                    post_url=source_url,
                    extra_infos=extra_infos,
                )
        except Exception as exc:
            errlog(f"{group} - parsing failed for {file_path.name}: {exc}")


if __name__ == "__main__":
    main()
