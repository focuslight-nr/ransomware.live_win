import os
import re
from pathlib import Path

from bs4 import BeautifulSoup
from dotenv import load_dotenv

from shared_utils import appender, errlog, extract_md5_from_filename, find_slug_by_md5, stdlog


root = Path(__file__).resolve().parent.parent.parent
load_dotenv(root / ".env")
tmp_dir = Path(os.getenv("RANSOMWARELIVE_HOME", str(root))) / os.getenv("TMP_DIR", "tmp").strip("/")


def main():
    group = "nullset"
    for file_path in sorted(tmp_dir.glob("nullset-*.html")):
        try:
            source_url = find_slug_by_md5(group, extract_md5_from_filename(file_path.name))
            if not source_url:
                errlog(f"{group} - no location found for {file_path.name}")
                continue
            stdlog(f"Parsing: {file_path}")
            soup = BeautifulSoup(file_path.read_text(encoding="utf-8", errors="ignore"), "html.parser")
            cards = soup.select("#list > .v")
            if not cards:
                errlog(f"{group} - no victim cards found in {file_path.name}")
                continue
            for card in cards:
                name = card.select_one(".vname")
                victim = name.get_text(" ", strip=True) if name else ""
                if not victim:
                    continue
                meta = card.select_one(".vmeta")
                meta_text = meta.get_text(" ", strip=True) if meta else ""
                date = re.search(r"\b\d{4}-\d{2}-\d{2}\b", meta_text)
                blurb = card.select_one(".blurb")
                status = card.select_one(".badge")
                size = card.select_one(".size b")
                extra_infos = {}
                if status:
                    extra_infos["status"] = status.get_text(" ", strip=True)
                if size:
                    extra_infos["data_size"] = size.get_text(" ", strip=True)
                appender(
                    victim=victim,
                    group_name=group,
                    description=blurb.get_text(" ", strip=True) if blurb else "",
                    published=date.group() if date else "",
                    post_url=source_url + "#list",
                    extra_infos=extra_infos,
                )
        except Exception as exc:
            errlog(f"{group} - parsing failed for {file_path.name}: {exc}")


if __name__ == "__main__":
    main()
