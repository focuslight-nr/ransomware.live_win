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
    group = "blackledger"
    for file_path in sorted(tmp_dir.glob("blackledger-*.html")):
        try:
            source_url = find_slug_by_md5(group, extract_md5_from_filename(file_path.name))
            if not source_url:
                errlog(f"{group} - no location found for {file_path.name}")
                continue
            stdlog(f"Parsing: {file_path}")
            soup = BeautifulSoup(file_path.read_text(encoding="utf-8", errors="ignore"), "html.parser")
            rows = soup.select("tr.victim[data-target]")
            if not rows:
                errlog(f"{group} - no victim rows found in {file_path.name}")
                continue
            for row in rows:
                victim = text(row.select_one(".name"))
                if not victim:
                    continue
                detail = soup.find("tr", class_="detail", id=row["data-target"])
                fields = {}
                if detail:
                    for paragraph in detail.select("p"):
                        label = text(paragraph.select_one(".k")).rstrip(":").lower()
                        if label:
                            fields[label] = paragraph
                website_link = fields.get("site url")
                website_link = website_link.select_one("a[href]") if website_link else None
                download = detail.select_one(".usage a[href]") if detail else None
                dates = [text(cell) for cell in row.select("td.date")]
                leaked = row["data-target"].startswith("leaked-")
                extra_infos = {"status": "leaked" if leaked else "waitlist"}
                if dates:
                    extra_infos["breach_date"] = dates[0]
                for label, key in (("total size", "data_size"), ("total files", "files")):
                    value = fields.get(label)
                    if value:
                        extra_infos[key] = text(value).split(":", 1)[-1].strip()
                if download:
                    extra_infos["download"] = urljoin(source_url, download["href"])
                description = fields.get("data obtained")
                appender(
                    victim=victim,
                    group_name=group,
                    description=text(description).split(":", 1)[-1].strip() if description else "",
                    website=website_link["href"] if website_link else "",
                    published=dates[1] if leaked and len(dates) > 1 else dates[0] if dates else "",
                    post_url=urljoin(source_url, "#" + row["data-target"]),
                    extra_infos=extra_infos,
                )
        except Exception as exc:
            errlog(f"{group} - parsing failed for {file_path.name}: {exc}")


if __name__ == "__main__":
    main()
