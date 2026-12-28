import os
import re
from pathlib import Path
from urllib.parse import urljoin

from bs4 import BeautifulSoup
from dotenv import load_dotenv

from shared_utils import appender, errlog, extract_md5_from_filename, find_slug_by_md5, stdlog


root = Path(__file__).resolve().parent.parent.parent
load_dotenv(root / ".env")
tmp_dir = Path(os.getenv("RANSOMWARELIVE_HOME", str(root))) / os.getenv("TMP_DIR", "tmp").strip("/")


def main():
    group = "team13"
    for file_path in sorted(tmp_dir.glob("team13-*.html")):
        try:
            source_url = find_slug_by_md5(group, extract_md5_from_filename(file_path.name))
            if not source_url:
                errlog(f"{group} - no location found for {file_path.name}")
                continue
            stdlog(f"Parsing: {file_path}")
            soup = BeautifulSoup(file_path.read_text(encoding="utf-8", errors="ignore"), "html.parser")
            cards = soup.select("a.li-item[href^='/leak/']")
            if not cards:
                errlog(f"{group} - no leak cards found in {file_path.name}")
                continue
            for card in cards:
                title = card.select_one(".li-name")
                victim = title.get_text(" ", strip=True) if title else ""
                if not victim:
                    continue
                extra_infos = {}
                meta = card.select_one(".li-meta")
                if meta:
                    meta_text = meta.get_text(" ", strip=True)
                    revenue = re.search(r"\$[\d,.]+\s*[KMBT]?", meta_text)
                    size = re.search(r"\b[\d,.]+\s*(?:KB|MB|GB|TB)\b", meta_text, re.I)
                    if revenue:
                        extra_infos["revenue"] = revenue.group()
                    if size:
                        extra_infos["data_size"] = size.group()
                badges = [badge.get_text(" ", strip=True) for badge in card.select(".li-right .b")]
                if badges:
                    extra_infos["status"] = ", ".join(badges)
                appender(
                    victim=victim,
                    group_name=group,
                    description="",
                    published="",
                    post_url=urljoin(source_url, card["href"]),
                    extra_infos=extra_infos,
                )
        except Exception as exc:
            errlog(f"{group} - parsing failed for {file_path.name}: {exc}")


if __name__ == "__main__":
    main()
