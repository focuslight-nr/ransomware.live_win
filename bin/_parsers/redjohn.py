import os
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin

from bs4 import BeautifulSoup
from dotenv import load_dotenv

from shared_utils import appender, errlog, extract_md5_from_filename, find_slug_by_md5, stdlog


root = Path(__file__).resolve().parent.parent.parent
load_dotenv(root / ".env")
tmp_dir = Path(os.getenv("RANSOMWARELIVE_HOME", str(root))) / os.getenv("TMP_DIR", "tmp").strip("/")


def main():
    group = "red john"
    for file_path in sorted(tmp_dir.glob("redjohn-*.html")):
        try:
            source_url = find_slug_by_md5(group, extract_md5_from_filename(file_path.name))
            if not source_url:
                errlog(f"{group} - no location found for {file_path.name}")
                continue
            stdlog(f"Parsing: {file_path}")
            soup = BeautifulSoup(file_path.read_text(encoding="utf-8", errors="ignore"), "html.parser")
            cards = soup.select("article.feature-card")
            if not cards:
                errlog(f"{group} - no claim cards found in {file_path.name}")
                continue
            for card in cards:
                link = card.select_one(".fc-client a[href]")
                victim = link.get_text(" ", strip=True) if link else ""
                if not victim:
                    continue
                meta = card.select_one(".fc-meta")
                meta_text = meta.get_text(" ", strip=True) if meta else ""
                date = re.search(r"\b\d{2}\.\d{2}\.\d{4}\b", meta_text)
                published = datetime.strptime(date.group(), "%d.%m.%Y").date().isoformat() if date else ""
                status = card.select_one(".fc-label")
                extra_infos = {}
                if status:
                    extra_infos["status"] = status.get_text(" ", strip=True)
                appender(
                    victim=victim,
                    group_name=group,
                    description=meta_text,
                    published=published,
                    post_url=urljoin(source_url, link["href"]),
                    extra_infos=extra_infos,
                )
        except Exception as exc:
            errlog(f"{group} - parsing failed for {file_path.name}: {exc}")


if __name__ == "__main__":
    main()
