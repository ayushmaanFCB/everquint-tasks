"use strict";

const form = document.querySelector("#height-form");
const input = document.querySelector("#heights");
const error = document.querySelector("#input-error");
const output = document.querySelector("#total");
const unit = document.querySelector("#unit");
const tank = document.querySelector("#tank");
const example = input.value;
const numberFormat = new Intl.NumberFormat("en-US");

function svg(tag, attributes = {}, text = "") {
  const element = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [key, value] of Object.entries(attributes)) {
    element.setAttribute(key, value);
  }
  element.textContent = text;
  return element;
}

function drawTank(heights, depths, total) {
  const ceiling = heights.reduce((max, height) => Math.max(max, height), 1);
  const width = Math.max(640, heights.length * 30 + 100);
  const left = ceiling >= 1000000 ? 116 : 58;
  const right = width - 20;
  const top = 24;
  const ground = 216;
  const column = (right - left) / Math.max(1, heights.length);
  const gap = Math.min(3, column / 5);
  const distance = (height) => (height / ceiling) * (ground - top);
  const tickFormat = ceiling >= 1000000
    ? new Intl.NumberFormat("en-US", { notation: "compact", maximumFractionDigits: 1 })
    : numberFormat;

  tank.setAttribute("viewBox", `0 0 ${width} 250`);
  tank.style.minWidth = `${heights.length * 26}px`;
  const chart = document.createDocumentFragment();
  chart.append(
    svg("title", { id: "chart-title" }, "Block heights and trapped water"),
    svg("desc", { id: "chart-description" },
      `${heights.length} columns, ${numberFormat.format(total)} units of trapped water.`),
  );

  const tickCount = Math.min(ceiling, 4);
  for (let i = 0; i <= tickCount; i += 1) {
    const tick = Math.round((i / tickCount) * ceiling);
    const y = ground - distance(tick);
    chart.append(
      svg("line", { x1: left, x2: right, y1: y, y2: y, class: i === 0 ? "ground" : "" }),
      svg("text", { x: left - 9, y, "text-anchor": "end", "dominant-baseline": "middle" },
        tickFormat.format(tick)),
    );
  }

  for (const [index, height] of heights.entries()) {
    const depth = depths[index];
    const x = left + index * column + gap / 2;
    const group = svg("g");
    group.append(svg("title", {},
      `Column ${index + 1}: height ${height}, water ${depth}`));
    if (height > 0) {
      group.append(svg("rect", { x, y: ground - distance(height),
        width: column - gap, height: distance(height), class: "chart-block" }));
    }
    if (depth > 0) {
      group.append(svg("rect", { x, y: ground - distance(height + depth),
        width: column - gap, height: distance(depth), class: "chart-water" }));
    }
    group.append(svg("text", { x: x + (column - gap) / 2, y: 238, "text-anchor": "middle" },
      String(index + 1)));
    chart.append(group);
  }
  tank.replaceChildren(chart);
}

function calculate() {
  let heights;
  try {
    heights = parseHeights(input.value);
  } catch (cause) {
    input.setAttribute("aria-invalid", "true");
    error.textContent = cause.message;
    error.hidden = false;
    input.focus();
    return;
  }

  input.removeAttribute("aria-invalid");
  error.hidden = true;
  error.textContent = "";
  const { total, depths } = trapWater(heights);
  output.value = numberFormat.format(total);
  unit.textContent = total === 1n ? "unit" : "units";
  drawTank(heights, depths, total);
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  calculate();
});
document.querySelector("#example").addEventListener("click", () => {
  input.value = example;
  calculate();
});
calculate();
