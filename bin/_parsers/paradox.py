import os
from pathlib import Path
from urllib.parse import urljoin
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from shared_utils import appender, errlog, extract_md5_from_filename, find_slug_by_md5, stdlog

root = Path(__file__).resolve().parent.parent.parent
load_dotenv(root / ".env")
tmp_dir = Path(os.getenv("RANSOMWARELIVE_HOME", str(root))) / os.getenv("TMP_DIR", "tmp").strip("/")


def main():
    group = "paradox"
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
            cards = soup.select("main.grid .card")
            if not cards:
                errlog(f"{group} - no cards found in {file_path.name}")
                continue
            for card in cards:
                open_el = card.select_one("a.open[href]")
                if not open_el:
                    continue
                victim = open_el.get_text(" ", strip=True)
                if not victim:
                    continue

                description = ""
                blurb_el = card.select_one(".blurb")
                if blurb_el:
                    description = blurb_el.get_text(" ", strip=True)

                published = ""
                post_url = urljoin(source_url, (open_el.get("href") or "").strip())

                extra_infos = {}
                meta_spans = card.select(".meta span")
                if len(meta_spans) > 1:
                    data_size = meta_spans[1].get_text(" ", strip=True)
                    if data_size:
                        extra_infos["data_size"] = data_size

                dl_el = card.select_one("a.dl[href]")
                if dl_el:
                    dl_href = (dl_el.get("href") or "").strip()
                    if dl_href:
                        download_url = urljoin(source_url, dl_href)
                        if download_url:
                            extra_infos["download_url"] = download_url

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
