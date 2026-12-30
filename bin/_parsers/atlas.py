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
    return element.get_text(" ", strip=True) if element else ""


def main():
    group = "atlas"
    for file_path in sorted(tmp_dir.glob("atlas-*.html")):
        try:
            source_url = find_slug_by_md5(group, extract_md5_from_filename(file_path.name))
            if not source_url:
                errlog(f"{group} - no location found for {file_path.name}")
                continue
            stdlog(f"Parsing: {file_path}")
            soup = BeautifulSoup(file_path.read_text(encoding="utf-8", errors="ignore"), "html.parser")
            rows = soup.select("tr.company-row")
            if not rows:
                errlog(f"{group} - no company rows found in {file_path.name}")
                continue
            for row in rows:
                link = row.select_one("a.company-name[href]")
                if not link:
                    continue
                victim = text(link).removesuffix("↗").strip()
                if not victim:
                    continue
                disclosure_row = row.find_next_sibling("tr", class_="company-disclosure-row")
                disclosure = disclosure_row.select_one(".disclosure-content") if disclosure_row else None
                date = disclosure.select_one("time[datetime]") if disclosure else None
                details_id = disclosure.get("id", "") if disclosure else ""
                extra_infos = {}
                for label, selector in (
                    ("industry", ".industry-cell"),
                    ("revenue", ".revenue-cell"),
                    ("data_size", '[data-label="Data size"]'),
                ):
                    value = text(row.select_one(selector))
                    if value:
                        extra_infos[label] = value
                if disclosure:
                    count = text(disclosure.select_one(".data-volume"))
                    if count:
                        extra_infos["files"] = count.lstrip("↳ ")
                appender(
                    victim=victim,
                    group_name=group,
                    description=text(disclosure.select_one(".extraction-description")) if disclosure else "",
                    website=link["href"],
                    published=date["datetime"][:10] if date else "",
                    post_url=urljoin(source_url, "#" + details_id) if details_id else source_url,
                    extra_infos=extra_infos,
                )
        except Exception as exc:
            errlog(f"{group} - parsing failed for {file_path.name}: {exc}")


if __name__ == "__main__":
    main()
