"""Read-only checks for bstack's default project records. Python 3.9+."""

import argparse
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit


def check(root):
    errors = []
    statuses = {}
    dependencies = {}
    linked = {}

    def read(path):
        text = path.read_text(encoding="utf-8")
        # Ignore examples inside fenced code and inline code.
        text = re.sub(r"^```.*?^```[ \t]*$", "", text, flags=re.M | re.S)
        text = re.sub(r"`[^`\n]*`", "", text)
        linked[path] = set()
        for target in re.findall(r"\]\(([^\s)]+)\)", text):
            url = urlsplit(target)
            if url.scheme or url.netloc or not url.path:
                continue
            dest = (path.parent / unquote(url.path)).resolve()
            linked[path].add(dest)
            if not dest.exists():
                errors.append(f"{path.name}: missing link {target}")
        return text

    def register(path, key, status):
        if key in statuses:
            errors.append(f"{path.name}: duplicate {key}")
        statuses[key] = status

    for file, prefix in (("principles.md", "P"), ("goals.md", "G")):
        path = root / file
        if not path.is_file():
            continue
        sections = re.split(r"^## +", read(path), flags=re.M)[1:]
        if not sections:
            errors.append(f"{file}: no {prefix} records")
        for section in sections:
            lines = [line.strip() for line in section.splitlines() if line.strip()]
            heading = re.fullmatch(rf"({prefix}[0-9]{{2,}}) +.+", lines[0] if lines else "")
            if not heading or len(lines) < 3:
                errors.append(f"{file}: expected {prefix} heading, status and body near {section[:50]!r}")
                continue
            key = heading[1]
            status = re.fullmatch(r"\*\*(Established|Proposed|Retired)\*\*((?: +P[0-9]{2,})*)", lines[1])
            if not status or (prefix == "P" and status[2]):
                errors.append(f"{file}: invalid status or references for {key}")
                continue
            register(path, key, status[1])
            dependencies[key] = status[2].split()

    research = root / "research"
    index = research / "index.md"
    if index.is_file():
        read(index)
    for path in sorted(research.glob("R*.md")):
        lines = [line.strip() for line in read(path).splitlines() if line.strip()]
        match = re.fullmatch(r"(R[0-9]{3,})-[a-z0-9-]+\.md", path.name)
        if not match or len(lines) < 3 or not lines[0].startswith(f"# {match[1]} "):
            errors.append(f"{path.name}: expected matching study heading, goals and body")
            continue
        key = match[1]
        register(path, key, "Study")
        if lines[1] != "Standalone":
            if not re.fullmatch(r"G[0-9]{2,}( +G[0-9]{2,})*", lines[1]):
                errors.append(f"{key}: expected goal IDs or Standalone")
            else:
                dependencies[key] = lines[1].split()
        if path.resolve() not in linked.get(index, set()):
            errors.append(f"{key}: missing link in research/index.md")

    if not statuses:
        errors.append("No default bstack records found")
    for key, refs in dependencies.items():
        for ref in refs:
            if ref not in statuses:
                errors.append(f"{key}: unknown {ref}")
            elif statuses[key] == "Established" and statuses[ref] != "Established":
                errors.append(f"{key}: cannot depend on {statuses[ref]} {ref}")
    return errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="main checkout's .agents/bstack directory")
    args = parser.parse_args()
    problems = check(args.directory)
    if problems:
        parser.exit(1, "\n".join(problems) + "\n")
    print("Project records and local file links checked.")
