"""Build the public course directory and contents pages from the signed headings export."""

import json
from html import escape as h
from pathlib import Path

base = "/curriculum/"
data = json.loads(Path("curriculum-map.json").read_bytes())
courses = {c["code"]: c for c in data["courses"]}
levels = {"A": "Middle school", "B": "High school", "C": "Bachelor’s", "D": "Master’s"}
colors = dict(
    arithmetic="8d6e2f",
    algebra="3d7bf5",
    analysis="e5484d",
    geometry="13a89e",
    discrete="f08a24",
    logic="9b59d0",
    stochastics="d6409f",
    applied="4f9a2a",
    general="6b7a8f",
)


def link(c):
    return base + c["code"].lower() + "/"


def relations(group):
    return "".join(f'<a href="{link(c)}">{h(c["title"])}</a>' for c in group)


def offer(code):
    c = courses[code]
    count = len(c["books"])
    return f'<a class="contents-link" href="{link(c)}">Full course contents · {count} workbooks →</a>'


def generate(out, page, public, topic_path, course_path):
    short = []
    directory = ""
    app = '<aside class="inapp"><div><strong>Work through the course in the app</strong><p>Write solutions on Math Canvas, compare your steps with the worked examples and ask AI to check your reasoning. Your AI provider may charge fees.</p></div><a class="button" href="/#app">Get the app ↗</a></aside>'
    for c in courses.values():
        code = c["code"]
        books = c["books"]
        topics = sum(len(u["topics"]) for u in c["units"])
        field = c["fields"][0]
        current = sum(w["status"] == "available" for w in books)
        short.append(
            dict((k, v) for k, v in c.items() if k not in ("units", "books"))
            | dict(
                count=len(books),
                available=current,
                topics=topics,
                href=link(c),
                free=course_path(public[books[0]["id"]])
                if books[0]["id"] in public
                else None,
            )
        )
        name = h(c["title"])
        units = {u["id"]: u for u in c["units"]}
        parents = relations(courses[p] for p in c["requires"])
        children = relations(b for b in courses.values() if code in b["requires"])
        links = ""
        for label, items in [("Builds on", parents), ("Leads to", children)]:
            if items:
                links += (
                    f'<div class="course-links"><strong>{label}</strong>{items}</div>'
                )
        body = f"""<div class="intro course-title">
        <a class="crumb" href="{base}?course={code}">← Show on the curriculum map</a>
        <h1>{name}</h1><p>{levels[c["level"]]} · {len(books)} workbooks · {len(units)} units · {topics} topics</p>
        <div class="course-links"><b>Difficulty {c["difficulty"]}/99</b> <span>{h(field.title())} · {"Proof-based" if c["defaultMode"] == "theory" else "Methods and applications"}</span></div>{links}</div>
        <div class="contents-head"><h2>Course contents</h2><button hidden id="expand">Expand all units</button></div>"""
        for w in books:
            book = public.get(w["id"])
            available = w["status"] == "available"
            label = "Free online" if book else "In the app" if available else "Planned"
            kind = "free" if book else "installed" if available else "planned"
            action = (
                f'<a class="button" href="{course_path(book)}#book-{w["n"]}">Read free · {len(book["languages"])} languages →</a>'
                if book
                else '<a href="/#app">Get the app ↗</a>'
                if available
                else ""
            )
            body += f"""<section class="outline" id="book-{w["n"]}"><div class="volume-head"><div>
            <p class="label">Workbook {w["n"]} <span class="access {kind}">{label}</span></p>
            <h2>{h(w["title"])}</h2></div>{action}</div>"""
            free = {t[0]: topic_path(book, t) for t in book["topics"]} if book else {}
            for uid in w["units"]:
                u = units[uid]
                body += f"""<details class="unit"><summary><span class="unit-num">Unit {u["n"]}</span><b>{h(u["title"])}</b><span>{len(u["topics"])} topics</span></summary><ol>"""
                for tid, title in u["topics"]:
                    number = tid.partition(".")[2]
                    row = f"<span>{h(number)}</span><bdi>{h(title)}</bdi>"
                    if tid in free:
                        row = f'<a href="{free[tid]}">{row}</a>'
                    else:
                        row = f"<div>{row}</div>"
                    body += "<li>" + row + "</li>"
                body += "</ol></details>"
            body += "</section>"
            if w["n"] == 1 and current:
                body += app
        if not current:
            body += '<p class="rights">This course is planned. Its contents may change before publication.</p>'
        page(
            link(c),
            c["title"] + " · Course contents",
            f"Explore the curriculum for {c['title']}, including {len(books)} workbooks and {topics} topics. See prerequisites, follow-on courses and availability.",
            body,
            ["en"],
            '<script defer src="/curriculum/contents.js?v=1"></script>',
        )
    for level, title in levels.items():
        items = "".join(
            f'<a href="{c["href"]}"><span style="background:#{colors[c["fields"][0]]}"></span><b>{h(c["title"])}</b><small>{str(c["count"]) + " workbooks" if c["available"] else "Planned"}</small></a>'
            for c in short
            if c["level"] == level
        )
        directory += f'<details class="unit"><summary><b>{title}</b></summary><div class="directory">{items}</div></details>'
    payload = dict(levels=levels, tracks=data["tracks"], courses=short, colors=colors)
    body = (
        Path("map.html")
        .read_text("utf8")
        .replace("@@course-count@@", str(len(short)))
        .replace("@@book-count@@", str(sum(c["count"] for c in short)))
        .replace("@@directory@@", directory)
        .replace(
            "@@data@@", json.dumps(payload, ensure_ascii=False).replace("<", r"\u003c")
        )
    )
    page(
        base,
        "Interactive mathematics curriculum map",
        f"Explore {len(short)} math courses from middle school to master’s level. Trace prerequisites, plan a study path and browse every workbook’s contents.",
        body,
        ["en"],
        '<script defer src="/curriculum/map.js?v=1"></script>',
    )
