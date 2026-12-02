#!/usr/bin/env python3
"""Set the document language on the Chinese pages of the built site.

The Material theme emits `<html lang="en">` for every page because the theme
language is English. For a bilingual repository that is wrong for half the
site: a screen reader announces the Chinese chapters with an English voice,
and the browser picks Latin metrics for CJK text. Every page under a Chinese
path therefore gets `lang="zh-Hans"` after the build.

Which pages are Chinese is decided by where they live, not by inspecting
their content -- the directory layout is the source of truth for the language
track, exactly as it is for the rest of the documentation.

Usage:
    python3 scripts/fix_site_lang.py <site-dir>           # rewrite in place
    python3 scripts/fix_site_lang.py --check <site-dir>   # verify only
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

# Three ways a page can be Chinese, all decided by its location:
#   * it lives in the Chinese chapter track (`zh/...`)
#   * it lives in the Chinese pitfall track (`pitfalls/中文版/...`)
#   * its name says so (`zh-index.html`, `GLOSSARY.zh-CN.html`, and the
#     `.zh-CN.html` twins in references/)
# Everything else is the English track. `references/` deliberately is not a
# path rule: that directory holds both tracks side by side, told apart by
# the suffix.
HTML_LANG = re.compile(r'(<html\b[^>]*\blang=")([^"]*)(")')


def is_chinese(relative: str) -> bool:
    rel = relative.replace("\\", "/")
    # Directory URLs turn `QUICK_REFERENCE.zh-CN.md` into
    # `QUICK_REFERENCE.zh-CN/index.html`, so the marker lives in a path
    # component, not necessarily in the file name. Every component is
    # therefore checked.
    parts = rel.split("/")
    if any(marker in part for part in parts for marker in
           ("zh-CN", "zh-index")):
        return True
    return rel.startswith("zh/") or "/zh/" in rel or "pitfalls/中文版/" in rel


def lang_of(relative: str) -> str:
    return "zh-Hans" if is_chinese(relative) else "en"


def process(site: Path, check: bool) -> int:
    problems: list[str] = []
    touched = 0
    for html in sorted(site.rglob("*.html")):
        relative = html.relative_to(site).as_posix()
        expected = lang_of(relative)
        text = html.read_text(encoding="utf-8", errors="replace")
        match = HTML_LANG.search(text)
        if not match:
            problems.append(f"{relative}: no <html lang=...> attribute")
            continue
        if match.group(2) == expected:
            continue
        if check:
            problems.append(
                f"{relative}: lang is {match.group(2)!r}, should be "
                f"{expected!r}"
            )
            continue
        html.write_text(
            HTML_LANG.sub(lambda m: m.group(1) + expected + m.group(3), text,
                          count=1),
            encoding="utf-8",
        )
        touched += 1

    if check:
        if problems:
            print(f"{len(problems)} page(s) carry the wrong language:")
            for problem in problems[:20]:
                print(f"  {problem}")
            return 1
        print(f"all pages under {site} carry the right document language")
        return 0

    print(f"tagged {touched} page(s) with lang=zh-Hans under {site}")
    return 0


def main() -> int:
    args = sys.argv[1:]
    check = "--check" in args
    args = [a for a in args if a != "--check"]
    if len(args) != 1:
        print(__doc__)
        return 2
    site = Path(args[0])
    if not site.is_dir():
        print(f"no such site directory: {site}", file=sys.stderr)
        return 2
    return process(site, check)


if __name__ == "__main__":
    sys.exit(main())
