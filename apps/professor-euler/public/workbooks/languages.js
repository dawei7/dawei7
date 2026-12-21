for (const select of document.querySelectorAll(".language select")) {
  select.closest("label").hidden = false;
  select.addEventListener("change", () => {
    const lang = select.selectedOptions[0].lang;
    try {
      localStorage.setItem("euler.language", lang);
    } catch {}
    const dest = new URL(select.value, location.href);
    const current = new URL(location.href);
    if (current.searchParams.has("course"))
      dest.searchParams.set("course", current.searchParams.get("course"));
    if (lang === "en" && ["/", "/workbooks/", "/curriculum/", "/algebra-1/"].includes(dest.pathname)) {
      try {
        if (localStorage.getItem("euler.language") !== "en") dest.searchParams.set("lang", "en");
      } catch {
        dest.searchParams.set("lang", "en");
      }
    }
    dest.hash = current.hash;
    location.assign(dest);
  });
  addEventListener("pageshow", () => {
    select.value = location.pathname;
  });
}
const slider = document.querySelector("#quadratic");
if (slider) {
  slider.addEventListener("input", () => {
    const c = Number(slider.value);
    const formula = "y = x²" + (c ? (c < 0 ? " − " : " + ") + Math.abs(c) : "");
    document.querySelector("#curve").setAttribute("transform", "translate(0 " + -c * 22 + ")");
    document.querySelector("#point").setAttribute("cy", 95 - c * 22);
    document.querySelector("#equation").textContent = formula;
  });
}
