"use strict";

const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
const svgNode = (tag, attributes = {}, text) => {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
  if (text !== undefined) node.textContent = text;
  return node;
};
const dollars = (value) => `$${value.toFixed(2)}`;
const signed = (value, digits = 2) => (value < 0 ? "\u2212" : "") + Math.abs(value).toFixed(digits);
const day = (iso, options) =>
  new Date(`${iso}T00:00:00Z`).toLocaleDateString("en-GB", { timeZone: "UTC", ...options });

/* Draw now and again whenever the width or the theme changes. */
function responsive(element, draw) {
  let width = 0;
  new ResizeObserver(([entry]) => {
    const next = Math.round(entry.contentRect.width);
    if (next && next !== width) draw((width = next));
  }).observe(element);
  const redraw = () => width && draw(width);
  document.addEventListener("themechange", redraw);
  return redraw;
}

function lineChart(id, options) {
  const element = document.getElementById(id);
  const { dates, ticks, height, log = false } = options;
  const scale = log ? Math.log : (value) => value;

  return responsive(element, (width) => {
    const lines = options.lines();
    const pad = { top: 24, right: 58, bottom: 30, left: 40 };
    const h = height(width);
    const values = lines.flatMap((line) => line.values.filter((v) => v !== null));
    const [low, high] = (options.domain ?? [Math.min(ticks[0], ...values), Math.max(ticks.at(-1), ...values)]).map(scale);
    const x = (i) => pad.left + (i / (dates.length - 1)) * (width - pad.left - pad.right);
    const y = (v) => pad.top + (1 - (scale(v) - low) / (high - low)) * (h - pad.top - pad.bottom);

    const svg = svgNode("svg", { viewBox: `0 0 ${width} ${h}`, height: h, "aria-hidden": "true" });
    const right = width - pad.right;
    for (const tick of ticks) {
      svg.append(svgNode("line", { x1: pad.left, x2: right, y1: y(tick), y2: y(tick), stroke: css("--line") }));
      svg.append(svgNode("text", { x: 0, y: y(tick) + 4 }, `$${tick}`));
    }
    let lastLabel = -Infinity;
    dates.forEach((date, i) => {
      if (!options.isTick(date) || x(i) - lastLabel < 56) return;
      lastLabel = x(i);
      svg.append(svgNode("text", { x: x(i), y: h - 6, "text-anchor": "middle" }, options.tickLabel(date)));
    });
    if (options.boundary) {
      const at = x(dates.indexOf(options.boundary.date));
      svg.append(svgNode("line", { x1: at, x2: at, y1: pad.top - 8, y2: h - pad.bottom, stroke: css("--strong") }));
      svg.append(svgNode("text", { class: "value", x: at - 8, y: pad.top + 2, "text-anchor": "end" }, options.boundary.label));
    }

    const ends = [];
    for (const line of lines) {
      const points = line.values.map((v, i) => (v === null ? null : `${x(i).toFixed(1)},${y(v).toFixed(1)}`));
      svg.append(svgNode("polyline", {
        points: points.filter(Boolean).join(" "), fill: "none", stroke: css(line.color),
        "stroke-width": 2, "stroke-linejoin": "round", "stroke-linecap": "round",
      }));
      if (line.label !== false) ends.push({ value: line.values.at(-1), y: y(line.values.at(-1)) });
    }
    // Spread end labels that would overlap.
    ends.sort((a, b) => a.y - b.y);
    ends.forEach((end, i) => {
      if (i && end.y - ends[i - 1].y < 16) end.y = ends[i - 1].y + 16;
      svg.append(svgNode("text", { class: "value", x: right + 8, y: end.y + 4 }, dollars(end.value)));
    });

    const cursor = svgNode("line", { y1: pad.top, y2: h - pad.bottom, stroke: css("--muted"), visibility: "hidden" });
    svg.append(cursor);
    const tip = document.createElement("div");
    tip.className = "tip";
    const hide = () => {
      cursor.setAttribute("visibility", "hidden");
      tip.style.visibility = "hidden";
    };
    svg.addEventListener("pointerleave", hide);
    svg.addEventListener("pointermove", (event) => {
      const box = svg.getBoundingClientRect();
      const px = event.clientX - box.left;
      const share = (px - pad.left) / (right - pad.left);
      const i = Math.round(Math.min(1, Math.max(0, share)) * (dates.length - 1));
      cursor.setAttribute("x1", x(i));
      cursor.setAttribute("x2", x(i));
      cursor.setAttribute("visibility", "visible");
      const title = document.createElement("span");
      title.textContent = day(dates[i], { day: "numeric", month: "short", year: "numeric" });
      tip.replaceChildren(title);
      for (const line of lines) {
        if (line.values[i] === null) continue;
        tip.append(document.createElement("br"), `${line.name}${dollars(line.values[i])}`);
      }
      const fits = x(i) + 12 + tip.offsetWidth <= width;
      const left = fits ? x(i) + 12 : Math.max(0, x(i) - 12 - tip.offsetWidth);
      const above = event.clientY - box.top - tip.offsetHeight - 12;
      tip.style.transform = `translate(${left}px, ${Math.max(0, above)}px)`;
      tip.style.visibility = "visible";
    });
    element.replaceChildren(svg, tip);
  });
}

function table(element, header, rows) {
  const details = document.createElement("details");
  const summary = document.createElement("summary");
  summary.textContent = "Show as a table";
  const box = document.createElement("div");
  box.className = "scroll";
  const grid = document.createElement("table");
  const addRow = (parent, cells, scope) => {
    const row = parent.insertRow();
    cells.forEach((cell, i) => {
      const node = document.createElement(scope === "col" || i === 0 ? "th" : "td");
      if (node.tagName === "TH") node.scope = scope === "col" ? "col" : "row";
      node.textContent = cell;
      row.append(node);
    });
  };
  addRow(grid.createTHead(), header, "col");
  const body = grid.createTBody();
  rows.forEach((row) => addRow(body, row, "row"));
  box.append(grid);
  details.append(summary, box);
  element.after(details);
}

function equityChart({ dates, growth, frozen }) {
  const split = dates.indexOf(frozen);
  lineChart("equity", {
    dates,
    ticks: [1, 2, 3, 4, 5],
    log: true,
    height: (width) => Math.min(440, Math.max(260, width * 0.42)),
    isTick: (date) => date.endsWith("-01-01"),
    tickLabel: (date) => date.slice(0, 4),
    boundary: { date: frozen, label: "Sealed from here" },
    lines: () => [
      { name: "", color: "--known", label: false, values: growth.map((v, i) => (i <= split ? v : null)) },
      { name: "", color: "--unseen", values: growth.map((v, i) => (i > split ? v : null)) },
    ],
  });
  const lastOfYear = dates.map((date, i) => [date, growth[i]]).filter(([date], i) => date.endsWith("-12-31") || i === split || i === dates.length - 1);
  table(document.getElementById("equity"), ["Date", "Value of $1"], lastOfYear.map(([date, value]) => [day(date, { day: "numeric", month: "short", year: "numeric" }), dollars(value)]));
}

function carryChart(carry) {
  const button = document.getElementById("toggle-myx");
  const note = document.getElementById("myx-note");
  let removed = false;
  const names = [["carry_7d", "7 days ", "--s1"], ["carry_14d", "14 days ", "--s2"], ["carry_30d", "30 days ", "--s3"]];
  const redraw = lineChart("carry", {
    dates: carry.dates,
    ticks: [0.5, 1, 1.5],
    domain: [0.2, 1.8], // same scale with and without MYX
    height: (width) => Math.min(380, Math.max(260, width * 0.38)),
    isTick: (date) => date.endsWith("-01"),
    tickLabel: (date) => day(date, { month: "short" }),
    lines: () => names.map(([key, name, color]) => ({ name, color, values: carry[removed ? "without" : "with"][key] })),
  });
  button.addEventListener("click", () => {
    removed = !removed;
    button.setAttribute("aria-pressed", removed);
    note.textContent = removed
      ? "MYX profit and loss removed. The 30-day version is now last."
      : "All coins included. The 30-day version leads.";
    redraw();
  });
  const end = (set, key) => dollars(carry[set][key].at(-1));
  table(document.getElementById("carry"), ["$1 becomes", "With MYX", "Without MYX"], names.map(([key, name]) => [name.trim(), end("with", key), end("without", key)]));
}

function winnersChart(picks) {
  const element = document.getElementById("winners");
  const label = (pick) => {
    const [signal, days] = pick.split("_");
    return `${{ carry: "Carry", momentum: "Momentum", combo: "Combined" }[signal]} ${days}`;
  };
  const start = (iso) => day(iso, { month: "short", year: "numeric" });
  responsive(element, (width) => {
    const row = 40;
    const left = width < 480 ? 88 : 190;
    const h = picks.length * row + 28;
    const x = (v) => left + 34 + ((v + 2) / 6) * (width - left - 78);
    const svg = svgNode("svg", { viewBox: `0 0 ${width} ${h}`, height: h, "aria-hidden": "true" });
    for (const tick of [-2, 0, 2, 4]) {
      svg.append(svgNode("line", { x1: x(tick), x2: x(tick), y1: 0, y2: h - 26, stroke: css(tick ? "--line" : "--muted") }));
      svg.append(svgNode("text", { x: x(tick), y: h - 6, "text-anchor": "middle" }, signed(tick, 0)));
    }
    picks.forEach((pick, i) => {
      const y = i * row + 20;
      const name = width < 480 ? start(pick.start) : `${start(pick.start)}, ${label(pick.pick)}`;
      svg.append(svgNode("text", { x: 0, y: y + 4 }, name));
      svg.append(svgNode("line", { x1: x(pick.before), x2: x(pick.after), y1: y, y2: y, stroke: css("--line"), "stroke-width": 2 }));
      svg.append(svgNode("circle", { cx: x(pick.before), cy: y, r: 5, fill: css("--known") }));
      svg.append(svgNode("circle", { cx: x(pick.after), cy: y, r: 5, fill: css("--unseen") }));
      const outside = pick.after < pick.before;
      svg.append(svgNode("text", { class: "value", x: x(pick.after) + (outside ? -10 : 10), y: y + 4, "text-anchor": outside ? "end" : "start" }, signed(pick.after)));
    });
    element.replaceChildren(svg);
  });
  table(element, ["From", "Picked", "Before", "After"], picks.map((p) => [start(p.start), label(p.pick), signed(p.before), signed(p.after)]));
}

function sourcesChart({ known, sealed }) {
  const element = document.getElementById("sources");
  responsive(element, (width) => {
    const left = 74;
    const x = (v) => left + 48 + ((v + 0.11) / 0.52) * (width - left - 104);
    const group = 78;
    const svg = svgNode("svg", { viewBox: `0 0 ${width} 240`, height: 240, "aria-hidden": "true" });
    svg.append(svgNode("line", { x1: x(0), x2: x(0), y1: 0, y2: 232, stroke: css("--muted") }));
    ["price", "funding", "costs"].forEach((key, i) => {
      const top = i * group + 8;
      svg.append(svgNode("text", { class: "value", x: 0, y: top + 29 }, key[0].toUpperCase() + key.slice(1)));
      [[known[key], "--known"], [sealed[key], "--unseen"]].forEach(([value, color], j) => {
        const y = top + j * 24;
        const [from, to] = [x(Math.min(0, value)), x(Math.max(0, value))];
        svg.append(svgNode("rect", { x: from, y, width: to - from, height: 20, fill: css(color) }));
        const negative = value < 0;
        svg.append(svgNode("text", { class: "value", x: negative ? from - 6 : to + 6, y: y + 15, "text-anchor": negative ? "end" : "start" }, `${signed(value * 100, 1)}%`));
      });
    });
    element.replaceChildren(svg);
  });
}

async function main() {
  const button = document.getElementById("toggle-myx");
  button.disabled = true;
  try {
    const response = await fetch("data.json");
    if (!response.ok) throw new Error(`data.json returned ${response.status}`);
    const data = await response.json();
    equityChart(data.equity);
    carryChart(data.carry);
    winnersChart(data.walk_forward);
    sourcesChart(data.sources);
    button.disabled = false;
  } catch (error) {
    console.error(error);
    document.querySelectorAll(".status").forEach((status) => {
      status.textContent = "The chart data did not load. Reload the page, or read the reports linked at the end.";
    });
  }
}

main();
