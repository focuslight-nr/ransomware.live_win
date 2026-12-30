import os
from pathlib import Path
from urllib.parse import urljoin

from bs4 import BeautifulSoup
from dotenv import load_dotenv

from shared_utils import appender, errlog, extract_md5_from_filename, find_slug_by_md5, stdlog


root = Path(__file__).resolve().parent.parent.parent
load_dotenv(root / ".env")
tmp_dir = Path(os.getenv("RANSOMWARELIVE_HOME", str(root))) / os.getenv("TMP_DIR", "tmp").strip("/")


def main():
    group = "kodot"
    seen = set()
    for file_path in sorted(tmp_dir.glob("kodot-*.html")):
        try:
            source_url = find_slug_by_md5(group, extract_md5_from_filename(file_path.name))
            if not source_url:
                errlog(f"{group} - no location found for {file_path.name}")
                continue
            stdlog(f"Parsing: {file_path}")
            soup = BeautifulSoup(file_path.read_text(encoding="utf-8", errors="ignore"), "html.parser")
            cards = soup.select("a.book[href] .book-body")
            if not cards:
                errlog(f"{group} - no leak books found in {file_path.name}")
                continue
            for body in cards:
                title = body.select_one(".book-title")
                victim = title.get_text(" ", strip=True) if title else ""
                if not victim or victim in seen:
                    continue
                description = body.select_one(".book-desc")
                date = body.select_one("time[datetime]")
                appender(
                    victim=victim,
                    group_name=group,
                    description=description.get_text(" ", strip=True) if description else "",
                    published=date["datetime"][:10] if date else "",
                    post_url=urljoin(source_url, body.parent["href"]),
                )
                seen.add(victim)
        except Exception as exc:
            errlog(f"{group} - parsing failed for {file_path.name}: {exc}")


if __name__ == "__main__":
    main()
