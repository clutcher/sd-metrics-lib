import sys
from pathlib import Path
from urllib.parse import urlencode


def find_release_notes(readme_text: str, version: str) -> str:
    notes = []
    is_in_version_section = False
    for line in readme_text.splitlines():
        if line.startswith("#"):
            if is_in_version_section:
                break
            is_in_version_section = line.strip() == f"### {version}"
            continue
        if is_in_version_section and line.strip():
            notes.append(line)

    return "\n".join(notes)


def read_release_notes(version: str) -> str:
    readme_path = Path(__file__).resolve().parents[3] / "README.md"
    release_notes = find_release_notes(readme_path.read_text(encoding="utf-8"), version)
    if not release_notes:
        sys.exit(f"README.md has no entries under '### {version}'")

    return release_notes


def build_new_release_url(version: str) -> str:
    release_notes = read_release_notes(version)
    query = urlencode({"tag": version, "title": version, "body": release_notes})
    return f"https://github.com/clutcher/sd-metrics-lib/releases/new?{query}"


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: new_release_url.py VERSION")
    print(build_new_release_url(sys.argv[1]))
