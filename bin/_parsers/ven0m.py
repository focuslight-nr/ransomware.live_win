import os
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


def normalized_text(element):
    return " ".join(element.get_text(" ", strip=True).split()) if element else ""


def main():
    group = "ven0m"
    for file_path in sorted(tmp_dir.glob("ven0m-*.html")):
        try:
            stdlog(f"Parsing: {file_path}")
            source_url = find_slug_by_md5(
                group, extract_md5_from_filename(file_path.name)
            )
            if not source_url:
                errlog(f"{group} - no location found for {file_path.name}")
                continue

            soup = BeautifulSoup(
                file_path.read_text(encoding="utf-8", errors="ignore"),
                "html.parser",
            )
            entries = [
                entry
                for entry in soup.select("section#leaks article")
                if normalized_text(
                    entry.select_one(".eJoRupS h2, .TymKxXA h2, h2")
                )
            ]
            if not entries:
                errlog(f"{group} - no named leak cards found in {file_path.name}")
                continue

            for entry in entries:
                victim = normalized_text(
                    entry.select_one(".eJoRupS h2, .TymKxXA h2, h2")
                )
                website = ""
                size = ""
                for row in entry.select("dl > div"):
                    label = normalized_text(row.select_one("dt"))
                    if label == "Size:":
                        size = normalized_text(row.select_one("dd"))
                    elif label == "Website:":
                        link = row.select_one("dd a[href]")
                        website = link.get("href", "").strip() if link else ""

                metadata = entry.select(".Zm0jFdG span, .pZNCOju > span")
                if not metadata:
                    metadata = entry.select("p.o3P1hBe > span")
                country_label = ""
                category = ""
                status = ""
                if metadata:
                    country_and_category = normalized_text(metadata[0])
                    if "/" in country_and_category:
                        country_label, category = (
                            part.strip()
                            for part in country_and_category.split("/", 1)
                        )
                if len(metadata) > 1:
                    status = normalized_text(metadata[1]).strip("[] ")

                description = ""
                details_label = entry.select_one(
                    "label.IyOaLWY[for], label.NUCi8UR[for], label.oxSGfWF[for]"
                )
                if details_label:
                    details_input = soup.find(
                        "input", id=details_label.get("for", "")
                    )
                    dialog = (
                        details_input.find_parent("div", role="dialog")
                        or details_input.find_parent(
                            "div", class_=("rOCPMxy", "OfBiLlP")
                        )
                        if details_input
                        else None
                    )
                    description = normalized_text(
                        dialog.select_one(".cxruxlD, .WK706eN, .q04OKp9")
                        if dialog
                        else None
                    )[:4000]

                download = entry.select_one(
                    "a.mC7mUXz[href], a.qPt3tVv[href], a.cQMLmq3[href]"
                )
                href = download.get("href", "").strip() if download else ""
                post_url = (
                    urljoin(source_url, href)
                    if href and href != "#"
                    else source_url
                )
                extra_infos = {
                    key: value
                    for key, value in {
                        "size": size,
                        "category": category,
                        "status": status,
                        "country_label": country_label,
                    }.items()
                    if value
                }
                appender(
                    victim=victim,
                    group_name=group,
                    description=description,
                    website=website,
                    post_url=post_url,
                    extra_infos=extra_infos,
                )
        except Exception as exc:
            errlog(f"{group} - parsing failed for {file_path.name}: {exc}")


if __name__ == "__main__":
    main()
