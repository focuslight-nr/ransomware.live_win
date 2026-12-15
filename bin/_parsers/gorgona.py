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

META_LABELS = {
    "Revenue": "revenue",
    "Employees": "employees",
    "Data exfiltrated": "data_exfiltrated",
    "Sample size": "sample_size",
}
HOSTNAME_CHARACTERS = set(
    "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-"
)


def normalized_text(element):
    return " ".join(element.get_text(" ", strip=True).split()) if element else ""


def website_for(victim):
    if "*" in victim or "." not in victim:
        return ""
    if any(character not in HOSTNAME_CHARACTERS for character in victim):
        return ""
    return f"https://{victim}"


def main():
    group = "gorgona"
    for file_path in sorted(tmp_dir.glob("gorgona-*.html")):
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
            entries = soup.select("#victims-grid article.victim-card")
            if not entries:
                errlog(f"{group} - no victim cards found in {file_path.name}")
                continue

            for entry in entries:
                victim = normalized_text(entry.find("h3", recursive=False))
                if not victim:
                    continue

                extra_infos = {}
                for row in entry.select(".meta-row"):
                    key = META_LABELS.get(
                        normalized_text(row.select_one(".meta-label"))
                    )
                    value = normalized_text(row.select_one(".meta-value"))
                    if key and value:
                        extra_infos[key] = value

                sample_link = entry.select_one(
                    ".meta-value a.sample-link[href]"
                )
                post_url = (
                    urljoin(source_url, sample_link["href"])
                    if sample_link
                    else source_url
                )
                appender(
                    victim=victim,
                    group_name=group,
                    website=website_for(victim),
                    post_url=post_url,
                    extra_infos=extra_infos,
                )
        except Exception as exc:
            errlog(f"{group} - parsing failed for {file_path.name}: {exc}")


if __name__ == "__main__":
    main()
