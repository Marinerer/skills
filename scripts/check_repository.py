"""Validate skill metadata and repository Markdown links."""

from pathlib import Path
import subprocess
import sys
from urllib.parse import unquote, urlsplit

from markdown_it import MarkdownIt


ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
README = ROOT / "README.md"
MARKDOWN = MarkdownIt("commonmark").enable("table")
LINK_ATTRIBUTES = {"link_open": "href", "image": "src"}


def local_links(document: Path):
    for token in MARKDOWN.parse(document.read_text(encoding="utf-8")):
        for child in token.children or ():
            attribute = LINK_ATTRIBUTES.get(child.type)
            if attribute is None:
                continue
            link = child.attrGet(attribute)
            url = urlsplit(link)
            if url.scheme or url.netloc or not url.path:
                continue
            path = unquote(url.path)
            base = ROOT if path.startswith("/") else document.parent
            yield link, (base / path.lstrip("/")).resolve()


def main() -> int:
    errors = []
    directories = sorted(path for path in SKILLS.iterdir() if path.is_dir())
    expected = {directory / "SKILL.md" for directory in directories}
    if not expected:
        errors.append("No skill directories found under skills/.")

    for directory in directories:
        result = subprocess.run(["skills-ref", "validate", str(directory)])
        if result.returncode:
            errors.append(f"Invalid skill: {directory.relative_to(ROOT)}")

    listed = set()
    documents = sorted([*ROOT.glob("*.md"), *(ROOT / "docs").rglob("*.md"), *SKILLS.rglob("*.md")])
    if README not in documents:
        errors.append("README.md is missing.")
    for document in documents:
        for link, target in local_links(document):
            if not target.is_relative_to(ROOT) or not target.exists():
                errors.append(f"{document.relative_to(ROOT)}: invalid local link {link}")
            if document == README and target.name == "SKILL.md" and target.parent.parent == SKILLS:
                listed.add(target)

    for missing in sorted(expected - listed):
        errors.append(f"README.md: missing skill link to {missing.relative_to(ROOT)}")

    for error in errors:
        print(error, file=sys.stderr)
    if errors:
        return 1
    print(f"Validated {len(expected)} skills and local links in {len(documents)} Markdown files.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
