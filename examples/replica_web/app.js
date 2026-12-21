"use strict";
// Draws page 1 from data.js (window.PEMEX_DATA, written by build_data.py). No network access.
(function () {
  var D = window.PEMEX_DATA;
  if (!D) { document.getElementById("loaderror").hidden = false; return; }
  var IND = D.indicators, L = D.layout, YEARS = D.page.years;
  var COLORS = { gold: "#f6b72d", blue: "#4aa3ff", green: "#3ecf8e", red: "#ff6b5e", grey: "#8ea0b5" };

  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined && text !== null) e.textContent = text;
    return e;
  }
  function clear(node) { while (node.firstChild) node.removeChild(node.firstChild); }
  function num(n, d) { return n.toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d }); }

  // millions of pesos -> "1.53 trillion" / "284.1 billion" / "15.8 thousand" style, short scale
  function money(m) {
    if (m === null || m === undefined) return "n/a";
    var a = Math.abs(m);
    if (a >= 1e6) return num(m / 1e6, 2) + " trillion";
    if (a >= 1e3) return num(m / 1e3, 1) + " billion";
    return num(m, 1) + " million";
  }
  function fmt(v, unit) {
    if (v === null || v === undefined) return "n/a";
    if (unit === "millions") return money(v);
    if (unit === "percent") return num(v, 1) + " %";
    if (unit === "x") return num(v, 2) + "x";
    if (unit === "years") return num(v, 0);
    return num(v, 2);
  }
  function ind(id) { return IND[id]; }
  function ok(id) { return IND[id] && IND[id].status === "available"; }
  function val(id, key) { return ok(id) ? IND[id].series[key] : null; }
  function prevYear(y) { return String(Number(y) - 1); }
  function docOf(id, y) {
    var s = ok(id) && IND[id].sources[y];
    if (!s) return "";
    return s.document || (s.formula ? "pypemex formula " + s.formula + " v" + s.formula_version : "");
  }
  function why(id) { return (IND[id] && (IND[id].reason || "")) || "not in the data"; }

  // ---- header ----
  document.getElementById("attribution").textContent = D.notice.attribution + ".";
  var sel = document.getElementById("year");
  YEARS.forEach(function (y) { var o = el("option", "", y); o.value = y; sel.appendChild(o); });
  sel.value = YEARS[YEARS.length - 1];
  document.getElementById("sources").textContent =
    D.notice.source + ". Annex documents used: " + D.annex_documents.join(", ") + ". pypemex " + D.pypemex_version + ".";

  // ---- cards ----
  function renderCards(y) {
    var box = document.getElementById("cards"); clear(box);
    L.cards.forEach(function (id) {
      var card = el("div", "card");
      var i = ind(id);
      card.appendChild(el("div", "name", i.name));
      if (!ok(id)) {
        card.appendChild(el("div", "val na", "not available"));
        card.appendChild(el("div", "src", i.reason));
        box.appendChild(card); return;
      }
      var v = val(id, y);
      card.appendChild(el("div", v === null ? "val na" : "val", fmt(v, i.unit)));
      var yo = L.yoy[id], chg;
      if (yo && ok(yo) && val(yo, y) !== null) {
        chg = "vs " + prevYear(y) + ": " + (val(yo, y) > 0 ? "+" : "") + num(val(yo, y), 1) + " %";
      } else {
        var p = val(id, prevYear(y));
        chg = p === null ? "previous year: n/a" : "previous year: " + fmt(p, i.unit);
      }
      card.appendChild(el("div", "chg", chg));
      card.appendChild(el("div", "src", "Source: " + (docOf(id, y) || why(id))));
      box.appendChild(card);
    });
  }

  // ---- charts ----
  var charts = {};
  function series(id) { return YEARS.map(function (y) { return val(id, y); }); }
  function axisMoney(v) { return money(v); }
  function draw(canvasId, ids, config) {
    var canvas = document.getElementById(canvasId);
    if (charts[canvasId]) { charts[canvasId].destroy(); delete charts[canvasId]; }
    var missing = ids.filter(function (i) { return !ok(i); });
    var old = canvas.parentNode.querySelector(".na"); if (old) old.remove();
    if (missing.length) {
      canvas.style.display = "none";
      canvas.parentNode.appendChild(el("p", "na", "Not available: " + missing.map(function (i) { return ind(i).name + " (" + why(i) + ")"; }).join("; ")));
      return;
    }
    canvas.style.display = "";
    Chart.defaults.maintainAspectRatio = false; Chart.defaults.color = "#9fb2c9"; Chart.defaults.borderColor = "#26405f";
    charts[canvasId] = new Chart(canvas, config);
  }
  function bars(label, id, color) { return { type: "bar", label: label, data: series(id), backgroundColor: color, borderRadius: 3 }; }
  function tipMoney(ctx) { return ctx.dataset.label + ": " + money(ctx.parsed.y); }
  function renderCharts() {
    var moneyScale = { ticks: { callback: axisMoney } };
    draw("ch-revenue", ["I01", "I05", "I20"], {
      data: { labels: YEARS, datasets: [bars("Revenue", "I01", COLORS.blue), bars("EBITDA", "I05", COLORS.gold),
        { type: "line", label: "EBITDA margin (%)", data: series("I20"), borderColor: COLORS.green, yAxisID: "y2", tension: .25 }] },
      options: { plugins: { tooltip: { callbacks: { label: function (c) { return c.dataset.yAxisID === "y2" ? c.dataset.label + ": " + num(c.parsed.y, 1) : tipMoney(c); } } } },
        scales: { y: moneyScale, y2: { position: "right", grid: { drawOnChartArea: false }, ticks: { callback: function (v) { return v + " %"; } } } } } });
    draw("ch-net", ["I04"], {
      data: { labels: YEARS, datasets: [{ type: "bar", label: "Net result", data: series("I04"),
        backgroundColor: series("I04").map(function (v) { return v < 0 ? COLORS.red : COLORS.green; }), borderRadius: 3 }] },
      options: { plugins: { legend: { display: false }, tooltip: { callbacks: { label: tipMoney } } }, scales: { y: moneyScale } } });
    draw("ch-debt", ["I17", "I25"], {
      data: { labels: YEARS, datasets: [bars("Financial debt", "I17", COLORS.blue),
        { type: "line", label: "Debt / EBITDA (x)", data: series("I25"), borderColor: COLORS.gold, yAxisID: "y2", tension: .25 }] },
      options: { plugins: { tooltip: { callbacks: { label: function (c) { return c.dataset.yAxisID === "y2" ? c.dataset.label + ": " + num(c.parsed.y, 2) : tipMoney(c); } } } },
        scales: { y: moneyScale, y2: { position: "right", grid: { drawOnChartArea: false }, ticks: { callback: function (v) { return v + "x"; } } } } } });
    draw("ch-cfo", ["I10"], {
      data: { labels: YEARS, datasets: [bars("Operating cash flow", "I10", COLORS.green)] },
      options: { plugins: { legend: { display: false }, tooltip: { callbacks: { label: tipMoney } } }, scales: { y: moneyScale } } });
  }

  // ---- tables ----
  function table(node, head, rows, numCols) {
    clear(node);
    var thead = el("thead"), tr = el("tr");
    head.forEach(function (h, k) { tr.appendChild(el("th", numCols.indexOf(k) >= 0 ? "num" : "", h)); });
    thead.appendChild(tr); node.appendChild(thead);
    var tb = el("tbody");
    rows.forEach(function (r) {
      var row = el("tr");
      r.forEach(function (c, k) {
        var td;
        if (c && c.badge) { td = el("td"); td.appendChild(el("span", "badge " + c.cls, c.badge)); }
        else { td = el("td", numCols.indexOf(k) >= 0 ? "num" : "", c); }
        row.appendChild(td);
      });
      tb.appendChild(row);
    });
    node.appendChild(tb);
  }

  function renderCost(y) {
    var ids = L.cost_structure.costs, shares = L.cost_structure.shares;
    document.getElementById("cap-cost").textContent = "Cost structure " + y + " (share of cost of sales, distribution and administration)";
    var rows = ids.map(function (id, k) {
      var s = shares[k];
      return [ind(id).name.replace(/ \(.*\)$/, ""), ok(id) ? fmt(val(id, y), "millions") : "not available: " + why(id),
              ok(s) ? fmt(val(s, y), "percent") : "not available"];
    });
    table(document.getElementById("t-cost"), ["Cost", "Amount", "Share"], rows, [1, 2]);
    var allOk = shares.every(function (s) { return ok(s) && val(s, y) !== null; });
    draw("ch-cost", allOk ? [] : shares, {
      type: "doughnut",
      data: { labels: ["Cost of sales", "Distribution", "Administration"],
        datasets: [{ data: shares.map(function (s) { return val(s, y); }), backgroundColor: [COLORS.blue, COLORS.gold, COLORS.green], borderColor: "#12233f" }] },
      options: { plugins: { tooltip: { callbacks: { label: function (c) { return c.label + ": " + num(c.parsed, 1) + " %"; } } } } } });
  }

  function renderKpi(y) {
    var p = prevYear(y);
    var rows = L.kpi_table.map(function (id) {
      var i = ind(id);
      return [i.name, fmt(val(id, y), i.unit), fmt(val(id, p), i.unit), ok(id) ? "" : i.reason];
    });
    table(document.getElementById("t-kpi"), ["Indicator", y, p, "Note"], rows, [1, 2]);
  }

  function renderCum() {
    var rows = L.cumulative.map(function (id) {
      var i = ind(id), key = D.page.years[0] + "-" + D.page.years[D.page.years.length - 1];
      return [i.name, ok(id) ? fmt(val(id, key), i.unit) + (i.unit === "years" ? " of " + YEARS.length : "") : "not available: " + why(id)];
    });
    table(document.getElementById("t-cum"), ["Indicator", "Value"], rows, [1]);
  }

  function renderFindings() {
    var box = document.getElementById("findings"); clear(box);
    var f = ind(L.findings);
    box.appendChild(el("p", "na", "Not available: " + f.reason));
  }

  function renderControl() {
    var label = { "match": ["match", "match"], "mismatch": ["does not match", "mismatch"], "no control": ["no control", "none"], "not available": ["not available", "na"] };
    var rows = D.control.map(function (c) {
      var i = IND[c.indicator];
      var shown = c.shown === null ? (i && i.status === "available" && i.series[c.period] !== undefined ? fmt(i.series[c.period], i.unit) : "n/a")
                                   : num(c.shown, Math.abs(c.shown) < 100 ? 2 : 3) + (c.unit ? " " + c.unit : "");
      var ctl = c.control === null ? "-" : num(c.control, Math.abs(c.control) < 100 ? 2 : 3) + (c.unit ? " " + c.unit : "");
      var b = label[c.status];
      return [c.indicator + " " + c.name, c.period, shown, ctl, { badge: b[0], cls: b[1] },
              c.control === null ? c.reason : c.control_source + (c.comparison ? " (" + c.comparison + ")" : "")];
    });
    table(document.getElementById("t-control"), ["Indicator", "Period", "Shown", "Control", "Result", "Control source / reason"], rows, [2, 3]);
  }

  function renderYear(y) { renderCards(y); renderCost(y); renderKpi(y); }
  sel.addEventListener("change", function () { renderYear(sel.value); });
  renderYear(sel.value); renderCharts(); renderCum(); renderFindings(); renderControl();
})();
