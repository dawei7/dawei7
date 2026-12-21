"""Build static, indexable HTML from the approved English PDF bookmarks."""
from html import escape as h
from pathlib import Path
import json
import re
import sys

out = Path(sys.argv[1])
origin = "https://euler.dawei7.com"
root = "/workbooks/"
levels = {"A": "Middle school", "B": "High school", "C": "University"}
books = json.loads(Path("workbooks.json").read_text(encoding="utf8"))
pdfs = {name: sha for file in ("first-workbooks.sha256", "showcase-pdfs.sha256")
        for sha, name in (s.split() for s in Path(file).read_text().splitlines())}
courses = {}
urls = {"/", "/algebra-1/"}
permission = "David Schmid gives you permission to download and read these English first workbooks outside the Professor Euler app for your own non-commercial study, free of charge. This permission supplements the app-only clause in the PDFs. All other terms in the workbooks still apply. No permission to redistribute or sell these files is granted."
app = """<aside class="inapp"><div><strong>Continue in Professor Euler</strong>
<p>Use the app for more translations, the full course library, handwriting on Math Canvas and AI grading.
Available languages vary by workbook. Your AI provider may charge fees.</p></div>
<a href="/#app" class="button">Get the app ↗</a></aside>"""


def page(path, title, description, main, script=""):
    if path in urls:
        raise ValueError(path)
    urls.add(path)
    folder = out / path.strip("/")
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "index.html").write_text(f"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{h(title)} | Math Notes - Professor Euler</title>
<meta name="description" content="{h(description)}">
<link rel="canonical" href="{origin}{path}">
<meta property="og:type" content="website">
<meta property="og:url" content="{origin}{path}">
<meta property="og:title" content="{h(title)} | Math Notes - Professor Euler">
<meta property="og:image" content="{origin}/professor-euler.jpg?v=notes-1">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Math Notes - Professor Euler. Learn mathematics by doing mathematics. A smiling Leonhard Euler in a folded cap and blue coat.">
<meta name="twitter:card" content="summary_large_image">
<link rel="apple-touch-icon" href="/apple-touch-icon.png?v=notes-1">
<link rel="icon" href="/favicon.ico?v=notes-1">
<link rel="stylesheet" href="/style.css?v=desk-1">
<link rel="stylesheet" href="{root}library.css?v=1"></head>
<body><div class="wrap">
<header class="site"><a class="brand" href="/"><img src="/logo.png?v=notes-1" alt="" width="60" height="60">
<span>Math Notes - <strong>Professor Euler</strong></span></a>
<nav aria-label="Main"><a href="{root}">Free workbooks</a><a href="/algebra-1/">Algebra 1</a><a href="/#app">Get the app ↗</a></nav></header>
<main>{main}</main>
<footer class="site"><span>© David Schmid · Professor Euler</span>
<span><a href="/privacy.html">Privacy</a> · <a href="/terms.html">Terms</a></span></footer>
</div>{script}</body></html>""", encoding="utf8")


def slug(title):
    return re.sub("[^a-z0-9]+", "-", title.lower()).strip("-")


def pdf(b, phone=False):
    name = b["id"] + ("-phone" if phone else "") + ".pdf"
    if b["id"].startswith("ALG1-"):
        return "/algebra-1/files/" + name + "?v=free-3"
    return root + "files/" + name + "?v=" + pdfs[name][:12]


def rights(b):
    if b["id"].startswith("ALG1-"):
        return '<p class="rights">Algebra 1 has <a href="/algebra-1/#reuse">separate sharing terms</a>. Keep it free of charge. <a href="/algebra-1/#workbooks">See every available language</a>.</p>'
    return f'<p class="rights">{permission}</p>'


def downloads(b):
    return '<div class="downloads">' + "".join(
        f'<a download href="{pdf(b, i)}" class="button{suffix}">{label} PDF <small>{b["sizes"][i]/1e6:.1f} MB ↓</small></a>'
        for i, (label, suffix) in enumerate((("Tablet", ""), ("Phone", "-quiet")))) + "</div>"


def course_path(b):
    return root + slug(b["course"].split(" (")[0].split(":")[0]) + "/"


def topic_path(b, t):
    return course_path(b) + t[0].split(".", 1)[1].replace(".", "-") + "-" + slug(t[1])[:54].rstrip("-") + "/"


def reader(b, t, adjacent):
    code, title, tablet, phone = t
    course = h(b["course"])
    n = b["id"].split("-WB")[1]
    crumbs = f'<a href="{root}">Workbooks</a> / <a href="{course_path(b)}#book-{n}">{course}</a> / {code.split(".", 1)[1]}'
    jumps = "".join(f'<a href="{pdf(b)}#page={tablet[i]}" data-jump="{i}">{name}</a>'
                    for i, name in enumerate(("Lesson", "Worked examples", "Exercises")))
    links = "".join(f'<a href="{topic_path(b, other)}">{label}</a>' if other else "<span></span>"
                    for other, label in zip(adjacent, ("← Previous lesson", "Next lesson →")))
    body = f"""<article class="lesson"><p class="crumb">{crumbs}</p><h1>{h(title)}</h1>
    <div class="reader">
    <div id="viewer" data-tablet="{pdf(b)}" data-phone="{pdf(b, True)}" data-pages="{json.dumps([tablet,phone])}">
      <div class="jumps">{jumps}</div>
      <div class="pager" hidden><button id="back" aria-label="Previous page">←</button>
      <span role="status"></span><button id="next" aria-label="Next page">→</button></div>
      <div id="paper"></div>
      <button id="continue" hidden>Next page →</button>
      <p id="fallback">Read the lesson on pages {tablet[0]}–{tablet[-1]} of the <a href="{pdf(b)}#page={tablet[0]}">tablet PDF</a>
      or pages {phone[0]}–{phone[-1]} of the <a href="{pdf(b, True)}#page={phone[0]}">phone PDF</a>.</p>
      <div class="adjacent">{links}</div>
    </div>
    <aside class="side"><p class="label">Workbook {n} · English</p><h2>{h(b["title"])}</h2>
      <p>Download the full workbook with solutions.</p>{downloads(b)}{rights(b)}
      {app}</aside>
    </div></article>"""
    page(topic_path(b, t), title + " | " + b["course"],
         f'Study {title} in {b["course"]}. Read the free lesson, follow worked examples and try the exercises. Download Workbook {n} with solutions.',
         body, '<script type="module" src="/workbooks/reader.js?v=1"></script>')


def volume(b):
    n = b["id"].split("-WB")[1]
    rows = []
    topics = b["topics"]
    for i, t in enumerate(topics):
        reader(b, t, (topics[i-1] if i else None, topics[i+1] if i+1 < len(topics) else None))
        rows.append(f'<li><a href="{topic_path(b,t)}"><span>{t[0].split(".",1)[1]}</span>{h(t[1])}</a></li>')
    return f"""<section id="book-{n}" class="volume"><div>
    <p class="label">Workbook {n} · English · {len(rows)} lessons</p>
    <h2>{h(b["title"])}</h2><p>Free PDF with worked examples, exercises and solutions.</p>
    {downloads(b)}{rights(b)}</div><div><h3>Read a lesson</h3><ol>{"".join(rows)}</ol></div></section>"""


def course(group):
    b = group[0]
    name = b["course"]
    level = levels[b["level"]]
    count = sum(len(x["topics"]) for x in group)
    intro = '<a href="/algebra-1/">Explore the multilingual Algebra 1 showcase ↗</a>' if len(group)>1 else ""
    body = f"""<div class="intro"><a class="crumb" href="{root}">← All workbooks</a>
    <h1>{h(name)}</h1><p>{level} · {count} lessons in English</p>{intro}</div>{app}"""
    page(course_path(b), "Free " + name + " workbook" + ("s" if len(group)>1 else ""),
         f'Download {name} in English for phone or tablet. Explore {count} lessons with worked examples, exercises and solutions.',
         body + "".join(map(volume, group)))
    return f"""<a href="{course_path(b)}" class="book"><span class="label">{count} lessons · {len(group)} {'books' if len(group)>1 else 'book'}</span>
    <h3>{h(name)}</h3><p>{h(b["title"]) if len(group)==1 else "From linear equations to quadratics and radicals"}</p>
    <span class="browse">Lessons &amp; PDFs →</span></a>"""

files = set()
for b in books:
    key = b["id"]
    if not (re.fullmatch(r"[A-Z0-9]+-WB1", key) or re.fullmatch(r"ALG1-WB[2-4]", key)):
        raise ValueError(key)
    courses.setdefault(b["course"], []).append(b)
    for suffix in (".pdf", "-phone.pdf"):
        name = key + suffix
        if name not in pdfs or name in files:
            raise ValueError(name)
        files.add(name)
if files != {name for name in pdfs if not name.startswith("ALG1-") or re.fullmatch(r"ALG1-WB[1-4](-phone)?\.pdf", name)}:
    raise ValueError("Unexpected PDFs")
cards = ""
for key, level in levels.items():
    groups = [g for g in courses.values() if g[0]["level"] == key]
    cards += f'<section class="shelf" id="{slug(level)}"><h2>{level} <small>{len(groups)} courses</small></h2><div class="books">{"".join(map(course, groups))}</div></section>'
topics = [[t[1], b["course"], topic_path(b, t)] for b in books for t in b["topics"]]
(out / "workbooks/topics.json").write_text(json.dumps(topics, ensure_ascii=False), encoding="utf8")
index = f"""<div class="intro landing"><div><p class="label">{len(courses)} courses · {len(topics)} lessons · English</p>
<h1>Free math workbooks</h1>
<p>Choose a course and download its first workbook for phone or tablet, or start with a single lesson. All four <a href="/algebra-1/">Algebra 1 workbooks</a> are free in multiple languages.</p></div>
<div><form hidden role="search"><label for="query">Find a course or lesson</label>
<input id="query" type="search" placeholder="Try fractions or linear algebra" autocomplete="off"></form>
<div class="levels"><a href="#middle-school">Middle school</a><a href="#high-school">High school</a><a href="#university">University</a></div></div></div>
{app}<section id="results" hidden><h2 aria-live="polite"></h2><ol></ol></section><div id="catalog">{cards}</div>"""
page(root, "Free math workbooks with solutions", "Find free English math lessons and workbook PDFs for phone and tablet, from Grade 6 and Algebra 1 to university calculus and linear algebra.", index,
     '<script src="/workbooks/search.js?v=1" defer></script>')
(out / "sitemap.xml").write_text('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
    "".join(f"<url><loc>{origin}{url}</loc></url>\n" for url in sorted(urls)) + "</urlset>", encoding="utf8")
(out / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {origin}/sitemap.xml\n", encoding="utf8")
