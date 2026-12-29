"""Build the portfolio into _site/.

    python build.py            build once
    python build.py --serve    build, then preview at http://localhost:8000

Lessons are read from lessons/. See lessons/README.md for how to add one.
"""
import re
import shutil
import sys
import zlib
from datetime import date
from html import escape
from pathlib import Path
from urllib.parse import quote

import markdown
from pygments.formatters import HtmlFormatter

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "_site"
PAGES = ROOT / "pages"
LESSONS = ROOT / "lessons"
SITE_URL = "https://soneou.github.io/soneou/"
REPO_URL = "https://github.com/soneou/soneou/blob/main/"
STATIC = ["assets", "favicon.svg", "portfolio.css", "robots.txt", "script.js", "site.webmanifest"]
NAV = [("Home", ""), ("Projects", "projects/"), ("Lessons", "lessons/"), ("Contact", "contact/")]
FILE_TYPES = {".pdf": "PDF", ".pptx": "Slides", ".ppt": "Slides", ".docx": "Word",
              ".xlsx": "Excel", ".ipynb": "Notebook", ".zip": "ZIP"}
KATEX = "https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/"
MATH_HEAD = (f'<link rel="stylesheet" href="{KATEX}katex.min.css">'
             f'<script defer src="{KATEX}katex.min.js"></script>'
             f'<script defer src="{KATEX}contrib/auto-render.min.js" '
             'onload="renderMathInElement(document.body)"></script>')


def read(path):
    return path.read_text(encoding="utf-8-sig")


def fill(template, values):
    """Replace {{name}} once, so page text that contains braces is left alone."""
    return re.sub(r"\{\{(\w+)\}\}", lambda m: str(values.get(m[1], m[0])), template)


def natural(path):
    """Sort key that puts 2-intro before 10-review."""
    return [(0, int(s), "") if s.isdigit() else (1, 0, s.lower())
            for s in re.split(r"(\d+)", path.as_posix()) if s]


def pretty(name):
    """01-linear-regression -> Linear regression"""
    text = re.sub(r"^\d+[\s._-]+", "", name)
    text = re.sub(r"[_-]+", " ", text).strip() or name
    return text[0].upper() + text[1:]


def front_matter(text):
    match = re.match(r"---\s*\n(.*?)\n---\s*(?:\n|$)", text, re.S)
    if not match:
        return {}, text
    meta = {}
    for line in match[1].splitlines():
        key, sep, value = line.partition(":")
        if sep:
            meta[key.strip().lower()] = value.strip().strip("\"'")
    return meta, text[match.end():]


def write_page(url, title, description, content, sidebar=None, head=""):
    """url is relative to the site root: '' or 'projects/' or 'lessons/a/b.html'."""
    target = OUT / url / "index.html" if not url or url.endswith("/") else OUT / url
    root = "../" * url.count("/")
    current = url.split("/")[0]
    nav = "".join(
        f'<a href="{root + href or "./"}"'
        f'{" aria-current=" + chr(34) + "page" + chr(34) if href.strip("/") == current else ""}>{name}</a>'
        for name, href in NAV)
    values = {"root": root, "nav": nav, "title": escape(title), "description": escape(description),
              "url": SITE_URL + quote(url), "year": date.today().year, "head": head,
              "version": VERSION}
    values["sidebar"] = fill(sidebar if sidebar is not None else read(PAGES / "sidebar.html"), values)
    values["content"] = content.replace("{{root}}", root)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(fill(read(PAGES / "layout.html"), values), encoding="utf-8")
    URLS.append(url)


def load_lessons():
    """Return [(course, [lesson, ...]), ...] and copy every lesson file across."""
    courses = {}
    for path in sorted((p for p in LESSONS.rglob("*") if p.is_file()),
                       key=lambda p: natural(p.relative_to(LESSONS))):
        rel = path.relative_to(LESSONS)
        if any(part.startswith(("_", ".", "~")) for part in rel.parts) or path.name == "README.md":
            continue
        kind = path.suffix.lower()
        lesson = {"rel": rel, "date": "", "description": ""}
        if kind == ".md":
            meta, body = front_matter(read(path))
            if meta.get("draft", "").lower() in ("true", "yes"):
                continue
            heading = re.match(r"\s*#\s+(.+?)\s*#*\s*(?:\n|$)", body)
            if heading:
                body = body[heading.end():]
            lesson.update(kind="Lesson", body=body, date=meta.get("date", ""),
                          description=meta.get("description", ""),
                          title=meta.get("title") or (heading[1] if heading else pretty(path.stem)),
                          url="lessons/" + rel.with_suffix(".html").as_posix())
        else:
            target = OUT / "lessons" / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
            if kind not in FILE_TYPES:
                continue  # images and data used by a lesson: published, not listed
            lesson.update(kind=FILE_TYPES[kind], title=pretty(path.stem), url="lessons/" + rel.as_posix())
            if kind == ".ipynb":
                lesson["external"] = REPO_URL + quote("lessons/" + rel.as_posix())
        course = pretty(rel.parts[0]) if len(rel.parts) > 1 else ""
        courses.setdefault(course, []).append(lesson)
    return list(courses.items())


def lesson_rows(lessons):
    rows = []
    for item in lessons:
        href = item.get("external") or "{{root}}" + quote(item["url"])
        note = f'<p>{escape(item["description"])}</p>' if item["description"] else ""
        meta = " · ".join(filter(None, [item["kind"], escape(item["date"])]))
        rows.append(f'<li><div><a href="{href}">{escape(item["title"])}</a>{note}</div>'
                    f'<span class="meta">{meta}</span></li>')
    return '<ol class="lesson-list">' + "".join(rows) + "</ol>"


def write_lesson(item, course, before, after):
    md = markdown.Markdown(
        extensions=["tables", "footnotes", "attr_list", "md_in_html", "sane_lists", "toc",
                    "pymdownx.superfences", "pymdownx.highlight", "pymdownx.arithmatex"],
        extension_configs={"toc": {"toc_depth": "2-3"}, "pymdownx.arithmatex": {"generic": True},
                           "pymdownx.highlight": {"guess_lang": False}})
    body = md.convert(item["body"])
    body = re.sub(r'(<a [^>]*href="(?!https?:)[^"#]*)\.md(?=[#"])', r"\1.html", body)
    body = body.replace("<table>", '<div class="table-wrap"><table>').replace("</table>", "</table></div>")
    body = body.replace("{{", "&#123;&#123;")  # keep literal braces out of the templating

    def step(other, label):
        if not other:
            return "<span></span>"
        return f'<a href="{{{{root}}}}{quote(other["url"])}"><span>{label}</span>{escape(other["title"])}</a>'

    byline = " · ".join(escape(x) for x in (course, item["date"]) if x)
    content = (f'<article class="lesson"><h1>{escape(item["title"])}</h1>'
               + (f'<p class="meta">{byline}</p>' if byline else "") + body + "</article>")
    if before or after:
        content += ('<nav class="lesson-steps" aria-label="More lessons">'
                    + step(before, "Previous") + step(after, "Next") + "</nav>")
    sidebar = '<a class="back" href="{{root}}lessons/">All lessons</a>'
    if md.toc_tokens:
        sidebar += f'<nav class="toc-box" aria-label="On this page"><p>On this page</p>{md.toc}</nav>'
    write_page(item["url"], f'{item["title"]} | Neou So',
               item["description"] or f'{item["title"]}, a lesson by Neou So.', content,
               sidebar, MATH_HEAD if "arithmatex" in body else "")


def build():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    for name in STATIC:
        source = ROOT / name
        (shutil.copytree if source.is_dir() else shutil.copy2)(source, OUT / name)
    with (OUT / "portfolio.css").open("a", encoding="utf-8") as css:
        css.write(HtmlFormatter(style="github-dark").get_style_defs(".highlight"))

    courses = load_lessons()
    for course, items in courses:
        written = [i for i in items if "body" in i]
        for n, item in enumerate(written):
            write_lesson(item, course, written[n - 1] if n else None,
                         written[n + 1] if n + 1 < len(written) else None)

    every = [i for _, items in courses for i in items]
    if every:
        listing = '<p class="lead">Notes, slides, and notebooks you can read or download.</p>' + "".join(
            (f"<h2>{escape(course)}</h2>" if course else "") + lesson_rows(items) for course, items in courses)
        dated = sorted((i for i in every if i["date"]), key=lambda i: i["date"], reverse=True)
        latest = ('<div class="section-title"><h2>Latest lessons</h2><a href="lessons/">All lessons</a></div>'
                  + lesson_rows((dated or every)[:3]))
    else:
        listing = ('<p class="lead">The first lessons are on their way. Until then, '
                   '<a href="{{root}}projects/">browse my projects</a>.</p>')
        latest = ""

    for name, url in [("home", ""), ("projects", "projects/"), ("lessons", "lessons/"), ("contact", "contact/")]:
        html = read(PAGES / f"{name}.html")
        info = dict(re.findall(r"<!-- (title|description): (.*?) -->\n?", html))
        html = re.sub(r"<!-- (title|description): .*? -->\n?", "", html)
        write_page(url, info["title"], info["description"],
                   fill(html, {"lessons": listing, "latest_lessons": latest}))

    locations = "".join(f"  <url><loc>{SITE_URL}{quote(u)}</loc></url>\n" for u in URLS)
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{locations}</urlset>\n', encoding="utf-8")
    print(f"Built {len(URLS)} pages, {len(every)} lessons, into {OUT.name}/")


URLS = []
VERSION = f"{zlib.crc32((read(ROOT / 'portfolio.css') + read(ROOT / 'script.js')).encode()):x}"

if __name__ == "__main__":
    build()
    if "--serve" in sys.argv:
        from functools import partial
        from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
        print("Preview: http://localhost:8000  (Ctrl+C to stop)")
        ThreadingHTTPServer(("127.0.0.1", 8000), partial(SimpleHTTPRequestHandler, directory=OUT)).serve_forever()
