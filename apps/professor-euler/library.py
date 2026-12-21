"""Build static, indexable HTML from the verified PDF editions and their lesson outlines."""

from html import escape as h
from pathlib import Path
import json
import re
import sys
import contents
import localize as ui

out = Path(sys.argv[1])
origin = "https://euler.dawei7.com"
base = "/workbooks/"
names = {
    "en": "English",
    "de": "Deutsch",
    "ar": "العربية",
    "es": "Español",
    "fa": "فارسی",
    "fr": "Français",
    "pt-BR": "Português (Brasil)",
    "tr": "Türkçe",
    "nl": "Nederlands",
    "he": "עברית",
    "hi": "हिन्दी",
    "id": "Bahasa Indonesia",
    "it": "Italiano",
    "ja": "日本語",
    "ko": "한국어",
    "pl": "Polski",
    "ru": "Русский",
    "th": "ไทย",
    "uk": "Українська",
    "vi": "Tiếng Việt",
    "zh-Hans": "简体中文",
    "zh-Hant": "繁體中文",
}
levels = {"A": "Middle school", "B": "High school", "C": "University"}
books = json.loads(Path("workbooks.json").read_text(encoding="utf8"))
pdfs = {
    name: sha
    for file in ("first-workbooks.sha256", "showcase-pdfs.sha256")
    for sha, name in (s.split() for s in Path(file).read_text().splitlines())
}

urls = {"/", "/algebra-1/"}
permission = "David Schmid gives you permission to download and read these first workbooks in all included languages outside the Professor Euler app for your own non-commercial study, free of charge. This permission supplements the app-only clause in the PDFs. All other terms in the workbooks still apply. No permission to redistribute or sell these files is granted."
app = """<aside class="inapp"><div><strong>Continue in Professor Euler</strong>
<p>Get complete courses, write on Math Canvas and check your work with AI grading in the app.
Available languages vary by workbook. Your AI provider may charge fees.</p></div>
<a href="/#app" class="button">Get the app ↗</a></aside>"""


def prefix(lang):
    return base if lang == "en" else base + lang + "/"


def alternatives(path, languages):
    if not path.startswith(base):
        tail = path.removeprefix(ui.path(locale))
        return {lang: ui.path(lang) + tail for lang in names}
    relative = path.removeprefix(root)
    return {lang: prefix(lang) + relative for lang in names if lang in languages}


def picker(path, languages):
    return ui.switch(alternatives(path, languages), names, locale)


def tr(key, english):
    return ui.labels[locale][key] if locale != "en" else english


def number(count, key, english):
    return (
        str(count) + " " + english
        if locale == "en"
        else tr(key, english) + " · " + str(count)
    )


def page(path, title, description, main, languages, script=""):
    home = ui.path(locale)
    map_page = path.startswith(home + "curriculum/")
    routes = alternatives(path, languages)
    nav = ui.switch(routes, names, locale) if not path.startswith(base) else ""
    direction = "rtl" if locale in ui.rtl else "ltr"
    alg = (
        contents.course_name(contents.course_index["ALG1"])
        if map_page
        else h(next(b["course"] for b in editions[locale] if b["id"] == "ALG1-WB1"))
    )
    if locale != "en":
        if map_page:
            title = (
                tr("map_title", "")
                if path == home + "curriculum/"
                else title.split(" · Course contents")[0]
                + " · "
                + tr("reader_contents", "")
            )
            description = (
                title
                + " · "
                + tr("course_requires", "")
                + " · "
                + tr("course_leads", "")
                + " · "
                + tr("workbooks", "")
            )
        elif path.startswith(base):
            description = tr("intro", "")
            if path == root:
                title = tr("free", "")
            elif title.startswith("Free "):
                title = title[5:].split(" workbook")[0] + " · " + tr("free", "")
    data = {
        k: v
        for k, v in ui.labels.get(locale, {}).items()
        if k not in ("home", "cta", "intro", "conditions")
        and (
            map_page or k in ("find", "scope_show_page", "view_courses", "library_open")
        )
    }
    strings = json.dumps(data, ensure_ascii=False).replace("<", r"\u003c")
    stylesheet = (
        '<link rel="stylesheet" href="/curriculum/map.css?v=1">' if map_page else ""
    )
    alternates = ui.head(routes, path in ("/workbooks/", "/curriculum/"))
    if locale != "en":
        title += " · " + names[locale]
    if path in urls:
        raise ValueError(path)
    urls.add(path)
    folder = out / path.strip("/")
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "index.html").write_text(
        f"""<!doctype html>
<html lang="{locale}" dir="{direction}"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{h(title)} | Math Notes - Professor Euler</title>
<meta name="description" content="{h(description)}">
<link rel="canonical" href="{origin}{path}">
{alternates}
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
<link rel="stylesheet" href="{base}library.css?v=2">{stylesheet}</head>
<body><script type="application/json" id="words">{strings}</script><div class="wrap">
<header class="site"><a class="brand" href="{home}" dir="ltr"><img src="/logo.png?v=notes-1" alt="" width="60" height="60">
<span>Math Notes - <strong>Professor Euler</strong></span></a>
<nav aria-label="Main"><a href="{root}">{tr("free", "Free workbooks")}</a><a href="{home}curriculum/">{tr("map_title", "Curriculum map")}</a><a href="{home}algebra-1/">{alg}</a><a href="{home}#app">{tr("app", "Get the app")} ↗</a>{nav}</nav></header>
<main>{main}</main>
<footer class="site"><span>© David Schmid · Professor Euler</span>
<span lang="en" dir="ltr"><a href="/privacy.html">Privacy</a> · <a href="/terms.html">Terms</a>{" · English" if locale != "en" else ""}</span></footer>
</div><script src="/workbooks/languages.js?v=2" defer></script>{script}</body></html>""",
        encoding="utf8",
    )


def slug(title):
    return re.sub("[^a-z0-9]+", "-", title.lower()).strip("-")


def pdf(b, phone=False):
    name = b["id"] + suffix + ("-phone" if phone else "") + ".pdf"
    if b["id"].startswith("ALG1-"):
        return "/algebra-1/files/" + name + "?v=free-4"
    return base + "files/" + name + "?v=" + pdfs[name][:12]


def rights(b):
    if locale != "en":
        if b["id"].startswith("ALG1-"):
            return '<p class="rights" lang="en" dir="ltr"><a href="/algebra-1/?lang=en#reuse">Algebra 1 · Do not charge for these materials ↗</a></p>'
        return f'<details class="rights"><summary>{tr("conditions", "")}</summary><p lang="en" dir="ltr">{permission}</p></details>'
    if b["id"].startswith("ALG1-"):
        return '<p class="rights">Algebra 1 has <a href="/algebra-1/#reuse">separate sharing terms</a>. Keep it free of charge. <a href="/algebra-1/#workbooks">See every available language</a>.</p>'
    return f'<p class="rights">{permission}</p>'


def downloads(b):
    return (
        '<div class="downloads">'
        + "".join(
            f'<a download href="{pdf(b, i)}" class="button{suffix}">{tr("workbook_pages_phone" if i else "workbook_pages_tablet", label)} PDF <small>{b["sizes"][i] / 1e6:.1f} MB ↓</small></a>'
            for i, (label, suffix) in enumerate((("Tablet", ""), ("Phone", "-quiet")))
        )
        + "</div>"
    )


def course_path(b):
    return root + slug(b["original"]["course"].split(" (")[0].split(":")[0]) + "/"


def topic_path(b, t):
    return (
        course_path(b)
        + t[0].split(".", 1)[1].replace(".", "-")
        + "-"
        + slug(b["slugs"][t[0]])[:54].rstrip("-")
        + "/"
    )


def reader(b, t, adjacent):
    code, title, tablet, phone = t
    course = h(b["course"])
    n = b["id"].split("-WB")[1]
    crumbs = f'<a href="{root}">{tr("workbooks", "Workbooks")}</a> / <a href="{course_path(b)}#book-{n}"><bdi lang="{locale}">{course}</bdi></a> / {code.split(".", 1)[1]}'
    jumps = "".join(
        f'<a href="{pdf(b)}#page={tablet[i]}" data-jump="{i}">{name}</a>'
        for i, name in enumerate(
            (
                tr("markdown_read", "Lesson"),
                tr("desk_examples", "Worked examples"),
                tr("contents_label_exercises", "Exercises"),
            )
        )
    )
    links = "".join(
        f'<a href="{topic_path(b, other)}">{label}</a>' if other else "<span></span>"
        for other, label in zip(
            adjacent,
            (
                "← " + tr("reader_previous", "Previous lesson"),
                tr("reader_next", "Next lesson") + " →",
            ),
        )
    )
    body = f"""<article class="lesson"><div class="reader-head"><p class="crumb">{crumbs}</p>{picker(topic_path(b, t), b["languages"])}</div><h1 lang="{locale}" dir="auto">{h(title)}</h1>
    <div class="reader">
    <div id="viewer" data-tablet="{pdf(b)}" data-phone="{pdf(b, True)}" data-pages="{json.dumps([tablet, phone])}">
      <div class="jumps">{jumps}</div>
      <div class="pager" hidden><button id="back" aria-label="{tr("reader_previous", "Previous page")}">←</button>
      <span role="status"></span><button id="next" aria-label="{tr("reader_next", "Next page")}">→</button></div>
      <div id="paper"></div>
      <button id="continue" hidden>{tr("reader_next", "Next page")} →</button>
      <p id="fallback"><a href="{pdf(b)}#page={tablet[0]}">{tr("workbook_pages_tablet", "Tablet")} PDF · {tablet[0]}–{tablet[-1]}</a>
       · <a href="{pdf(b, True)}#page={phone[0]}">{tr("workbook_pages_phone", "Phone")} PDF · {phone[0]}–{phone[-1]}</a>.</p>
      <div class="adjacent">{links}</div>
    </div>
    <aside class="side"><p class="label">{tr("book", "Workbook")} {n} · {names[locale]}</p><h2 lang="{locale}" dir="auto">{h(b["title"])}</h2>
      <p>{tr("intro", "Download the full workbook with solutions.")}</p>{downloads(b)}{rights(b)}
      {contents.offer(b["id"].split("-WB")[0])}{app}</aside>
    </div></article>"""
    page(
        topic_path(b, t),
        title + " | " + b["course"],
        f"Study {title} in {b['course']}. Read the free lesson, follow worked examples and try the exercises. Download Workbook {n} with solutions.",
        body,
        b["languages"],
        '<script type="module" src="/workbooks/reader.js?v=2"></script>',
    )


def volume(b):
    n = b["id"].split("-WB")[1]
    rows = []
    topics = b["topics"]
    for i, t in enumerate(topics):
        reader(
            b,
            t,
            (
                topics[i - 1] if i else None,
                topics[i + 1] if i + 1 < len(topics) else None,
            ),
        )
        rows.append(
            f'<li><a href="{topic_path(b, t)}"><span>{t[0].split(".", 1)[1]}</span><bdi lang="{locale}">{h(t[1])}</bdi></a></li>'
        )
    return f"""<section id="book-{n}" class="volume"><div>
    <p class="label">{tr("book", "Workbook")} {n} · {names[locale]} · {number(len(rows), "lessons", "lessons")}</p>
    <h2 lang="{locale}" dir="auto">{h(b["title"])}</h2><p>{tr("intro", "Free PDF with worked examples, exercises and solutions.")}</p>
    {downloads(b)}{rights(b)}</div><div><h3>{tr("lessons", "Read a lesson")}</h3><ol>{"".join(rows)}</ol></div></section>"""


def course(group):
    b = group[0]
    name = b["course"]
    level = tr("level_" + b["level"].lower(), levels[b["level"]])
    count = sum(len(x["topics"]) for x in group)
    intro = (
        f'<a href="{ui.path(locale)}algebra-1/">{tr("interactive", "Explore the multilingual Algebra 1 showcase")} ↗</a>'
        if b["id"].startswith("ALG1-")
        else ""
    )
    body = f"""<div class="intro"><a class="crumb" href="{root}">← {tr("workbooks", "All workbooks")}</a>
    {picker(course_path(b), b["languages"])}<h1 lang="{locale}" dir="auto">{h(name)}</h1><p>{level} · {number(count, "lessons", "lessons")} · {names[locale]}</p><div class="course-nav">{contents.offer(b["id"].split("-WB")[0])}{intro}</div></div>{app}"""
    page(
        course_path(b),
        "Free " + name + " workbook" + ("s" if b["id"].startswith("ALG1-") else ""),
        f"Download {name} in {names[locale]} for phone or tablet. Explore {count} lessons with worked examples, exercises and solutions.",
        body + "".join(map(volume, group)),
        b["languages"],
    )
    return f"""<a href="{course_path(b)}" class="book"><span class="label">{number(count, "lessons", "lessons")} · {number(len(group), "workbooks", "books" if len(group) > 1 else "book")}</span>
    <h3 lang="{locale}" dir="auto">{h(name)}</h3><p lang="{locale}" dir="auto">{h(b["title"])}</p>
    <span class="browse">{tr("lessons", "Lessons")} &amp; PDF · {number(len(b["languages"]), "langs", "languages")} →</span></a>"""


editions = {}
files = set()
for book in books:
    key = book["id"]
    if not (re.fullmatch(r"[A-Z0-9]+-WB1", key) or re.fullmatch(r"ALG1-WB[2-4]", key)):
        raise ValueError(key)
    languages = ["en", *book["translations"]]
    slugs = {t[0]: t[1] for t in book["topics"]}
    for lang in languages:
        if lang not in names:
            raise ValueError(lang)
        edition = book if lang == "en" else book["translations"][lang]
        if list(slugs) != [t[0] for t in edition["topics"]]:
            raise ValueError((key, lang))
        for fmt in (".pdf", "-phone.pdf"):
            name = key + ("" if lang == "en" else "-" + lang) + fmt
            if name not in pdfs or name in files:
                raise ValueError(name)
            files.add(name)
        editions.setdefault(lang, []).append(
            dict(
                edition,
                id=key,
                level=book["level"],
                original=book,
                slugs=slugs,
                languages=languages,
            )
        )
if files != set(pdfs):
    raise ValueError("Unexpected PDFs")

ui.english(out, names)
english_app = app
for locale, volumes in editions.items():
    app = english_app if locale == "en" else ui.promo(locale)
    contents.base = ui.path(locale) + "curriculum/"
    contents.words = ui.labels.get(locale, {})
    root = prefix(locale)
    suffix = "" if locale == "en" else "-" + locale
    courses = {}
    for b in volumes:
        courses.setdefault(b["original"]["course"], []).append(b)
    cards = ""
    levels_nav = ""
    for key, level in levels.items():
        groups = [g for g in courses.values() if g[0]["level"] == key]
        if not groups:
            continue
        level_name = tr("level_" + key.lower(), level)
        levels_nav += f'<a href="#{slug(level)}">{level_name}</a>'
        cards += f'<section class="shelf" id="{slug(level)}"><h2>{level_name} <small>{number(len(groups), "view_courses", "course" if len(groups) == 1 else "courses")}</small></h2><div class="books">{"".join(map(course, groups))}</div></section>'
    topics = [
        [t[1], b["course"], topic_path(b, t)] for b in volumes for t in b["topics"]
    ]
    (out / root.strip("/") / "topics.json").write_text(
        json.dumps(topics, ensure_ascii=False), encoding="utf8"
    )
    intro = tr(
        "intro",
        'Choose a language to see the available courses. Read a lesson online or download the first workbook for phone or tablet. <a href="/algebra-1/">Algebra 1</a> starts in 22 languages.',
    )
    index = f"""<div class="intro landing"><div><p class="label">{number(len(courses), "view_courses", "course" if len(courses) == 1 else "courses")} · {number(len(topics), "lessons", "lessons")} · {names[locale]}</p>
    <h1>{tr("free", "Free math workbooks")}</h1>
    <p>{intro}</p></div>
    <div>{picker(root, editions)}<form hidden role="search"><label for="query">{tr("find", "Find a course or lesson")}</label>
    <input id="query" type="search" lang="{locale}" dir="auto" placeholder="{tr("find", "Search titles in " + names[locale])}" autocomplete="off"></form>
    <div class="levels">{levels_nav}<a href="{ui.path(locale)}curriculum/">{tr("map_title", "Curriculum map")} →</a></div></div></div>
    {app}<section id="results" hidden><h2 aria-live="polite"></h2><ol></ol></section><div id="catalog">{cards}</div>"""
    page(
        root,
        "Free math workbooks with solutions",
        f"Find free math lessons and workbook PDFs in {names[locale]} for phone and tablet. Explore {len(topics)} lessons with exercises and solutions.",
        index,
        editions,
        '<script src="/workbooks/search.js?v=3" defer></script>',
    )
    if locale != "en":
        ui.home(page, locale, volumes, root, names)
    contents.generate(
        locale, page, {b["id"]: b for b in volumes}, topic_path, course_path, app
    )
(out / "sitemap.xml").write_text(
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + "".join(f"<url><loc>{origin}{url}</loc></url>\n" for url in sorted(urls))
    + "</urlset>",
    encoding="utf8",
)
(out / "robots.txt").write_text(
    f"User-agent: *\nAllow: /\nSitemap: {origin}/sitemap.xml\n", encoding="utf8"
)
