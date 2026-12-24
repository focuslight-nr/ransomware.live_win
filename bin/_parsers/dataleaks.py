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
    group = "data leaks"
    for file_path in sorted(tmp_dir.glob("dataleaks-*.html")):
        try:
            source_url = find_slug_by_md5(group, extract_md5_from_filename(file_path.name))
            if not source_url:
                errlog(f"{group} - no location found for {file_path.name}")
                continue
            stdlog(f"Parsing: {file_path}")
            soup = BeautifulSoup(file_path.read_text(encoding="utf-8", errors="ignore"), "html.parser")
            entries = soup.select("ul.post-list > li")
            if not entries:
                errlog(f"{group} - no victim list found in {file_path.name}")
                continue
            for entry in entries:
                link = entry.select_one("a[href^='/leak/']")
                if not link:
                    continue
                victim = link.get_text(" ", strip=True)
                if not victim:
                    continue
                summary = entry.select_one("p.summary")
                appender(
                    victim=victim,
                    group_name=group,
                    description=summary.get_text(" ", strip=True) if summary else "",
                    published="",
                    post_url=urljoin(source_url, link["href"]),
                )
        except Exception as exc:
            errlog(f"{group} - parsing failed for {file_path.name}: {exc}")


if __name__ == "__main__":
    main()
