(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const { courses, tracks, colors, levels } = JSON.parse($("map-data").textContent);
  const words = JSON.parse($("words").textContent);
  const txt = (k, en) => words[k] || en;
  const translated = Boolean(words.app);
  const by = new Map(courses.map((c) => [c.code, c]));
  const esc = (text) =>
    String(text)
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;");
  const courseName = (c) => '<bdi lang="en" dir="ltr" translate="no">' + esc(c.title) + "</bdi>";
  const lineColors = ["#3d7bf5", "#f08a24", "#9b59d0", "#13a89e", "#e5484d", "#c9a227", "#d6409f", "#2bb3e3"];
  const palette = ["2e9e5b", "138a8a", "2f6fd6", "7a45c8", "c2314f"];
  function tint(n) {
    const t = ((n - 1) / 98) * 4,
      i = Math.min(3, Math.floor(t));
    const channels = palette.map((hex) => hex.match(/../g).map((x) => parseInt(x, 16)));
    return (
      "rgb(" + channels[i].map((x, k) => Math.round(x + (t - i) * (channels[i + 1][k] - x))).join(",") + ")"
    );
  }
  const fieldNames = {
    arithmetic: "Arithmetic",
    algebra: "Algebra",
    analysis: "Analysis",
    geometry: "Geometry",
    discrete: "Discrete mathematics",
    logic: "Logic",
    stochastics: "Probability and statistics",
    applied: "Applied mathematics",
    general: "General mathematics",
  };
  for (const key of Object.keys(fieldNames)) fieldNames[key] = txt("field_" + key, fieldNames[key]);
  for (const c of courses) c.next = courses.filter((x) => x.requires.includes(c.code)).map((x) => x.code);
  function walk(code, dir) {
    const set = new Set();
    function visit(k) {
      for (const a of by.get(k)[dir])
        if (!set.has(a)) {
          set.add(a);
          visit(a);
        }
    }
    if (code) visit(code);
    return set;
  }
  const params = new URLSearchParams(location.search);
  let selected = by.has(params.get("course")) ? params.get("course") : "ALG1";
  let scope = by.get(selected).level,
    start = null,
    goals = [],
    focused = false,
    scale = 1;
  const graph = $("graph"),
    view = $("viewport"),
    world = $("world");
  let positions,
    visible = [],
    graphW = 0,
    graphH = 0;
  const scopes = {
    ...levels,
    all: txt("map_scope_whole", "All courses"),
    path: txt("path_default_name", "My path"),
  };
  for (const [key, label] of Object.entries(scopes)) {
    const b = document.createElement("button");
    b.textContent = label;
    b.dataset.scope = key;
    b.onclick = () => {
      scope = key;
      resetFilters();
      selected = null;
      redraw(true);
    };
    document.querySelector(".scopes").append(b);
  }
  $("field").add(new Option(txt("courses_all_fields", "All fields"), ""));
  for (const [key, label] of Object.entries(fieldNames)) $("field").add(new Option(label, key));
  for (const t of tracks) $("track").add(new Option(t.name, t.id));
  function resetFilters() {
    focused = false;
    $("field").value = "";
    $("track").value = "";
  }
  $("track").onchange = () => {
    focused = false;
    selected = null;
    $("field").value = "";
    if ($("track").value) scope = "all";
    redraw(true);
  };
  $("field").onchange = () => {
    focused = false;
    selected = null;
    $("track").value = "";
    if ($("field").value) scope = "all";
    redraw(true);
  };
  $("focus").onclick = () => {
    focused = !focused;
    if (focused) {
      scope = "all";
      $("track").value = "";
      $("field").value = "";
    }
    redraw(true);
  };
  function plan() {
    const preset = tracks.find((t) => t.id === $("track").value);
    const targets = preset ? preset.courses : scope === "path" ? goals : [];
    const known = walk(scope === "path" ? start : null, "requires");
    const needed = new Map(targets.map((k) => [k, new Set([k, ...walk(k, "requires")])]));
    const ends = targets.filter((k) => !targets.some((other) => other !== k && needed.get(other).has(k)));
    const through = new Map();
    ends.forEach((k, i) => {
      for (const code of needed.get(k))
        if (!known.has(code)) {
          if (!through.has(code)) through.set(code, []);
          through.get(code).push(i);
        }
    });
    if (start && scope === "path" && !through.has(start)) through.set(start, []);
    return { through, ends, active: !!targets.length };
  }
  // CourseTree and MapLayout.tiered: fill each level in catalog order,
  // center courses on their parents, then spread occupied slots in both directions.
  function place(rows, width) {
    const cols = Math.min(rows.length <= 7 ? 3 : 8, Math.max(2, Math.floor((width + 22) / 178)));
    const side = 18,
      gap = 22,
      node = Math.min(216, Math.max(126, (width - side * 2 + gap) / cols - gap));
    const step = 104,
      cell = node + gap;
    graphW = Math.ceil(2 * side + cols * cell - gap);
    const pos = new Map(),
      bands = [];
    let y = 12,
      layer = 0;
    const multi = new Set(rows.map((c) => c.level)).size > 1;
    for (const [level, label] of Object.entries(levels)) {
      const tiers = [],
        depth = new Map();
      for (const c of rows.filter((c) => c.level === level)) {
        let t = Math.max(0, ...c.requires.map((k) => (depth.get(k) ?? -1) + 1));
        while (tiers[t]?.length >= cols) t++;
        (tiers[t] ??= []).push(c);
        depth.set(c.code, t);
      }
      if (!tiers.length) continue;
      if (multi) {
        bands.push({ y, label });
        y += 38;
      }
      for (const tier of tiers) {
        const desired = tier
          .map((c) => {
            const parents = c.requires.filter((p) => pos.has(p)).map((p) => pos.get(p).slot);
            return {
              c,
              parents,
              want: parents.length
                ? parents.reduce((a, b) => a + b) / parents.length
                : Math.floor((cols - 1) / 2),
            };
          })
          .sort((a, b) => a.want - b.want);
        const slots = [];
        desired.forEach((p, i) => slots.push(Math.max(Math.round(p.want), i ? slots[i - 1] + 1 : 0)));
        for (let i = slots.length - 1; i >= 0; i--)
          slots[i] = Math.min(slots[i], i === slots.length - 1 ? cols - 1 : slots[i + 1] - 1);
        if (desired.length > 1 && desired.every((p) => !p.parents.length))
          desired.forEach((_, i) => (slots[i] = Math.floor((cols - desired.length) / 2) + i));
        desired.forEach(({ c }, i) =>
          pos.set(c.code, { x: side + slots[i] * cell, y, slot: slots[i], layer, w: node }),
        );
        y += step;
        layer++;
      }
    }
    graphH = y - 24;
    return { pos, bands, cols, cell, side };
  }
  function paths(layout, up, down, path) {
    const { pos, bands, cols, cell, side } = layout;
    const edges = [],
      inlet = new Map(),
      outlet = new Map();
    const lanes = Array.from({ length: cols + 1 }, () => []);
    for (const [k, end] of pos)
      for (const p of by.get(k).requires)
        if (pos.has(p)) {
          const a = pos.get(p),
            b = end;
          const e = { a, b, p, k, len: b.layer - a.layer };
          edges.push(e);
          for (const [key, map] of [
            [k, inlet],
            [p, outlet],
          ]) {
            if (!map.has(key)) map.set(key, []);
            map.get(key).push(e);
          }
        }
    // Route long connections through the least congested gap between columns.
    const overlaps = (a, b) => Math.max(a.a.layer, b.a.layer) < Math.min(a.b.layer, b.b.layer);
    for (const e of edges.sort((u, v) => u.len - v.len)) {
      const { a, b } = e;
      if (e.len === 1) continue;
      let cost = Infinity,
        choice = 0;
      lanes.forEach((tracks, g) => {
        const traffic = tracks.flat().filter((x) => overlaps(e, x)).length;
        const score =
          Math.abs(g - a.slot - 0.5) +
          Math.abs(g - b.slot - 0.5) +
          traffic * 0.45 +
          (bands.length && !g ? 0.7 : 0);
        if (score < cost) {
          choice = g;
          cost = score;
        }
      });
      const tracks = lanes[choice];
      let lane = tracks.find((x) => !x.some((t) => overlaps(e, t)));
      if (!lane) {
        lane = [];
        tracks.push(lane);
      }
      lane.push(e);
    }
    lanes.forEach((tracks, g) =>
      tracks.forEach((lane, i) => {
        for (const e of lane) e.via = side + cell * g - 11 + ((i + 1) / (tracks.length + 1) - 0.5) * 12;
      }),
    );
    for (const [m, dir] of [
      [inlet, "in"],
      [outlet, "out"],
    ])
      for (const es of m.values()) {
        const target = (e) => e.via ?? (dir === "in" ? e.a.x : e.b.x) + e.a.w / 2;
        es.sort((a, b) => target(a) - target(b)).forEach((e, i) => {
          e[dir] = (i + 1) / (es.length + 1) - 0.5;
          e[dir + "Turn"] = 12 + (16 * (i + 1)) / (es.length + 1);
        });
      }
    const strokes = [];
    for (const e of edges) {
      const { a, b, p, k } = e;
      const active =
        (up.has(p) && (up.has(k) || selected === k)) || (down.has(k) && (down.has(p) || selected === p));
      const lines = path.active
        ? (path.through.get(p) || []).filter((i) => path.through.get(k)?.includes(i))
        : [];
      const inks = lines.length
        ? lines.map((i) => lineColors[i % lineColors.length])
        : [active ? (up.has(p) ? "#086b60" : "#2f6fd6") : "#82958c"];
      inks.forEach((ink, i) => {
        const d = (i - (inks.length - 1) / 2) * Math.min(3, 12 / inks.length);
        const x = a.x + a.w * (0.5 + 0.6 * e.out) + d,
          y = a.y + 64;
        const X = b.x + b.w * (0.5 + 0.6 * e.in) + d,
          Y = b.y - 3;
        let seg = "M" + x + " " + y;
        if (e.via === undefined)
          seg += " C" + x + " " + (y + 23) + " " + X + " " + (Y - 23) + " " + X + " " + Y;
        else {
          const mid = e.via + d,
            lo = y + e.outTurn + d,
            hi = Y - e.inTurn + d;
          const s = Math.sign(mid - x),
            t = Math.sign(X - mid);
          seg +=
            " V" +
            (lo - 5) +
            " Q" +
            x +
            " " +
            lo +
            " " +
            (x + 5 * s) +
            " " +
            lo +
            " H" +
            (mid - 5 * s) +
            " Q" +
            mid +
            " " +
            lo +
            " " +
            mid +
            " " +
            (lo + 5) +
            " V" +
            (hi - 5) +
            " Q" +
            mid +
            " " +
            hi +
            " " +
            (mid + 5 * t) +
            " " +
            hi +
            " H" +
            (X - 5 * t) +
            " Q" +
            X +
            " " +
            hi +
            " " +
            X +
            " " +
            (hi + 5) +
            " V" +
            Y;
        }
        const bright = active || lines.length;
        strokes.push([
          bright,
          '<g stroke="' +
            ink +
            '" opacity="' +
            (bright ? 1 : selected ? 0.18 : 0.7) +
            '" fill="none" stroke-linecap="round" stroke-linejoin="round" stroke-width="' +
            (bright ? 2.4 : 1.35) +
            '"><path d="' +
            seg +
            '"/><path d="M' +
            (X - 3.2) +
            " " +
            (Y - 5) +
            ' l3.2 5 3.2 -5"/></g>',
        ]);
      });
    }
    return (
      '<svg aria-hidden="true" width="' +
      graphW +
      '" height="' +
      graphH +
      '">' +
      strokes
        .sort((a, b) => a[0] - b[0])
        .map((x) => x[1])
        .join("") +
      "</svg>"
    );
  }
  function redraw(reveal = false) {
    const path = plan(),
      up = walk(selected, "requires"),
      down = walk(selected, "next");
    visible = courses.filter((c) => {
      if (focused) return c.code === selected || up.has(c.code) || down.has(c.code);
      if (path.active) return path.through.has(c.code);
      if ($("field").value) return c.fields.includes($("field").value);
      return scope === "all" || c.level === scope;
    });
    document.querySelectorAll("[data-scope]").forEach((b) => {
      b.setAttribute("aria-pressed", b.dataset.scope === scope);
      b.disabled = b.dataset.scope === "path" && !goals.length;
    });
    $("focus").disabled = !selected;
    $("focus").setAttribute("aria-pressed", focused);
    const layout = place(visible, view.clientWidth);
    positions = layout.pos;
    graph.style.width = graphW + "px";
    graph.style.height = graphH + "px";
    graph.innerHTML =
      paths(layout, up, down, path) +
      layout.bands.map((b) => '<span class="band" style="top:' + b.y + 'px">' + b.label + "</span>").join("");
    for (const c of visible) {
      const p = positions.get(c.code),
        b = document.createElement("button");
      const picked = c.code === selected;
      b.className =
        "node" +
        (c.status === "planned" ? " future" : "") +
        (selected && !picked && !up.has(c.code) && !down.has(c.code) && !path.active ? " faded" : "") +
        (p.w < 176 ? " narrow" : "");
      b.dataset.code = c.code;
      b.setAttribute("aria-pressed", picked);
      b.style.cssText =
        "top:" +
        p.y +
        "px;left:" +
        p.x +
        "px;width:" +
        p.w +
        "px;--field:#" +
        colors[c.fields[0]] +
        ";--disc:" +
        tint(c.difficulty);
      b.title =
        c.title +
        " · " +
        txt("difficulty", "Difficulty") +
        " " +
        c.difficulty +
        "/99" +
        (c.status === "planned" ? " · " + txt("status_planned", "Planned") + "" : "");
      b.setAttribute("aria-label", b.title);
      const marks =
        (c.defaultMode === "theory" ? "∎ " : "") +
        (c.code === start
          ? txt("path_start", "Start")
          : goals.includes(c.code)
            ? txt("map_goal", "Goal")
            : "");
      b.innerHTML =
        "<b>" +
        c.difficulty +
        "</b><span>" +
        courseName(c) +
        "</span>" +
        (marks ? "<small>" + marks + "</small>" : "");
      b.onclick = () => {
        const keyboard = b.matches(":focus-visible");
        select(picked ? null : c.code, false);
        if (
          !keyboard &&
          selected &&
          matchMedia("(max-width:740px)").matches &&
          $("panel").getBoundingClientRect().top > innerHeight - 210
        ) {
          window.scrollBy({
            top: $("panel").getBoundingClientRect().top - innerHeight + 240,
            behavior: "smooth",
          });
        }
        if (keyboard) graph.querySelector('[data-code="' + c.code + '"]')?.focus({ preventScroll: true });
      };
      graph.append(b);
    }
    size();
    details(path);
    if (reveal) center();
  }
  function size() {
    graph.style.transform = "scale(" + scale + ")";
    world.style.width = graphW * scale + "px";
    world.style.height = graphH * scale + "px";
    $("actual").textContent = Math.round(scale * 100) + "%";
  }
  function center() {
    const p = positions.get(selected);
    view.scrollTop = p ? (p.y + 32) * scale - view.clientHeight / 2 : 0;
    view.scrollLeft = p ? (p.x + p.w / 2) * scale - view.clientWidth / 2 : 0;
  }
  function select(code, reveal = true) {
    selected = code;
    if (!code) focused = false;
    else if (reveal && !positions.has(code)) {
      scope = "all";
      resetFilters();
    }
    const url = new URL(location.href);
    if (code) url.searchParams.set("course", code);
    else url.searchParams.delete("course");
    history.replaceState(null, "", url);
    redraw(reveal);
  }
  function chips(ids, label) {
    if (!ids.length) return "";
    return (
      '<div class="related"><strong>' +
      label +
      "</strong>" +
      ids.map((k) => '<button data-go="' + k + '">' + courseName(by.get(k)) + "</button>").join("") +
      "</div>"
    );
  }
  function details(path) {
    const c = by.get(selected);
    $("info").innerHTML = c
      ? '<div class="panel-head"><span class="label">' +
        esc(levels[c.level]) +
        '</span><button id="close-info" aria-label="' +
        txt("common_close", "Clear selection") +
        '">×</button></div><h2>' +
        courseName(c) +
        '</h2><p class="stats">' +
        fieldNames[c.fields[0]] +
        " · " +
        txt("difficulty", "Difficulty") +
        " " +
        c.difficulty +
        "/99" +
        (c.defaultMode === "theory" ? " · " + txt("proof", "Proof-based") + "" : "") +
        "</p><p>" +
        c.count +
        " " +
        txt("workbooks", "workbooks") +
        " · " +
        c.topics +
        " " +
        txt("search_topics", "topics") +
        "" +
        (c.available === 0
          ? " · " + txt("status_planned", "Planned") + ""
          : c.available < c.count
            ? " · " + c.available + " " + txt("status_available", "available") + ""
            : "") +
        '</p><div class="detail-links"><a class="button" href="' +
        c.href +
        '">' +
        txt("reader_contents", "Full contents") +
        " →</a>" +
        (c.free
          ? '<a href="' + c.free + '">' + txt("read", "Read free") + "</a>"
          : c.available
            ? '<a href="' +
              (translated ? "/" + document.documentElement.lang + "/" : "/") +
              '#app" >' +
              txt("app", "Get the app") +
              "</a>"
            : "") +
        '</div><div class="path-actions"><button id="start">' +
        (start === selected
          ? txt("costs_reset_confirm", "Clear start")
          : txt("course_start_here", "Start here")) +
        '</button><button id="goal">' +
        (goals.includes(selected)
          ? translated
            ? "− " + words.map_goal
            : "Remove goal"
          : "+ " + txt("path_add_goal", "Add goal")) +
        "</button></div>" +
        chips(c.requires, txt("course_requires", "Builds on")) +
        chips(c.next, txt("course_leads", "Leads to"))
      : '<p class="label">' +
        visible.length +
        (translated
          ? " " +
            words.view_courses +
            "</p><h2>" +
            words.pick_course +
            "</h2><p>" +
            words.course_requires +
            " · " +
            words.course_leads +
            " · " +
            words.reader_contents +
            "</p><p>" +
            words.course_start_here +
            " → " +
            words.path_add_goal +
            "</p>"
          : " courses</p><h2>Choose a course</h2><p>Select a card to see its prerequisites, follow-on courses and complete workbook contents.</p><p>Choose a start and add goals to draw your own path across levels.</p>");
    if (c) {
      $("close-info").onclick = () => select(null, false);
      $("start").onclick = () => {
        start = start === selected ? null : selected;
        redraw();
      };
      $("goal").onclick = () => {
        goals = goals.includes(selected) ? goals.filter((k) => k !== selected) : [...goals, selected];
        if (!goals.length && scope === "path") scope = "all";
        redraw();
      };
    }
    const apart = goals.filter((k) => start && k !== start && !walk(k, "requires").has(start));
    $("route").innerHTML =
      start || goals.length
        ? "<h3>" +
          txt("path_default_name", "My path") +
          "</h3><p>" +
          txt("path_start", "Start") +
          " · " +
          (start ? courseName(by.get(start)) : txt("path_from_start", "First prerequisites")) +
          "</p>" +
          goals.map((k) => '<button data-go="' + k + '">' + courseName(by.get(k)) + "</button>").join("") +
          (apart.length
            ? translated
              ? "<p>" +
                words.course_requires +
                " · " +
                apart.map((k) => courseName(by.get(k))).join(", ") +
                "</p>"
              : "<p>Some goals are on a separate branch. Their prerequisites are included.</p>"
            : "") +
          '<div class="path-actions">' +
          (goals.length
            ? '<button id="route-show">' + txt("path_default_name", "Show path") + "</button>"
            : "") +
          '<button id="route-clear">' +
          txt("path_clear", "Reset path") +
          "</button></div>"
        : "";
    if ($("route-show"))
      $("route-show").onclick = () => {
        resetFilters();
        scope = "path";
        selected = goals.at(-1);
        redraw(true);
      };
    if ($("route-clear"))
      $("route-clear").onclick = () => {
        goals = [];
        start = null;
        if (scope === "path") scope = "all";
        redraw(true);
      };
    $("panel")
      .querySelectorAll("[data-go]")
      .forEach((b) => (b.onclick = () => select(b.dataset.go)));
    $("panel").scrollTop = 0;
  }
  const find = $("find"),
    matches = $("matches");
  function search() {
    const q = find.value.toLowerCase().trim();
    const list = courses
      .filter((c) => (c.title + " " + c.searchAlias + " " + c.code).toLowerCase().includes(q))
      .sort((a, b) => Number(b.code.toLowerCase() === q) - Number(a.code.toLowerCase() === q));
    matches.hidden = !q;
    matches.replaceChildren();
    for (const c of list.slice(0, 9)) {
      const b = document.createElement("button");
      b.innerHTML = courseName(c) + " · " + esc(levels[c.level]);
      b.onclick = () => {
        matches.hidden = true;
        find.value = "";
        scope = c.level;
        resetFilters();
        select(c.code);
      };
      matches.append(b);
    }
    if (!list.length) matches.textContent = txt("courses_none", "No courses found");
  }
  find.oninput = search;
  find.onfocus = search;
  find.onkeydown = (e) => {
    if (e.key === "Enter") matches.querySelector("button")?.click();
    if (e.key === "ArrowDown") matches.querySelector("button")?.focus();
  };
  document.addEventListener("pointerdown", (e) => {
    if (!e.target.closest(".find")) matches.hidden = true;
  });
  function expand(flag) {
    $("atlas").classList.toggle("expanded", flag);
    document.body.classList.toggle("no-scroll", flag);
    $("fit").textContent = flag ? "×" : "⛶";
    $("fit").setAttribute(
      "aria-label",
      flag ? txt("common_close", "Exit expanded map") : txt("map_full_screen", "Expand map"),
    );
    redraw(true);
  }
  $("fit").onclick = () => expand(!$("atlas").classList.contains("expanded"));
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      matches.hidden = true;
      if ($("atlas").classList.contains("expanded")) expand(false);
    }
  });
  function zoom(next) {
    const x = (view.scrollLeft + view.clientWidth / 2) / scale,
      y = (view.scrollTop + view.clientHeight / 2) / scale;
    scale = Math.min(2.5, Math.max(0.5, next));
    size();
    view.scrollLeft = x * scale - view.clientWidth / 2;
    view.scrollTop = y * scale - view.clientHeight / 2;
  }
  $("plus").onclick = () => zoom(scale + 0.2);
  $("minus").onclick = () => zoom(scale - 0.2);
  $("actual").onclick = () => zoom(1);
  let drag;
  view.addEventListener("pointerdown", (e) => {
    if (e.pointerType === "mouse" && !e.target.closest("button")) {
      drag = [e.clientX + view.scrollLeft, e.clientY + view.scrollTop];
      view.setPointerCapture(e.pointerId);
    }
  });
  view.onpointermove = (e) => {
    if (drag) {
      view.scrollLeft = drag[0] - e.clientX;
      view.scrollTop = drag[1] - e.clientY;
    }
  };
  view.onlostpointercapture = () => (drag = null);
  let width = 0;
  new ResizeObserver(() => {
    if (width !== view.clientWidth) {
      width = view.clientWidth;
      redraw(true);
    }
  }).observe(view);
  redraw(true);
})();
