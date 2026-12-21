"""Static navigation and home pages. UI vocabulary comes from Professor Euler's app and store listing."""

from html import escape as h
from pathlib import Path
import json
import re

labels = json.loads(Path("locales.json").read_bytes())
origin = "https://euler.dawei7.com"
rtl = {"ar", "fa", "he"}


def path(lang):
    return "/" if lang == "en" else "/" + lang + "/"


def links(routes):
    return "".join(
        f'<link rel="alternate" hreflang="{lang}" href="{origin}{url}">'
        for lang, url in routes.items()
    )


def switch(routes, names, lang):
    options = "".join(
        f'<option value="{url}" lang="{code}" dir="auto"{" selected" if code == lang else ""}>{names[code]}</option>'
        for code, url in routes.items()
    )
    text = labels.get(lang, {}).get("settings_language_title", "Language")
    fallback = " · ".join(
        f'<a lang="{code}" href="{url}">{names[code]}</a>'
        for code, url in routes.items()
    )
    return f'<div class="language"><label hidden><span>{text}</span><select>{options}</select></label><noscript><details><summary>{text}</summary>{fallback}</details></noscript></div>'


def head(routes, auto=False):
    return (
        links(routes)
        + '<link rel="stylesheet" href="/international.css?v=1">'
        + ('<script src="/workbooks/preference.js?v=1"></script>' if auto else "")
    )


def english(out, names):
    for name in ("", "algebra-1/"):
        template = Path("public", name, "index.html").read_text("utf8")
        routes = {lang: path(lang) + name for lang in names}
        template = template.replace("</head>", head(routes, True) + "</head>").replace(
            "</nav>", switch(routes, names, "en") + "</nav>", 1
        )
        template = template.replace(
            "</body>",
            '<script defer src="/workbooks/languages.js?v=2"></script></body>',
        )
        dest = out / name
        dest.mkdir(parents=True, exist_ok=True)
        (dest / "index.html").write_text(template, encoding="utf8")


def home(page, lang, books, root, names):
    t = labels[lang]
    prefix = path(lang)
    alg = [b for b in books if b["id"].startswith("ALG1-")]
    algebra = h(alg[0]["course"])
    lead, writing, study, ai, feedback, pricing = map(h, t["home"])
    # Keep the original collection illustrations, store link and current installer.
    en = Path("public/index.html").read_text("utf8")
    install = re.search(r'href="(https://euler.dawei7.com/desktop/[^"]+\.exe)"', en)[1]
    play = re.search(r'href="(https://play.google.com/[^"]+)"', en)[1]
    icons = re.findall(r'<svg class="collection-graph".*?</svg>', en, re.S)

    def card(i, href, title, kicker, desc, action):
        return f"""<a class="homepage-showcase{" library-jump" if i else ""}" href="{href}">
        <span class="homepage-showcase-copy"><span class="homepage-showcase-kicker">{kicker}</span>
        <strong>{title}</strong><span>{desc}</span></span>{icons[i]}<span class="homepage-showcase-action">{action} →</span></a>"""

    one = card(
        0,
        prefix + "algebra-1/",
        algebra,
        t["book"] + " 1 · " + "22 " + t["langs"],
        h(alg[0]["title"]),
        t["read"],
    )
    two = card(
        1,
        root,
        t["free"],
        t["level_a"] + " → " + t["level_c"],
        t["intro"],
        t["library_open"],
    )
    body = f"""<div class="free-collections">{one}{two}</div>
    <div class="hero" id="app"><div><p class="kicker">Math Notes · 18+</p><h1>Professor <span>Euler</span></h1>
    <p class="lede">{lead}</p><div class="actions"><a class="button" href="{play}">Google Play ↗</a>
    <a class="button-quiet" href="#windows">Windows ↓</a></div></div>
    <a class="preview" href="/algebra-workspace.png"><img src="/algebra-workspace.png" alt="Math Canvas · {algebra}" width="2560" height="1600" fetchpriority="high"><span>Math Canvas ↗</span></a></div>
    <section class="international"><h2>{t["map_title"]}</h2><p>{study}</p>
    <a class="button" href="{prefix}curriculum/">{t["view_courses"]} →</a></section>
    <section class="international"><h2>Math Canvas</h2><p>{writing}</p><h2>{ai}</h2><p>{feedback}</p><p class="note">{pricing}</p></section>
    <section class="international" id="windows"><h2>Windows 10 / 11 · 64-bit</h2>
    <p>{t["windows"]} · {install.split("/")[-1]}</p><a href="{install}" class="button">{t["app"]} ↓</a></section>
    <section class="international"><h2>Professor Euler · David Schmid</h2><p>Android 10+ · Windows · 22 {t["langs"]} · 18+</p>
    <p><a href="mailto:ai.professor.euler@gmail.com">ai.professor.euler@gmail.com</a> · <a href="https://discord.gg/Vpp8vscev5">Discord</a> · <a href="https://ko-fi.com/professor_euler">Ko-fi</a></p>
    <a href="/?lang=en" lang="en">English · Professor Euler</a></section>"""
    page(prefix, "Math Notes", lead, body, names)
    rows = ""
    for b in alg:
        n = b["id"].split("-WB")[1]
        rows += f"""<a class="book" href="{root}algebra-1/#book-{n}"><span class="label">{t["book"]} {n}</span>
        <h3>{h(b["title"])}</h3><p>{t["lessons"]} · {len(b["topics"])}</p><span class="browse">{t["read"]} · PDF →</span></a>"""
    body = f"""<section class="intro landing"><div><p class="label">{t["free"]} · 22 {t["langs"]}</p>
    <h1>{algebra}</h1><p>{t["intro"]}</p><div class="actions"><a class="button" href="{root}algebra-1/">{t["read"]} →</a><a href="{prefix}curriculum/alg1/">{t["reader_contents"]} →</a></div></div>
    <div class="experiment" dir="ltr"><label for="quadratic" dir="auto">{t["interactive"]} · <bdi dir="ltr" id="equation">y = x² − 4</bdi></label>
    <svg viewBox="0 0 440 220" aria-hidden="true"><defs><pattern id="grid" x="2" y="7" width="22" height="22" patternUnits="userSpaceOnUse"><path d="M22 0H0V22" fill="none" stroke="#c7dad7"/></pattern></defs>
    <rect width="440" height="220" fill="url(#grid)"/><path d="M4 95H436M222 3V217" stroke="#655"/><path d="M134 -257 Q222 447 310 -257" id="curve" transform="translate(0 88)" stroke="#00695c" stroke-width="4" fill="none"/><circle id="point" cx="222" cy="183" r="6" fill="#a54b29"/></svg>
    <input type="range" id="quadratic" min="-4" max="3" value="-4"></div></section>
    <section class="shelf" id="workbooks"><h2>{t["workbooks"]} · {names[lang]}</h2><div class="books">{rows}</div>
    <p class="rights" id="reuse"><a href="/algebra-1/?lang=en#reuse" lang="en">© David Schmid · Algebra 1 · Do not charge for these materials ↗</a></p></section>
    {promo(lang)}"""
    page(prefix + "algebra-1/", algebra, alg[0]["title"], body, names)


def promo(lang):
    t = labels[lang]
    return f'<aside class="inapp"><div><strong>Professor Euler</strong><p>{t["cta"]}</p></div><a class="button" href="{path(lang)}#app">{t["app"]} ↗</a></aside>'
