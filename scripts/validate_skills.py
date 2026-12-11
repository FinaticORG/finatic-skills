#!/usr/bin/env python3
"""Validate SKILL.md frontmatter against the Agent Skills spec (stdlib only)."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def parse_frontmatter(text: str) -> dict[str, str]:
    if not text.startswith("---\n"):
        raise ValueError("missing YAML frontmatter")
    end = text.find("\n---\n", 4)
    if end == -1:
        raise ValueError("unterminated YAML frontmatter")
    fields: dict[str, str] = {}
    for line in text[4:end].splitlines():
        if not line.strip() or line.startswith((" ", "\t", "#")):
            continue
        key, sep, value = line.partition(":")
        if not sep:
            raise ValueError(f"bad frontmatter line: {line!r}")
        fields[key.strip()] = value.strip().strip('"').strip("'")
    return fields


def main() -> int:
    errors: list[str] = []
    skill_dirs = sorted(p for p in (ROOT / "skills").iterdir() if p.is_dir())
    if not skill_dirs:
        errors.append("no skills found")
    for skill_dir in skill_dirs:
        skill_md = skill_dir / "SKILL.md"
        label = skill_md.relative_to(ROOT)
        if not skill_md.is_file():
            errors.append(f"{label}: missing")
            continue
        try:
            fields = parse_frontmatter(skill_md.read_text(encoding="utf-8"))
        except ValueError as error:
            errors.append(f"{label}: {error}")
            continue
        name = fields.get("name", "")
        description = fields.get("description", "")
        if not name or len(name) > 64 or not NAME_RE.match(name):
            errors.append(f"{label}: invalid name {name!r}")
        if name != skill_dir.name:
            errors.append(f"{label}: name {name!r} must match folder {skill_dir.name!r}")
        if not description or len(description) > 1024:
            errors.append(f"{label}: description must be 1-1024 characters (got {len(description)})")
        if "compatibility" in fields and not 1 <= len(fields["compatibility"]) <= 500:
            errors.append(f"{label}: compatibility must be 1-500 characters")
        print(f"ok  {label}" if not any(str(label) in e for e in errors) else f"ERR {label}")

    for manifest in (".claude-plugin/marketplace.json", ".claude-plugin/plugin.json", ".mcp.json"):
        try:
            json.loads((ROOT / manifest).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            errors.append(f"{manifest}: {error}")

    for error in errors:
        print(f"error: {error}", file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
