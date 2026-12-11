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
    group = "onslaught"
    for file_path in sorted(tmp_dir.glob("onslaught-*.html")):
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
            entries = soup.select("section.archive #item-grid a.card[href]")
            if not entries:
                errlog(f"{group} - no release cards found in {file_path.name}")
                continue

            for entry in entries:
                victim = entry.get("aria-label", "").strip()
                if victim.startswith("View "):
                    victim = victim[len("View ") :]
                if victim.endswith(" release"):
                    victim = victim[: -len(" release")]
                if not victim:
                    continue

                status = normalized_text(entry.select_one(".card-category"))
                appender(
                    victim=victim,
                    group_name=group,
                    description=status,
                    post_url=urljoin(source_url, entry.get("href", "")),
                    extra_infos={"status": status} if status else {},
                )
        except Exception as exc:
            errlog(f"{group} - parsing failed for {file_path.name}: {exc}")


if __name__ == "__main__":
    main()
