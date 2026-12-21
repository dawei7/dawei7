"""Build the public course directory and contents pages from the signed headings export."""

import json
from html import escape as h
from pathlib import Path

base = "/curriculum/"
data = json.loads(Path("curriculum-map.json").read_bytes())
course_index = {c["code"]: c for c in data["courses"]}
level_names = {
    "A": "Middle school",
    "B": "High school",
    "C": "Bachelor’s",
    "D": "Master’s",
}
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


words = {}


def t(k, en):
    return words.get(k, en)


def n(count, k, en):
    return t(k, en) + " · " + str(count) if words else str(count) + " " + en


def link(c):
    return base + c["code"].lower() + "/"


def course_name(c):
    # Keep published course names identical in every locale, even with browser translation.
    return f'<bdi lang="en" dir="ltr" translate="no">{h(c["title"])}</bdi>'


def relations(group):
    return "".join(f'<a href="{link(c)}">{course_name(c)}</a>' for c in group)


def offer(code):
    c = course_index[code]
    count = len(c["books"])
    return f'<a class="contents-link" href="{link(c)}">{t("reader_contents", "Full course contents")} · {n(count, "workbooks", "workbooks")} →</a>'


def generate(locale, page, public, topic_path, course_path, app):
    home = base.removesuffix("curriculum/")
    levels = {key: t("level_" + key.lower(), val) for key, val in level_names.items()}
    translated = data["headings"].get(locale, {})
    courses = course_index
    short = []
    directory = ""
    for c in courses.values():
        code = c["code"]
        books = c["books"]
        topics = sum(len(u["topics"]) for u in c["units"])
        field = c["fields"][0]
        current = sum(w["status"] == "available" for w in books)
        short.append(
            dict((k, v) for k, v in c.items() if k not in ("units", "books"))
            | dict(
                # Retain the translated term only for matching local-language searches.
                searchAlias=translated.get(code, ""),
                count=len(books),
                available=current,
                topics=topics,
                href=link(c),
                free=course_path(public[books[0]["id"]])
                if books[0]["id"] in public
                else None,
            )
        )
        name = course_name(c)
        units = {u["id"]: u for u in c["units"]}
        parents = relations(courses[p] for p in c["requires"])
        children = relations(b for b in courses.values() if code in b["requires"])
        links = ""
        for label, items in [
            (t("course_requires", "Builds on"), parents),
            (t("course_leads", "Leads to"), children),
        ]:
            if items:
                links += (
                    f'<div class="course-links"><strong>{label}</strong>{items}</div>'
                )
        body = f"""<div class="intro course-title">
        <a class="crumb" href="{base}?course={code}">← {t("show_on_map", "Show on the curriculum map")}</a>
        <h1>{name}</h1><p>{levels[c["level"]]} · {n(len(books), "workbooks", "workbooks")} · {n(len(units), "units", "units")} · {n(topics, "search_topics", "topics")}</p>{'<p class="note">' + words["english"] + "</p>" if words else ""}
        <div class="course-links"><b>{t("difficulty", "Difficulty")} {c["difficulty"]}/99</b> <span>{h(t("field_" + field, field.title()))}{" · " + t("proof", "Proof-based") if c["defaultMode"] == "theory" else ""}</span></div>{links}</div>
        <div class="contents-head"><h2>{t("reader_contents", "Course contents")}</h2><button hidden id="expand">{t("expand", "Expand all units")}</button></div>"""
        for w in books:
            book = public.get(w["id"])
            available = w["status"] == "available"
            label = (
                t("read", "Free online")
                if book
                else t("status_available", "In the app")
                if available
                else t("status_planned", "Planned")
            )
            kind = "free" if book else "installed" if available else "planned"
            action = (
                f'<a class="button" href="{course_path(book)}#book-{w["n"]}">{t("read", "Read free")} · {n(len(book["languages"]), "langs", "languages")} →</a>'
                if book
                else f'<a href="{home}#app">{t("app", "Get the app")} ↗</a>'
                if available
                else ""
            )
            body += f"""<section class="outline" id="book-{w["n"]}"><div class="volume-head"><div>
            <p class="label">{t("book", "Workbook")} {w["n"]} <span class="access {kind}">{label}</span></p>
            <h2>{h(translated.get(w["id"], w["title"]))}</h2></div>{action}</div>"""
            free = {t[0]: topic_path(book, t) for t in book["topics"]} if book else {}
            for uid in w["units"]:
                u = units[uid]
                body += f"""<details class="unit"><summary><span class="unit-num">{t("unit", "Unit")} {u["n"]}</span><b>{h(translated.get(uid, u["title"]))}</b><span>{n(len(u["topics"]), "search_topics", "topics")}</span></summary><ol>"""
                for tid, title in u["topics"]:
                    number = tid.partition(".")[2]
                    row = f"<span>{h(number)}</span><bdi>{h(translated.get(tid, title))}</bdi>"
                    if tid in free:
                        row = f'<a href="{free[tid]}">{row}</a>'
                    else:
                        row = f"<div>{row}</div>"
                    body += "<li>" + row + "</li>"
                body += "</ol></details>"
            body += "</section>"
            if w["n"] == 1 and current:
                body += app
        if not current and not words:
            body += '<p class="rights">This course is planned. Its contents may change before publication.</p>'
        page(
            link(c),
            c["title"] + " · Course contents",
            f"Explore the curriculum for {c['title']}, including {len(books)} workbooks and {topics} topics. See prerequisites, follow-on courses and availability.",
            body,
            ["en"],
            '<script defer src="/curriculum/contents.js?v=2"></script>',
        )
    for level, title in levels.items():
        items = "".join(
            f'<a href="{c["href"]}"><span style="background:#{colors[c["fields"][0]]}"></span><b>{course_name(c)}</b><small>{n(c["count"], "workbooks", "workbooks") if c["available"] else t("status_planned", "Planned")}</small></a>'
            for c in short
            if c["level"] == level
        )
        directory += f'<details class="unit"><summary><b>{title}</b></summary><div class="directory">{items}</div></details>'
    payload = dict(levels=levels, tracks=data["tracks"], courses=short, colors=colors)
    template = Path("map.html").read_text("utf8")
    if words:
        for label, key in {
            "Curriculum map": "map_title",
            "Browse all courses": "view_courses",
            "Map view": "map_title",
            "Find a course": "search",
            "Search all @@course-count@@ courses": "search",
            ">Field": ">courses_all_fields",
            ">Study track": ">path_tab_tracks",
            "All tracks": "reader_all",
            "Focus tree": "map_tree",
            "Expand map": "map_full_screen",
            "Course map. Select a course to see its prerequisites and contents.": "map_title",
            "Zoom out": "map_zoom_out",
            "Reset zoom": "costs_reset_confirm",
            "Zoom in": "map_zoom_in",
            "Course information": "map_details",
            "Prerequisites": "course_requires",
            "Leads to": "course_leads",
            "Proof-based": "proof",
            "Difficulty": "difficulty",
            "Faded cards are planned or outside the selected path.": "english",
            "All levels": "courses_all_levels",
            "Course directory": "view_courses",
            "Choose a course below to see its contents. Enable JavaScript to use the interactive map.": "pick_course",
        }.items():
            template = template.replace(
                label, (">" if key.startswith(">") else "") + h(words[key.lstrip(">")])
            )
        template = template.replace(
            "@@course-count@@ courses", words["view_courses"] + " · @@course-count@@"
        )
        template = template.replace(
            "Explore all @@book-count@@ workbooks, including planned courses. Each contents page shows which books you can read online or open in the app.",
            words["workbooks"] + " · @@book-count@@ · " + words["english"],
        )
    body = (
        template.replace("@@course-count@@", str(len(short)))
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
        '<script defer src="/curriculum/map.js?v=3"></script>',
    )
