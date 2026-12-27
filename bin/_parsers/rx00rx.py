import os
from pathlib import Path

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


def main():
    group = "rx00rx"
    for file_path in sorted(tmp_dir.glob("rx00rx-*.html")):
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
            notice = soup.select_one("main #btnCase")
            if not notice:
                errlog(f"{group} - no victim notice found in {file_path.name}")
                continue
            victim = notice.get_text(" ", strip=True).strip(" >")
            victim = victim.removesuffix("— NOTICE").strip()
            if not victim:
                continue
            release = soup.select_one("main a.dl[href]")
            description = release.get_text(" ", strip=True) if release else ""
            extra_infos = {}
            if release:
                extra_infos["download_url"] = release.get("href", "")
            appender(
                victim=victim,
                group_name=group,
                description=description,
                post_url=source_url,
                extra_infos=extra_infos,
            )
        except Exception as exc:
            errlog(f"{group} - parsing failed for {file_path.name}: {exc}")


if __name__ == "__main__":
    main()
