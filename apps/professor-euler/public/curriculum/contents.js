const words = JSON.parse(document.getElementById("words").textContent);
const toggle = document.getElementById("expand");
const units = Array.from(document.querySelectorAll(".unit"));
function update() {
  toggle.textContent = units.every((u) => u.open)
    ? words.collapse || "Collapse all units"
    : words.expand || "Expand all units";
}
toggle.hidden = false;
toggle.onclick = () => {
  const open = !units.every((u) => u.open);
  for (const unit of units) unit.open = open;
  update();
};
units.forEach((u) => u.addEventListener("toggle", update));
