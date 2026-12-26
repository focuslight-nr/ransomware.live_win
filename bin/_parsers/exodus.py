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
    group = "exodus"
    for file_path in sorted(tmp_dir.glob(f"{group}-*.html")):
        try:
            source_url = find_slug_by_md5(group, extract_md5_from_filename(file_path.name))
            if not source_url:
                errlog(f"{group} - no location found for {file_path.name}")
                continue
            stdlog(f"Parsing: {file_path}")
            soup = BeautifulSoup(
                file_path.read_text(encoding="utf-8", errors="ignore"), "html.parser"
            )
            cards = soup.select("#leaks-grid article.leak-card")
            if not cards:
                errlog(f"{group} - no leak cards found in {file_path.name}")
                continue
            for card in cards:
                title_el = card.select_one(".card-title")
                if not title_el:
                    continue
                victim = title_el.get_text(" ", strip=True)
                if not victim:
                    continue

                description = ""
                meta_el = card.select_one(".card-meta-line")
                if meta_el:
                    description = meta_el.get_text(" ", strip=True)

                published = ""
                if description:
                    for part in description.split("·"):
                        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", part.strip()):
                            published = part.strip()
                            break

                post_url = source_url

                extra_infos = {}
                leak_id = (card.get("data-leak") or "").strip()
                if leak_id:
                    extra_infos["leak_id"] = leak_id

                badge_el = card.select_one(".badge")
                if badge_el:
                    badge = badge_el.get_text(" ", strip=True)
                    if badge:
                        extra_infos["type"] = badge

                card_group_el = card.select_one(".card-group")
                if card_group_el:
                    source_group = card_group_el.get_text(" ", strip=True)
                    if source_group:
                        extra_infos["source_group"] = source_group

                tg_el = card.select_one("a.card-tg[href]")
                if tg_el:
                    contact_url = (tg_el.get("href") or "").strip()
                    if contact_url:
                        extra_infos["contact_url"] = contact_url

                img_el = card.select_one("img.card-photo[src]")
                if img_el:
                    img_src = (img_el.get("src") or "").strip()
                    if img_src:
                        image_url = urljoin(source_url, img_src)
                        if image_url:
                            extra_infos["image_url"] = image_url

                appender(
                    victim=victim,
                    group_name=group,
                    description=description,
                    published=published,
                    post_url=post_url,
                    extra_infos=extra_infos,
                )
        except Exception as exc:
            errlog(f"{group} - parsing failed for {file_path.name}: {exc}")


if __name__ == "__main__":
    main()
