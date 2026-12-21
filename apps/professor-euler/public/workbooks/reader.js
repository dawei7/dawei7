const words = JSON.parse(document.getElementById("words").textContent);
import { getDocument, GlobalWorkerOptions } from "./pdfjs/pdf.js";

GlobalWorkerOptions.workerSrc = "/workbooks/pdfjs/worker.js";
const viewer = document.querySelector("#viewer");
const mobile = matchMedia("(max-width: 620px)").matches;
const file = mobile ? viewer.dataset.phone : viewer.dataset.tablet;
const stops = JSON.parse(viewer.dataset.pages)[Number(mobile)];
const [first, example, practice, last] = stops;
const jumps = [...viewer.querySelectorAll("[data-jump]")];
const pager = viewer.querySelector(".pager");
const status = pager.querySelector("[role=status]");
const back = document.querySelector("#back");
const next = document.querySelector("#next");
const more = document.querySelector("#continue");
const paper = document.querySelector("#paper");
const fallback = document.querySelector("#fallback");
const link = (n) => file + "#page=" + n;
jumps.forEach((a, i) => (a.href = link(stops[i])));
let current = first,
  request = 0,
  doc;

async function show(n) {
  const id = ++request;
  current = n;
  more.hidden = true;
  status.textContent = (words.scope_show_page || "Loading page") + " " + n + "…";
  back.disabled = n === first;
  next.disabled = n === last;
  jumps.forEach((a, i) => {
    if (i === (n >= practice ? 2 : n >= example ? 1 : 0)) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  });
  try {
    const page = await doc.getPage(n);
    if (id !== request) return;
    const canvas = document.createElement("canvas");
    const scale =
      Math.min(2000, Math.max(1100, paper.clientWidth * devicePixelRatio)) /
      page.getViewport({ scale: 1 }).width;
    const viewport = page.getViewport({ scale });
    canvas.width = Math.ceil(viewport.width);
    canvas.height = Math.ceil(viewport.height);
    canvas.setAttribute("role", "img");
    canvas.setAttribute("aria-label", document.querySelector("h1").textContent + " · PDF page " + n);
    await page.render({ canvasContext: canvas.getContext("2d"), viewport }).promise;
    if (id !== request) return;
    const a = document.createElement("a");
    a.href = link(n);
    a.title = words.library_open ? words.library_open + " PDF" : "Open this page in the PDF";
    a.append(canvas);
    paper.replaceChildren(a);
    more.hidden = n === last;
    status.textContent =
      (words.scope_show_page || "Page") + " " + (n - first + 1) + " / " + (last - first + 1);
    fallback.hidden = true;
  } catch {
    if (id !== request) return;
    paper.replaceChildren();
    status.textContent = words.library_open ? words.library_open + " PDF" : "Open the PDF below";
    fallback.hidden = false;
  }
}

async function start() {
  doc = await getDocument({ url: file, isEvalSupported: false, useWasm: false }).promise;
  jumps.forEach((a, i) =>
    a.addEventListener("click", (e) => {
      if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
      e.preventDefault();
      show(stops[i]);
    }),
  );
  back.onclick = () => show(current - 1);
  next.onclick = () => show(current + 1);
  more.onclick = () => {
    show(current + 1);
    viewer.scrollIntoView({ block: "start" });
    next.focus({ preventScroll: true });
  };
  pager.hidden = false;
  await show(first);
}
start().catch(() => {
  fallback.hidden = false;
});
