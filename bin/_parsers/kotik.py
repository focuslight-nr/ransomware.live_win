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
    group = "kotik"
    for file_path in sorted(tmp_dir.glob("kotik-*.html")):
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
            rows = soup.select("div.toc div.toc-row")
            if not rows:
                errlog(f"{group} - no victim rows found in {file_path.name}")
                continue

            status_element = soup.select_one("div.toc-pending")
            status = (
                status_element.get_text(" ", strip=True) if status_element else ""
            )
            for row in rows:
                link = row.select_one("a.toc-title[href]")
                victim = link.get_text(" ", strip=True) if link else ""
                if not victim:
                    continue

                deadline_element = row.select_one(".toc-label")
                deadline = (
                    deadline_element.get_text(" ", strip=True)
                    if deadline_element
                    else ""
                )
                appender(
                    victim=victim,
                    group_name=group,
                    description=status,
                    website=victim,
                    post_url=urljoin(source_url, link["href"]),
                    extra_infos={"deadline": deadline} if deadline else {},
                )
        except Exception as exc:
            errlog(f"{group} - parsing failed for {file_path.name}: {exc}")


if __name__ == "__main__":
    main()
