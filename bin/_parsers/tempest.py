import os
from pathlib import Path

from bs4 import BeautifulSoup
from dotenv import load_dotenv

from shared_utils import appender, errlog, extract_md5_from_filename, find_slug_by_md5, stdlog

root = Path(__file__).resolve().parent.parent.parent
load_dotenv(root / ".env")
tmp_dir = Path(os.getenv("RANSOMWARELIVE_HOME", str(root))) / os.getenv("TMP_DIR", "tmp").strip("/")


def text(element):
    return " ".join(element.get_text(" ", strip=True).split()) if element else ""


def main():
    group = "tempest"
    seen = set()
    for path in sorted(tmp_dir.glob("tempest-*.html")):
        try:
            stdlog(f"Parsing: {path}")
            source = find_slug_by_md5(group, extract_md5_from_filename(path.name))
            if not source:
                errlog(f"{group} - no location found for {path.name}")
                continue
            soup = BeautifulSoup(path.read_text(encoding="utf-8", errors="ignore"), "html.parser")
            cards = soup.select("#cards article.card[data-id]")
            if not cards:
                errlog(f"{group} - no breach cards found in {path.name}")
            for card in cards:
                victim = text(card.select_one("h3"))
                case_id = card.get("data-id", "")
                if not victim or case_id in seen:
                    continue
                seen.add(case_id)
                meta = {}
                for row in card.select("dl.card-meta > div"):
                    key = text(row.select_one("dt")).lower()
                    value = text(row.select_one("dd"))
                    if key and value and value != "—":
                        meta[key] = value
                date = meta.pop("date", "")
                published = f"{date} 00:00:00.000000" if len(date) == 10 and date[4] == "-" else ""
                extras = {"case_id": case_id, "status": text(card.select_one(".badge")), **meta}
                appender(victim=victim, group_name=group, description=text(card.select_one(".card-headline")), published=published, post_url=source, extra_infos={k: v for k, v in extras.items() if v})
        except Exception as exc:
            errlog(f"{group} - parsing failed for {path.name}: {exc}")


if __name__ == "__main__":
    main()
