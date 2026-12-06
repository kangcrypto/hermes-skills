#!/usr/bin/env python3
"""
JS string escape recovery for broken .js data files.

When a `.js` data file has `\'` (backslash-apostrophe) artifacts in double-quoted
strings (typical from JSON-to-JS conversion), this script:
  1. Identifies the problem
  2. Backs up the file
  3. Tries to convert problematic string fields to template literals (backticks)
  4. Validates with node --check

Usage:
  python3 js-escape-recovery.py <path-to-js-data-file>

If the fix fails, the backup is preserved so you can restore and try a different approach.
"""
import sys
import re
import json
import subprocess
import shutil
from pathlib import Path


def find_text_fields(content: str) -> list:
    """Find all `text: "..."` and similar field positions."""
    return list(re.finditer(r'(text:\s*)"((?:[^"\\]|\\.)*)"', content))


def find_unbalanced_strings(content: str) -> list:
    """Return line numbers that have unbalanced quotes (odd count)."""
    bad = []
    for i, line in enumerate(content.split("\n"), 1):
        # Count " in this line that aren't escaped and aren't inside other strings
        # Heuristic: count raw " and see if even
        if line.count('"') > 0 and line.count('"') % 2 != 0:
            bad.append(i)
    return bad


def convert_to_template(content: str) -> tuple:
    """Convert `field: "..."` to `field: \`...\`` for fields containing apostrophes.

    Returns (new_content, count_converted).
    """
    text_pattern = re.compile(r'(text:\s*)"((?:[^"\\]|\\.)*)"')

    def repl(m):
        prefix = m.group(1)
        body = m.group(2)
        # Try to decode the body
        try:
            decoded = json.loads(f'"{body}"')
        except json.JSONDecodeError:
            decoded = body
        # Escape for template literal
        safe = (
            decoded
            .replace("\\", "\\\\")
            .replace("`", "\\`")
            .replace("${", "\\${")
        )
        return f"{prefix}`{safe}`"

    new_content = text_pattern.sub(repl, content)
    return new_content, len(text_pattern.findall(content))


def validate_with_node(path: Path) -> tuple:
    """Run node --check on the file. Returns (ok: bool, error_msg: str)."""
    try:
        result = subprocess.run(
            ["node", "--check", str(path)],
            capture_output=True,
            text=True,
            timeout=10,
        )
        return result.returncode == 0, result.stderr
    except FileNotFoundError:
        return None, "node not found"


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    target = Path(sys.argv[1])
    if not target.exists():
        print(f"File not found: {target}")
        sys.exit(1)

    content = target.read_text(encoding="utf-8")
    bad_lines = find_unbalanced_strings(content)

    print(f"File: {target}")
    print(f"Size: {len(content)} chars, {content.count(chr(10))} lines")
    print(f"Unbalanced quote lines: {len(bad_lines)}")

    if not bad_lines:
        print("No issues found, nothing to do.")
        return

    print(f"\nFirst 5 bad lines: {bad_lines[:5]}")

    # Back up
    backup = target.with_suffix(target.suffix + ".bak")
    shutil.copy2(target, backup)
    print(f"\nBackup saved: {backup}")

    # Try to fix
    new_content, count = convert_to_template(content)
    target.write_text(new_content, encoding="utf-8")
    print(f"Converted {count} text fields to template literals")

    # Validate
    ok, err = validate_with_node(target)
    if ok is None:
        print("(node not available, skipping validation)")
    elif ok:
        print(f"\n✓ Syntax valid! {target}")
    else:
        print(f"\n✗ Still has syntax errors:")
        print(err[:500])
        print(f"\nBackup preserved at {backup} — restore with `cp {backup} {target}`")


if __name__ == "__main__":
    main()
