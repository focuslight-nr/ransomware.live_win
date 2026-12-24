import os
from pathlib import Path

from bs4 import BeautifulSoup
from dotenv import load_dotenv

from shared_utils import appender, errlog, extract_md5_from_filename, find_slug_by_md5, stdlog


root = Path(__file__).resolve().parent.parent.parent
load_dotenv(root / ".env")
tmp_dir = Path(os.getenv("RANSOMWARELIVE_HOME", str(root))) / os.getenv("TMP_DIR", "tmp").strip("/")


def main():
    group = "ivy glimmer"
    for file_path in sorted(tmp_dir.glob("ivyglimmer-*.html")):
        try:
            source_url = find_slug_by_md5(group, extract_md5_from_filename(file_path.name))
            if not source_url:
                errlog(f"{group} - no location found for {file_path.name}")
                continue
            stdlog(f"Parsing: {file_path}")
            soup = BeautifulSoup(file_path.read_text(encoding="utf-8", errors="ignore"), "html.parser")
            target = soup.select_one(".hero h1")
            if not target:
                errlog(f"{group} - no target found in {file_path.name}")
                continue
            victim = target.get_text(" ", strip=True)
            if not victim:
                continue
            summary = soup.select_one(".hero .lede")
            details = {}
            for field in soup.select(".card .kv"):
                parts = field.find_all("span", recursive=False)
                if len(parts) == 2:
                    details[parts[0].get_text(" ", strip=True).lower()] = parts[1].get_text(" ", strip=True)
            appender(
                victim=victim,
                group_name=group,
                description=summary.get_text(" ", strip=True) if summary else "",
                published="",
                post_url=source_url,
                extra_infos=details,
            )
        except Exception as exc:
            errlog(f"{group} - parsing failed for {file_path.name}: {exc}")


if __name__ == "__main__":
    main()
