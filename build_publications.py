#!/usr/bin/env python3
"""Generate publications.html from publications.bib using only Python's standard library."""
from html import escape
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "publications.bib"
OUTPUT = ROOT / "publications.html"


def _escaped(text, index):
    backslashes = 0
    index -= 1
    while index >= 0 and text[index] == "\\":
        backslashes += 1
        index -= 1
    return backslashes % 2 == 1


def _read_value(text, index):
    """Read a braced, quoted, or bare BibTeX field value."""
    while index < len(text) and text[index].isspace():
        index += 1
    if index >= len(text):
        return "", index

    if text[index] == "{":
        start = index + 1
        depth = 1
        index += 1
        while index < len(text) and depth:
            if not _escaped(text, index):
                if text[index] == "{":
                    depth += 1
                elif text[index] == "}":
                    depth -= 1
            index += 1
        return text[start:index - 1], index

    if text[index] == '"':
        start = index + 1
        index += 1
        while index < len(text):
            if text[index] == '"' and not _escaped(text, index):
                return text[start:index], index + 1
            index += 1
        return text[start:], index

    start = index
    while index < len(text) and text[index] not in ",\n\r}":
        index += 1
    return text[start:index].strip(), index


def _parse_fields(body):
    fields = {}
    index = body.find(",") + 1  # Skip the BibTeX citation key.
    while index > 0 and index < len(body):
        while index < len(body) and (body[index].isspace() or body[index] == ","):
            index += 1
        name_match = re.match(r"[A-Za-z][A-Za-z0-9_-]*", body[index:])
        if not name_match:
            index += 1
            continue
        name = name_match.group(0).lower()
        index += len(name_match.group(0))
        while index < len(body) and body[index].isspace():
            index += 1
        if index >= len(body) or body[index] != "=":
            continue
        value, index = _read_value(body, index + 1)
        fields[name] = " ".join(value.split())
        # Skip concatenated or trailing material to the next field delimiter.
        while index < len(body) and body[index] not in ",\n\r":
            index += 1
    return fields


def parse_entries(text):
    entries = []
    index = 0
    while index < len(text):
        marker = re.search(r"@([A-Za-z]+)\s*\{", text[index:])
        if not marker:
            break
        kind = marker.group(1).lower()
        open_at = index + marker.end() - 1
        depth = 1
        cursor = open_at + 1
        while cursor < len(text) and depth:
            if not _escaped(text, cursor):
                if text[cursor] == "{":
                    depth += 1
                elif text[cursor] == "}":
                    depth -= 1
            cursor += 1
        if depth:
            raise ValueError(f"Unclosed BibTeX entry beginning near character {open_at}")
        body = text[open_at + 1:cursor - 1]
        key = body.split(",", 1)[0].strip()
        if kind not in {"comment", "preamble", "string"} and "," in body:
            item = _parse_fields(body)
            item["key"] = key
            item["kind"] = kind
            entries.append(item)
        index = cursor
    return entries

def display(value):
    """Escape plain publication metadata for HTML."""
    return escape(value.replace(r"\&", "&").replace(r"\_", "_").replace(r"\%", "%"))


def render_titles(entries):
    """Convert BibTeX title TeX to HTML/MathML with TeX4ht."""
    if not shutil.which("htlatex"):
        raise SystemExit("htlatex is required to render TeX publication titles (install TeX Live with TeX4ht).")

    document = r"\documentclass{article}" + "\n"
    document += r"\usepackage{amsmath,amssymb}" + "\n"
    document += r"\begin{document}" + "\n"
    for item in entries:
        # BibTeX title fields are treated as TeX, so math can be entered inline.
        document += r"\noindent " + item.get("title", "Untitled") + r"\par" + "\n"
    document += r"\end{document}" + "\n"

    with tempfile.TemporaryDirectory(prefix="homepage-titles-") as workdir:
        tex_file = Path(workdir) / "titles.tex"
        html_file = Path(workdir) / "titles.html"
        tex_file.write_text(document, encoding="utf-8")
        result = subprocess.run(
            ["htlatex", tex_file.name, "xhtml,mathml", " -cunihtf -utf8"],
            cwd=workdir,
            capture_output=True,
            text=True,
        )
        if result.returncode != 0 or not html_file.exists():
            detail = (result.stdout + "\n" + result.stderr)[-4000:]
            raise SystemExit("TeX4ht failed while converting publication titles:\n" + detail)

        source = html_file.read_text(encoding="utf-8", errors="replace")
    titles = re.findall(r"<p\b[^>]*>(.*?)</p>", source, flags=re.DOTALL)
    titles = [re.sub(r"<!--.*?-->", "", title, flags=re.DOTALL) for title in titles]
    titles = [re.sub(r"\s+", " ", title).strip() for title in titles]
    if len(titles) != len(entries):
        raise SystemExit(f"TeX4ht returned {len(titles)} titles for {len(entries)} BibTeX entries.")
    return titles

def authors(value):
    return " · ".join(part.strip() for part in re.split(r"\s+and\s+", value))


def render(entries):
    parts = ['<ol class="publication-list">']
    ordered_entries = sorted(entries, key=lambda item: int(item.get("year", "0")), reverse=True)
    titles = render_titles(ordered_entries)
    for item, title_html in zip(ordered_entries, titles):
        venue = item.get("journal") or item.get("booktitle") or ""
        year = item.get("year", "")
        venue_line = f"{venue}, {year}" if venue and year else venue or year
        links = []
        doi = item.get("doi", "").strip()
        url = item.get("url", "").strip()
        if doi:
            clean_doi = doi.removeprefix("https://doi.org/").removeprefix("http://dx.doi.org/")
            links.append(f'<a href="https://doi.org/{escape(clean_doi, quote=True)}" target="_blank" rel="noopener noreferrer">Link ↗</a>')
        normalized_url = url.removeprefix("https://doi.org/").removeprefix("http://dx.doi.org/")
        if url and normalized_url.lower() != doi.removeprefix("https://doi.org/").removeprefix("http://dx.doi.org/").lower():
            links.append(f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">Link ↗</a>')
        link_html = f'<div class="pub-links">{"".join(links)}</div>' if links else ""
        parts.append(
            '<li class="publication">'
            f'<h3>{title_html}</h3>'
            f'<p class="authors">{escape(authors(item.get("author", "")))}</p>'
            f'<p>{display(venue_line)}</p>{link_html}</li>'
        )
    parts.append('</ol>')
    return "\n".join(parts)

entries = parse_entries(SOURCE.read_text(encoding="utf-8"))
if not entries:
    raise SystemExit("No BibTeX entries found in publications.bib")

page = '''<!doctype html>
<html lang="en" data-theme="light">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="Publications by Karteek Sreenivasaiah in theoretical computer science and computational complexity.">
  <title>Publications · Karteek Sreenivasaiah</title>
  <link rel="stylesheet" href="site.css">
  <script src="theme.js" defer></script>
</head>
<body>
  <div class="shell">
    <header class="topbar">
      <a class="wordmark" href="index.html">KARTEEK <span>SREENIVASAIAH</span></a>
      <nav aria-label="Main navigation">
        <a href="index.html">About</a>
        <a href="publications.html" aria-current="page">Publications</a>
        <a href="teaching.html">Teaching</a>
        <button class="theme-toggle" type="button" data-theme-toggle aria-label="Switch to dark theme" aria-pressed="false"><svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M20.2 15.1A8.5 8.5 0 0 1 8.9 3.8 8.6 8.6 0 1 0 20.2 15.1Z"/></svg></button>
      </nav>
    </header>
    <main>
      <header class="page-heading">
        <h1>Publications</h1>
        <p>A record of my publications (courtesy of DBLP): <a href="https://dblp.org/pid/16/9960.html">DBLP Karteek Sreenivasaiah.</a></p>
      </header>
      Please note that authors are ordered by last name 
      (<a href="https://en.wikipedia.org/wiki/Academic_authorship#Authorship_in_mathematics">"Hardy-Littlewood rule"</a>).
      ''' + render(entries) + '''
    </main>
    <footer><span>© 2026 Karteek Sreenivasaiah</span><span>University of Liverpool · School of Computer Science and Informatics</span></footer>
  </div>
</body>
</html>
'''
OUTPUT.write_text(page, encoding="utf-8")
print(f"Wrote {OUTPUT.name} with {len(entries)} publications.")
