import os
from pathlib import Path

from bs4 import BeautifulSoup
from dotenv import load_dotenv

from shared_utils import appender, errlog, extract_md5_from_filename, find_slug_by_md5, stdlog


root = Path(__file__).resolve().parent.parent.parent
load_dotenv(root / ".env")
tmp_dir = Path(os.getenv("RANSOMWARELIVE_HOME", str(root))) / os.getenv("TMP_DIR", "tmp").strip("/")


def main():
    group = "rooklocker"
    for file_path in sorted(tmp_dir.glob("rooklocker-*.html")):
        try:
            source_url = find_slug_by_md5(group, extract_md5_from_filename(file_path.name))
            if not source_url:
                errlog(f"{group} - no location found for {file_path.name}")
                continue
            stdlog(f"Parsing: {file_path}")
            soup = BeautifulSoup(file_path.read_text(encoding="utf-8", errors="ignore"), "html.parser")
            cards = soup.select("article.card .vname")
            if not cards:
                errlog(f"{group} - no victim cards found in {file_path.name}")
                continue
            for name in cards:
                card = name.find_parent("article")
                victim = name.get_text(" ", strip=True)
                if not victim or not card:
                    continue
                description = card.select_one(".card-desc")
                released = card.select_one(".meta-row .v")
                leak = card.select_one("a.leak-link[href]")
                appender(
                    victim=victim,
                    group_name=group,
                    description=description.get_text(" ", strip=True) if description else "",
                    published=released.get_text(" ", strip=True) if released else "",
                    post_url=leak["href"] if leak else source_url,
                    extra_infos={"source_url": source_url, "status": card.get("data-status", "")},
                )
        except Exception as exc:
            errlog(f"{group} - parsing failed for {file_path.name}: {exc}")


if __name__ == "__main__":
    main()
