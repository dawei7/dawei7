for (const select of document.querySelectorAll(".language select")) {
  select.closest("label").hidden = false;
  select.addEventListener("change", () => location.assign(select.value));
  addEventListener("pageshow", () => {
    select.value = location.pathname;
  });
}
