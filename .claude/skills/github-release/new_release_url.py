"""Print the GitHub "new release" URL with the tag, title and notes of 1 version filled in."""

import sys
from pathlib import Path
from urllib.parse import urlencode

NEW_RELEASE_PAGE = "https://github.com/clutcher/sd-metrics-lib/releases/new"
README = Path(__file__).resolve().parents[3] / "README.md"


def read_release_notes(version: str) -> str:
    notes = []
    in_version_section = False
    for line in README.read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            if in_version_section:
                break
            in_version_section = line.strip() == f"### {version}"
            continue
        if in_version_section and line.strip():
            notes.append(line)

    if not notes:
        sys.exit(f"README.md has no entries under '### {version}'")
    return "\n".join(notes)


def build_new_release_url(version: str) -> str:
    query = urlencode({"tag": version, "title": version, "body": read_release_notes(version)})
    return f"{NEW_RELEASE_PAGE}?{query}"


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: new_release_url.py VERSION")
    print(build_new_release_url(sys.argv[1]))
