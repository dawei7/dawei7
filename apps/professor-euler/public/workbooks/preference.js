// Only language-neutral entry points negotiate a language. Explicit links always win.
(() => {
  const url = new URL(location.href);
  const supported = new Map(
    [...document.querySelectorAll("link[hreflang]")].map((link) => [link.hreflang, link.href]),
  );
  if (!supported.size) return;
  const normalize = (code) => {
    if (!code) return;
    try {
      const loc = new Intl.Locale(code);
      if (loc.language === "zh") return loc.maximize().script === "Hant" ? "zh-Hant" : "zh-Hans";
      return loc.language === "pt" ? "pt-BR" : loc.language;
    } catch {
      return;
    }
  };
  let saved;
  try {
    saved = localStorage.getItem("euler.language");
  } catch {}
  const preference = [url.searchParams.get("lang"), saved, ...(navigator.languages || []), navigator.language]
    .map(normalize)
    .find((code) => supported.has(code));
  if (preference && preference !== "en") {
    const next = new URL(supported.get(preference));
    next.search = url.search;
    next.searchParams.delete("lang");
    next.hash = url.hash;
    if (next.pathname !== url.pathname) location.replace(next);
  }
})();
