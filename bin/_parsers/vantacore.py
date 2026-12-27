import os
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin

from bs4 import BeautifulSoup
from dotenv import load_dotenv

from shared_utils import (
    appender,
    errlog,
    extract_md5_from_filename,
    find_slug_by_md5,
    stdlog,
)


root = Path(__file__).resolve().parent.parent.parent
load_dotenv(root / ".env")
tmp_dir = Path(os.getenv("RANSOMWARELIVE_HOME", str(root))) / os.getenv(
    "TMP_DIR", "tmp"
).strip("/")


def text(element):
    return " ".join(element.get_text(" ", strip=True).split()) if element else ""


def main():
    group = "vantacore"
    for file_path in sorted(tmp_dir.glob("vantacore-*.html")):
        try:
            source_url = find_slug_by_md5(
                group, extract_md5_from_filename(file_path.name)
            )
            if not source_url:
                errlog(f"{group} - no location found for {file_path.name}")
                continue
            stdlog(f"Parsing: {file_path}")
            soup = BeautifulSoup(
                file_path.read_text(encoding="utf-8", errors="ignore"),
                "html.parser",
            )
            cards = soup.select(".MuiCard-root")
            if not cards:
                errlog(f"{group} - no company cards found in {file_path.name}")
                continue
            for card in cards:
                post = card.select_one('a[href^="/post/"]')
                if not post or not text(post):
                    continue
                description = text(card.select_one("p.MuiTypography-body2"))
                date_text = text(card.select_one(".MuiTypography-caption"))
                try:
                    published = datetime.strptime(date_text, "%d %b %Y").isoformat()
                except ValueError:
                    published = ""
                website = ""
                for link in card.select('a[href^="http"]'):
                    website = link.get("href", "").strip()
                    if website:
                        break
                extra_infos = {}
                amounts = card.select("div.MuiBox-root > div.MuiBox-root")
                if len(amounts) >= 2:
                    size = text(amounts[1])
                    if size:
                        extra_infos["data_size"] = size
                appender(
                    victim=text(post),
                    group_name=group,
                    description=description,
                    website=website,
                    published=published,
                    post_url=urljoin(source_url, post.get("href", "")),
                    extra_infos=extra_infos,
                )
        except Exception as exc:
            errlog(f"{group} - parsing failed for {file_path.name}: {exc}")


if __name__ == "__main__":
    main()
