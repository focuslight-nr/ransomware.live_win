import os
import re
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


def text(element):
    return " ".join(element.get_text(" ", strip=True).split()) if element else ""


def main():
    group = "kn0tt"
    for file_path in sorted(tmp_dir.glob("kn0tt-*.html")):
        try:
            source_url = find_slug_by_md5(
                group, extract_md5_from_filename(file_path.name)
            )
            if not source_url:
                errlog(f"{group} - no location found for {file_path.name}")
                continue

            stdlog(f"Parsing: {file_path}")
            soup = BeautifulSoup(
                file_path.read_text(encoding="utf-8", errors="ignore"),
                "html.parser",
            )
            rows = [
                row for row in soup.select("a.row[href]") if row.select_one(".row-name")
            ]
            if not rows:
                errlog(f"{group} - no entity rows found in {file_path.name}")
                continue

            for row in rows:
                victim = text(row.select_one(".row-name"))
                if not victim or re.fullmatch(r"Company\s+\d+", victim, re.I):
                    continue

                extra_infos = {
                    key: value
                    for key, value in {
                        "sector": text(row.select_one(".row-sector")),
                        "volume": text(row.select_one(".row-vol")),
                        "status": text(row.select_one(".row-status")),
                        "closes": text(row.select_one(".row-time")),
                    }.items()
                    if value
                }
                appender(
                    victim=victim,
                    group_name=group,
                    description="",
                    published="",
                    post_url=urljoin(source_url, row["href"]),
                    extra_infos=extra_infos,
                )
        except Exception as exc:
            errlog(f"{group} - parsing failed for {file_path.name}: {exc}")


if __name__ == "__main__":
    main()
