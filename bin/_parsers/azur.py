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


def normalized_text(element):
    return " ".join(element.get_text(" ", strip=True).split()) if element else ""


def main():
    group = "azur"
    for file_path in sorted(tmp_dir.glob("azur-*.html")):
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
            entries = soup.select("section.col-right.acc details[data-status]")
            if not entries:
                errlog(f"{group} - no leak entries found in {file_path.name}")
                continue

            for entry in entries:
                victim = normalized_text(entry.select_one("summary .name"))
                if not victim:
                    continue

                status = entry.get("data-status", "").strip()
                deadline_element = entry.select_one(
                    "summary .timer-sum[data-end]"
                )
                deadline = (
                    deadline_element.get("data-end", "").strip()
                    if deadline_element
                    else ""
                )
                extra_infos = {
                    key: value
                    for key, value in {
                        "status": status,
                        "deadline": deadline,
                    }.items()
                    if value
                }

                website = ""
                if victim.lower().endswith(
                    (".com", ".ai", ".net", ".org", ".io", ".co", ".pro")
                ):
                    website = f"https://{victim}"

                appender(
                    victim=victim,
                    group_name=group,
                    description=normalized_text(entry.select_one("div.body"))[:4000],
                    website=website,
                    post_url=source_url,
                    extra_infos=extra_infos,
                )
        except Exception as exc:
            errlog(f"{group} - parsing failed for {file_path.name}: {exc}")


if __name__ == "__main__":
    main()
