import os
from pathlib import Path
from urllib.parse import urljoin

from bs4 import BeautifulSoup
from dotenv import load_dotenv

from shared_utils import appender, errlog, extract_md5_from_filename, find_slug_by_md5, stdlog

root = Path(__file__).resolve().parent.parent.parent
load_dotenv(root / ".env")
tmp_dir = Path(os.getenv("RANSOMWARELIVE_HOME", str(root))) / os.getenv("TMP_DIR", "tmp").strip("/")


def text(element):
    return " ".join(element.get_text(" ", strip=True).split()) if element else ""


def main():
    group = "sanguis"
    for path in sorted(tmp_dir.glob("sanguis-*.html")):
        try:
            stdlog(f"Parsing: {path}")
            source = find_slug_by_md5(group, extract_md5_from_filename(path.name))
            if not source:
                errlog(f"{group} - no location found for {path.name}")
                continue
            soup = BeautifulSoup(path.read_text(encoding="utf-8", errors="ignore"), "html.parser")
            cards = soup.select(".grid a.card[href]")
            if not cards:
                errlog(f"{group} - no case cards found in {path.name}")
            for card in cards:
                victim = text(card.select_one(".nm"))
                if not victim:
                    continue
                meta = text(card.select_one(".meta"))
                extras = {"status": text(card.select_one(".pill")), "case": text(card.select_one(".cc")), "details": meta, "ask": text(card.select_one(".pr b"))}
                appender(victim=victim, group_name=group, post_url=urljoin(source.rstrip("/") + "/", card["href"]), extra_infos={k: v for k, v in extras.items() if v})
        except Exception as exc:
            errlog(f"{group} - parsing failed for {path.name}: {exc}")


if __name__ == "__main__":
    main()
