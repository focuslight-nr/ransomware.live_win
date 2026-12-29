import os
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
    group = "wasp"
    for file_path in sorted(tmp_dir.glob("wasp-*.html")):
        try:
            source_url = find_slug_by_md5(group, extract_md5_from_filename(file_path.name))
            if not source_url:
                errlog(f"{group} - no location found for {file_path.name}")
                continue
            stdlog(f"Parsing: {file_path}")
            soup = BeautifulSoup(file_path.read_text(encoding="utf-8", errors="ignore"), "html.parser")
            cards = soup.select("article.entry-card")
            if not cards:
                errlog(f"{group} - no company cards found in {file_path.name}")
                continue
            for card in cards:
                title = card.select_one("a.entry-title[href]")
                if not title:
                    continue
                victim = title.get_text(" ", strip=True)
                if not victim:
                    continue
                fields = {}
                for stat in card.select(".entry-stat"):
                    label = stat.select_one("dt")
                    value = stat.select_one("dd")
                    if label and value:
                        fields[label.get_text(" ", strip=True).lower()] = value
                website_link = fields.get("company")
                website = website_link.select_one("a[href]") if website_link else None
                posted = fields.get("posted")
                try:
                    published = datetime.strptime(posted.get_text(" ", strip=True), "%b %d, %Y").isoformat() if posted else ""
                except ValueError:
                    published = ""
                extra_infos = {}
                deadline = fields.get("time till publication")
                timer = deadline.select_one("[title]") if deadline else None
                if timer:
                    extra_infos["publication_deadline"] = timer["title"].removeprefix("Publication deadline ")
                photos = fields.get("photos")
                if photos:
                    extra_infos["photos"] = photos.get_text(" ", strip=True)
                appender(
                    victim=victim,
                    group_name=group,
                    website=website["href"] if website else "",
                    published=published,
                    post_url=urljoin(source_url, title["href"]),
                    extra_infos=extra_infos,
                )
        except Exception as exc:
            errlog(f"{group} - parsing failed for {file_path.name}: {exc}")


if __name__ == "__main__":
    main()
