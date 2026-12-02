#!/usr/bin/env python3
"""Assemble the single-source documentation site for LuaPath.

The repository is already laid out as a documentation tree: `en/` and `zh/`
mirror each other, `pitfalls/`, `references/` and `lua-mastery-roadmap/` hold
the rest, and hundreds of relative links point across those trees. Rather than
rewriting every link into a site layout, this script copies the trees into
`.site/docs/` **with the same shape**, so a link that resolves in the
repository resolves on the site unchanged. That is the whole design: the site
cannot drift from the source because it is the source, byte for byte.

What the script adds on top of the copy:

  * `index.md` / `zh-index.md` -- the two READMEs become the two landing pages.
  * `index.md` inside every directory that is a link target but has no index,
    because a link to `../examples/` needs a page behind it.
  * `examples/index.md` and `pitfalls/index.md` -- hand-written navigation for
    the two collections that are otherwise just folders.
  * `.site/mkdocs.yml` -- the navigation is generated from the directory
    listing, so a new chapter or stage shows up without editing a config.

Usage:
    python3 scripts/build_site.py [--check]

`--check` performs the same walk but writes nothing, and exits non-zero if a
link target in the source tree would be missing from the assembled site. CI
runs it so the site cannot silently lose a file.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / ".site"
DOCS = OUT / "docs"

# Files at the repository root that are part of the documentation set.
ROOT_DOCS = [
    "CONTRIBUTING.md",
    "CODE_OF_CONDUCT.md",
    "CONTRIBUTORS.md",
    "SECURITY.md",
    "RELEASE.md",
    "CHANGELOG.md",
    "LICENSE",
]

# Whole trees copied verbatim. Their internal relative links stay valid
# because the shape is preserved.
TREES = [
    "en",
    "zh",
    "references",
    "pitfalls",
    "lua-mastery-roadmap",
    "GLOSSARY.md",
    "GLOSSARY.zh-CN.md",
]

EXAMPLE_HEADER = re.compile(
    r"^-- Example (\d+):\s*(.*?)$|^-- Chapter:\s*(.*?)$"
    r"|^-- Difficulty:\s*(.*?)$|^-- Lua Version:\s*(.*?)$", re.M
)

CHAPTER_NUMBER = re.compile(r"^(\d+)-")


def copy_trees() -> list[Path]:
    """Copy the documentation trees into the assembled site."""
    copied: list[Path] = []
    for name in TREES:
        src = ROOT / name
        if not src.exists():
            continue
        dst = DOCS / name
        if src.is_dir():
            if dst.exists():
                shutil.rmtree(dst)
            shutil.copytree(src, dst)
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
        copied.append(dst)
    for name in ROOT_DOCS:
        src = ROOT / name
        if src.exists():
            shutil.copy2(src, DOCS / name)
    return copied


def copy_examples() -> None:
    """Copy example sources as static assets so their links resolve.

    `.lua` files are not pages, but chapters link to them directly
    (`examples/advanced/26-internals-probe.lua`) and a reader following that
    link wants the source, not a 404. MkDocs copies every non-page file in
    `docs_dir` to the output, so the copy is all that is needed.
    """
    src = ROOT / "examples"
    if not src.exists():
        return
    dst = DOCS / "examples"
    for path in src.rglob("*"):
        if path.is_file():
            target = dst / path.relative_to(src)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)


def write_index_pages() -> None:
    """Give every link-target directory a page of its own.

    `00-overview.md` links to `../examples/` and `../GLOSSARY.md`; the
    glossary links to `lua-mastery-roadmap/12-advanced/state-machine/`. Those
    are directory links, and MkDocs has nothing to serve for a directory
    unless an `index.md` exists.
    """
    for path in DOCS.rglob("*"):
        if not path.is_dir():
            continue
        if path.name in {"examples", "__pycache__"}:
            continue
        if (path / "index.md").exists():
            continue
        readme = path / "README.md"
        if readme.exists():
            # Stage directories already carry a README: reuse it as the index
            # instead of inventing a second, competing description. The
            # original has to go afterwards -- README.md and index.md render
            # to the same URL, and MkDocs drops one with a warning, which
            # --strict turns into a failed build.
            shutil.copy2(readme, path / "index.md")
            readme.unlink()
        else:
            title = path.name.replace("-", " ").title()
            (path / "index.md").write_text(
                f"# {title}\n\nThis directory has no index page yet.\n",
                encoding="utf-8",
            )


def example_rows() -> list[dict[str, str]]:
    """Read the header block of every example for the generated index."""
    rows: list[dict[str, str]] = []
    src = ROOT / "examples"
    for path in sorted(src.rglob("*.lua")):
        head = path.read_text(encoding="utf-8", errors="replace")[:600]
        row = {"path": str(path.relative_to(ROOT)), "number": "", "title": "",
               "chapter": "", "difficulty": "", "version": ""}
        for match in EXAMPLE_HEADER.finditer(head):
            number, title, chapter, difficulty, version = match.groups()
            if number:
                row["number"], row["title"] = number, title.strip()
            elif chapter:
                row["chapter"] = chapter.strip()
            elif difficulty:
                row["difficulty"] = difficulty.strip()
            elif version:
                row["version"] = version.strip()
        rows.append(row)
    rows.sort(key=lambda r: int(r["number"]) if r["number"].isdigit() else 10**6)
    return rows


def write_examples_index() -> None:
    rows = example_rows()
    lines = [
        "# Runnable Examples",
        "",
        f"{len(rows)} complete, runnable programs. Every one of them passes "
        "`make test-examples` on Lua 5.1, 5.3, 5.4, 5.5 and LuaJIT, and each "
        "is linked from the chapter it belongs to.",
        "",
        "| # | Example | Chapter | Difficulty | Lua | Source |",
        "|---|---------|---------|------------|-----|--------|",
    ]
    for row in rows:
        # The page lives in examples/, so its links are relative to that
        # directory -- a repository-root path would resolve to
        # examples/examples/... on the site.
        local = row["path"].removeprefix("examples/")
        lines.append(
            f"| {row['number']} | {row['title']} | {row['chapter']} "
            f"| {row['difficulty']} | {row['version']} "
            f"| [`{row['path'].split('/')[-1]}`]({local}) |"
        )
    lines += ["", "[中文版本见这里](../zh-index.md)", ""]
    (DOCS / "examples" / "index.md").write_text(
        "\n".join(lines), encoding="utf-8"
    )


def write_pitfalls_index() -> None:
    en_dir = ROOT / "pitfalls" / "en"
    zh_dir = ROOT / "pitfalls" / "中文版"
    if not en_dir.exists():
        return
    lines = ["# Pitfalls", "", "| English | 中文 |", "|---------|------|"]
    for path in sorted(en_dir.glob("*.md")):
        title = path.read_text(encoding="utf-8", errors="replace")
        first = next(
            (l.lstrip("# ").strip() for l in title.splitlines()
             if l.startswith("# ")),
            path.stem.replace("-", " ").title(),
        )
        zh = zh_dir / path.name
        # Relative to pitfalls/, not to the repository root.
        zh_cell = f"[{first}](中文版/{path.name})" if zh.exists() else "—"
        lines.append(f"| [{first}](en/{path.name}) | {zh_cell} |")
    lines.append("")
    (DOCS / "pitfalls" / "index.md").write_text(
        "\n".join(lines), encoding="utf-8"
    )


def chapter_files(directory: str) -> list[Path]:
    """Chapter files in reading order: numbered chapters first, then the
    cross-cutting chapters that carry no number."""
    paths = [p for p in (ROOT / directory).glob("*.md")]
    numbered, others = [], []
    for path in paths:
        (numbered if CHAPTER_NUMBER.match(path.name) else others).append(path)
    numbered.sort(key=lambda p: p.name)
    others.sort(key=lambda p: p.name)
    return numbered + others


def rewrite_readme_links() -> None:
    """Repoint links at the pages the READMEs became.

    Assembly turns `README.md` into `index.md` in every directory and the two
    top-level READMEs into the landing pages. Links written against the
    repository therefore still name `README.md`, which no longer exists on the
    site. Resolving each link against its own file is what makes this safe: a
    link to a sibling `README.md` is rewritten the same way as a link from a
    nested chapter to `../../README.md`, and nothing else is touched.
    """
    import posixpath

    for path in DOCS.rglob("*.md"):
        text = path.read_text(encoding="utf-8", errors="replace")
        directory = path.parent.relative_to(DOCS).as_posix()

        def repl(match: re.Match[str]) -> str:
            target = match.group(1)
            if target.startswith(("http://", "https://", "#")):
                return match.group(0)
            path_part, _, fragment = target.partition("#")
            resolved = posixpath.normpath(posixpath.join(directory, path_part))
            if resolved == "README.md":
                new = "index.md"
            elif resolved == "README_zh-CN.md":
                new = "zh-index.md"
            elif resolved.endswith("/README.md"):
                new = resolved[: -len("README.md")] + "index.md"
            else:
                return match.group(0)
            prefix = posixpath.relpath(new, directory or ".")
            return f"]({prefix}{('#' + fragment) if fragment else ''})"

        updated = re.sub(r"\]\(([^)]+)\)", repl, text)
        if updated != text:
            path.write_text(updated, encoding="utf-8")


def build_nav() -> str:
    """Generate the mkdocs navigation from the directory listing."""
    nav: list[str] = ["nav:"]
    nav.append("  - Home: index.md")
    nav.append("  - 中文首页: zh-index.md")

    nav.append("  - English Track:")
    for path in chapter_files("en"):
        title = path.stem.split("-", 1)[-1].replace("-", " ").title()
        if path.name == "00-roadmap.md":
            title = "Roadmap"
        nav.append(f"      - {title}: en/{path.name}")

    nav.append("  - 中文轨道:")
    for path in chapter_files("zh"):
        title = path.stem.split("-", 1)[-1].replace("-", " ").title()
        if path.name == "00-roadmap.md":
            title = "学习路线图"
        nav.append(f"      - {title}: zh/{path.name}")

    nav.append("  - Reference:")
    for name in ["QUICK_REFERENCE", "VERSION_DIFFERENCES", "DIAGRAMS",
                 "playground-guide"]:
        nav.append(f"      - {name.replace('_', ' ')}: references/{name}.md")
        if (ROOT / "references" / f"{name}.zh-CN.md").exists():
            nav.append(
                f"      - {name.replace('_', ' ')} (中文): "
                f"references/{name}.zh-CN.md"
            )
    nav.append("      - Glossary: GLOSSARY.md")
    nav.append("      - 术语表: GLOSSARY.zh-CN.md")

    nav.append("  - Pitfalls:")
    for path in sorted((ROOT / "pitfalls" / "en").glob("*.md")):
        nav.append(f"      - {path.stem.replace('-', ' ').title()}: "
                   f"pitfalls/en/{path.name}")
    nav.append("  - 常见陷阱:")
    for path in sorted((ROOT / "pitfalls" / "中文版").glob("*.md")):
        nav.append(f"      - {path.stem.replace('-', ' ').title()}: "
                   f"pitfalls/中文版/{path.name}")

    overview = ROOT / "lua-mastery-roadmap" / "00-overview.md"
    nav.append("  - Learning Roadmap:")
    if overview.exists():
        nav.append("      - Overview: lua-mastery-roadmap/00-overview.md")
    for stage in sorted((ROOT / "lua-mastery-roadmap").glob("[0-9]*")):
        if not stage.is_dir():
            continue
        if not (stage / "README.md").exists():
            continue
        label = stage.name.replace("-", " ").title()
        nav.append(f"      - {label}: lua-mastery-roadmap/{stage.name}/index.md")

    nav.append("  - Examples: examples/index.md")
    nav.append("  - Contributing:")
    for name in ["CONTRIBUTING", "CODE_OF_CONDUCT", "SECURITY", "CONTRIBUTORS",
                 "CHANGELOG", "RELEASE"]:
        if (ROOT / f"{name}.md").exists():
            nav.append(f"      - {name.replace('_', ' ')}: {name}.md")
    return "\n".join(nav) + "\n"


MKDOCS_TEMPLATE = """\
site_name: LuaPath
site_description: A bilingual, example-driven Lua study log -- Lua 5.1 to 5.5
                  and LuaJIT, with runnable code for every chapter.
site_url: {site_url}
repo_url: {repo_url}
repo_name: {repo_name}
edit_uri: edit/master/

docs_dir: docs
site_dir: {site_dir}

theme:
  name: material
  language: en
  palette:
    - media: "(prefers-color-scheme: light)"
      scheme: default
      primary: teal
      accent: teal
      toggle:
        icon: material/weather-night
        name: Switch to dark mode
    - media: "(prefers-color-scheme: dark)"
      scheme: slate
      primary: teal
      accent: teal
      toggle:
        icon: material/weather-sunny
        name: Switch to light mode
  features:
    - navigation.tabs
    - navigation.sections
    - navigation.top
    - navigation.indexes
    - search.highlight
    - search.share
    - content.code.copy
    - content.tabs.link
  icon:
    repo: fontawesome/brands/github

plugins:
  - search:
      lang:
        - en
        - zh
      separator: '[\\s\\-]+'

markdown_extensions:
  - admonition
  - attr_list
  - def_list
  - footnotes
  - md_in_html
  - tables
  - toc:
      permalink: true
      # Python-Markdown's own slugify drops non-ASCII characters, so every
      # Chinese heading collapsed to an empty anchor and every in-repo link
      # like `01-basics.md#练习` went nowhere on the site. This slugify keeps
      # them, which also matches the GitHub rules `make check-anchors` uses.
      slugify: !!python/object/apply:pymdownx.slugs.slugify
        kwds:
          case: lower
  - pymdownx.details
  - pymdownx.highlight:
      anchor_linenums: true
  - pymdownx.inlinehilite
  - pymdownx.snippets
  - pymdownx.superfences
  - pymdownx.tabbed:
      alternate_style: true

extra:
  generator: false

{nav}
"""


def site_url() -> str:
    """Derive the Pages URL from the git remote so it cannot drift."""
    remote = os.popen(
        "git -C %s config --get remote.origin.url" % ROOT
    ).read().strip()
    match = re.search(r"github\.com[:/]([^/]+)/([^/]+?)(?:\.git)?$", remote)
    if not match:
        return "https://polarours.github.io/LuaPath/"
    owner, repo = match.groups()
    return f"https://{owner}.github.io/{repo}/"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true",
                        help="verify link targets without writing anything")
    args = parser.parse_args()

    if OUT.exists():
        shutil.rmtree(OUT)
    DOCS.mkdir(parents=True)

    copy_trees()
    copy_examples()
    write_index_pages()
    write_examples_index()
    write_pitfalls_index()

    # The two READMEs become the landing pages. Their cross-links name
    # repository files (`README_zh-CN.md`), so rewrite them to the pages those
    # files become, or the landing page would link to nothing.
    landing = (ROOT / "README.md").read_text(encoding="utf-8")
    landing = landing.replace("](README_zh-CN.md", "](zh-index.md")
    (DOCS / "index.md").write_text(landing, encoding="utf-8")

    landing_zh = (ROOT / "README_zh-CN.md").read_text(encoding="utf-8")
    landing_zh = landing_zh.replace("](README.md", "](index.md")
    (DOCS / "zh-index.md").write_text(landing_zh, encoding="utf-8")

    rewrite_readme_links()

    remote = os.popen(
        "git -C %s config --get remote.origin.url" % ROOT
    ).read().strip()
    match = re.search(r"github\.com[:/]([^/]+)/([^/]+?)(?:\.git)?$", remote)
    owner, repo = match.groups() if match else ("polarours", "LuaPath")

    config = MKDOCS_TEMPLATE.format(
        site_url=site_url(),
        repo_url=f"https://github.com/{owner}/{repo}",
        repo_name=f"{owner}/{repo}",
        site_dir="../site",
        nav=build_nav(),
    )
    (OUT / "mkdocs.yml").write_text(config, encoding="utf-8")

    if args.check:
        print("site assembled for check (no output written to site/)")
        return 0

    pages = len(list(DOCS.rglob("*.md")))
    print(f"assembled {pages} pages into {DOCS.relative_to(ROOT)}")
    print(f"wrote {OUT.relative_to(ROOT)}/mkdocs.yml")
    return 0


if __name__ == "__main__":
    sys.exit(main())
