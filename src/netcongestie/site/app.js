/* global L */
(function () {
  "use strict";

  var STRINGS = {
    en: {
      kicker: "Public dataset",
      tagline: "Indicative grid congestion from public sources.",
      direction: "Direction",
      offtake: "Offtake (afname)",
      feedin: "Feed-in (invoeding)",
      operator: "Operator",
      all: "All operators",
      searchLabel: "Postcode or municipality",
      points: "Areas on the map",
      redShare: "Red in this view",
      legend: "Colour code",
      aggregate: "Each dot is a postcode4 area. The colour is the highest PC6 colour code published for that operator, ignoring 'no information' when any other code exists.",
      noMatch: "No areas match these filters.",
      updated: "Data retrieved",
      demo: "Demo excerpt, not the full country.",
      indicative: "Indicative only. Not a confirmation of transport capacity. Ask the grid operator before you decide.",
      source: "Source file",
      api: "JSON API",
      sourcesDoc: "Sources and licences",
      status: {
        "-1": "No information",
        0: "Transparent: capacity available",
        1: "Yellow: limited capacity",
        2: "Orange: shortage under study",
        3: "Red: no capacity available"
      },
      pc6: "PC6 rows in this postcode4",
      supply: "Most common supply area",
      place: "Place"
    },
    nl: {
      kicker: "Open dataset",
      tagline: "Indicatieve netcongestie uit openbare bronnen.",
      direction: "Richting",
      offtake: "Afname",
      feedin: "Invoeding",
      operator: "Netbeheerder",
      all: "Alle netbeheerders",
      searchLabel: "Postcode of gemeente",
      points: "Gebieden op de kaart",
      redShare: "Rood in deze weergave",
      legend: "Kleurcode",
      aggregate: "Elke stip is een postcode4-gebied. De kleur is de hoogste PC6-kleurcode van die netbeheerder. Code -1 telt niet mee als er een andere code is.",
      noMatch: "Geen gebieden bij deze filters.",
      updated: "Data opgehaald",
      demo: "Demo-fragment, niet het hele land.",
      indicative: "Alleen indicatief. Geen bevestiging van transportcapaciteit. Overleg met de netbeheerder.",
      source: "Bronbestand",
      api: "JSON API",
      sourcesDoc: "Bronnen en licenties",
      status: {
        "-1": "Geen informatie",
        0: "Transparant: capaciteit beschikbaar",
        1: "Geel: beperkt beschikbaar",
        2: "Oranje: tekort, onderzoek loopt",
        3: "Rood: geen capaciteit beschikbaar"
      },
      pc6: "PC6-rijen in dit postcode4",
      supply: "Meest voorkomend voedingsgebied",
      place: "Plaats"
    }
  };

  var COLOURS = { "-1": "#8d8a84", 0: "#6ea36a", 1: "#e2b100", 2: "#e07a1f", 3: "#c83b2e" };
  var state = { lang: "en", dir: "af", operator: "all", status: "all", query: "", data: null };

  var updated = document.getElementById("updated");
  var banner = document.getElementById("demo-banner");
  var operatorSelect = document.getElementById("operator");
  var search = document.getElementById("search");
  var stats = document.getElementById("stats");
  var legend = document.getElementById("legend");
  var credits = document.getElementById("credits");
  var langButton = document.getElementById("lang");

  function t(key) {
    return STRINGS[state.lang][key];
  }

  function esc(value) {
    return String(value == null ? "" : value).replace(/[&<>"']/g, function (ch) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch];
    });
  }

  function applyStaticText() {
    document.documentElement.lang = state.lang === "nl" ? "nl" : "en";
    document.querySelectorAll("[data-i18n]").forEach(function (node) {
      var key = node.getAttribute("data-i18n");
      if (key && STRINGS[state.lang][key]) node.textContent = STRINGS[state.lang][key];
    });
    langButton.textContent = state.lang === "nl" ? "EN" : "NL";
    langButton.setAttribute("aria-label", state.lang === "nl" ? "English" : "Nederlands");
    search.placeholder = state.lang === "nl" ? "bijv. 7471 of Goor" : "e.g. 7471 or Goor";
  }

  function formatUpdated(iso) {
    var date = new Date(iso);
    if (Number.isNaN(date.getTime())) return String(iso || "");
    var formatted = new Intl.DateTimeFormat(state.lang === "nl" ? "nl-NL" : "en-GB", {
      dateStyle: "long",
      timeStyle: "short",
      timeZone: "UTC"
    }).format(date);
    return t("updated") + " " + formatted + " UTC";
  }

  function fillOperators() {
    var current = state.operator;
    operatorSelect.innerHTML = "";
    var all = document.createElement("option");
    all.value = "all";
    all.textContent = t("all");
    operatorSelect.appendChild(all);
    state.data.operators.forEach(function (name) {
      var option = document.createElement("option");
      option.value = name;
      option.textContent = name;
      operatorSelect.appendChild(option);
    });
    operatorSelect.value = state.data.operators.indexOf(current) >= 0 || current === "all" ? current : "all";
    state.operator = operatorSelect.value;
  }

  function renderLegend() {
    legend.innerHTML = "";
    var title = document.createElement("p");
    title.className = "field";
    title.textContent = t("legend");
    legend.appendChild(title);
    ["3", "2", "1", "0", "-1"].forEach(function (code) {
      var button = document.createElement("button");
      button.type = "button";
      if (state.status === code) button.className = "is-on";
      button.innerHTML = '<span class="swatch" style="background:' + COLOURS[code] + '"></span>' + esc(t("status")[code]);
      button.addEventListener("click", function () {
        state.status = state.status === code ? "all" : code;
        renderLegend();
        draw();
      });
      legend.appendChild(button);
    });
  }

  function renderCredits() {
    var data = state.data;
    credits.innerHTML =
      "<p>" + esc(t("indicative")) + "</p>" +
      "<p>" + esc(data.attribution || "") + "</p>" +
      "<p>" + esc(data.geometry_attribution || "") + "</p>" +
      "<p><a href=\"" + esc(data.source_url) + "\">" + esc(t("source")) + "</a> · " +
      "<a href=\"api/latest.json\">" + esc(t("api")) + "</a> · " +
      "<a href=\"api/meta.json\">meta.json</a> · " +
      "<a href=\"https://github.com/zkalinin41-png/netcongestie-nl/blob/main/docs/SOURCES.md\">" +
      esc(t("sourcesDoc")) + "</a></p>" +
      "<p>Map data &copy; OpenStreetMap contributors. Leaflet 1.9.4 (BSD-2-Clause).</p>";
  }

  function codeOf(point) {
    return state.dir === "af" ? point.af : point.in;
  }

  function matches(point) {
    if (state.operator !== "all" && point.op !== state.operator) return false;
    var code = codeOf(point);
    if (code === null || code === undefined) return false;
    if (state.status !== "all" && String(code) !== state.status) return false;
    if (!state.query) return true;
    var hay = (point.pc4 + " " + (point.mun || "") + " " + (point.prov || "") + " " + (point.name || "") + " " + point.op).toLowerCase();
    return hay.indexOf(state.query) !== -1;
  }

  var map = L.map("map", { scrollWheelZoom: true, zoomControl: true });
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution: "&copy; OpenStreetMap contributors",
    maxZoom: 19
  }).addTo(map);
  map.fitBounds([[50.75, 3.25], [53.55, 7.22]]);
  var renderer = L.canvas({ padding: 0.5 });
  var layer = L.layerGroup().addTo(map);

  function popup(point) {
    var code = codeOf(point);
    var counts = state.dir === "af" ? point.af_counts : point.in_counts;
    var countText = "";
    if (counts) {
      countText = Object.keys(counts).sort().map(function (key) {
        return key + ": " + counts[key];
      }).join(", ");
    }
    return (
      '<div class="popup"><h2>' + esc(point.pc4) + " · " + esc(point.op) + "</h2>" +
      "<p><strong>" + esc(t("status")[String(code)]) + "</strong></p>" +
      "<p>" + esc(t("place")) + ": " + esc(point.mun || "") + (point.prov ? ", " + esc(point.prov) : "") + "</p>" +
      "<p>" + esc(t("supply")) + ": " + esc(point.name || "") + "</p>" +
      "<p>" + esc(t("pc6")) + ": " + esc(point.n) + (countText ? " (" + esc(countText) + ")" : "") + "</p>" +
      '<p><a href="' + esc(state.data.source_url) + '">' + esc(t("source")) + "</a></p></div>"
    );
  }

  function draw() {
    layer.clearLayers();
    var shown = 0;
    var red = 0;
    var bounds = [];
    state.data.points.forEach(function (point) {
      if (!matches(point)) return;
      var code = codeOf(point);
      shown += 1;
      if (String(code) === "3") red += 1;
      bounds.push([point.lat, point.lon]);
      L.circleMarker([point.lat, point.lon], {
        renderer: renderer,
        radius: 6,
        color: "#fffdf8",
        weight: 1,
        fillColor: COLOURS[String(code)] || COLOURS["-1"],
        fillOpacity: 0.92
      }).bindPopup(popup(point)).addTo(layer);
    });
    var share = shown ? Math.round((100 * red) / shown) : 0;
    stats.innerHTML =
      '<div class="stat"><b>' + shown + '</b><span>' + esc(t("points")) + "</span></div>" +
      '<div class="stat"><b>' + share + '%</b><span>' + esc(t("redShare")) + "</span></div>" +
      (shown ? "" : "<p class=\"note\">" + esc(t("noMatch")) + "</p>");
    if (state.query && bounds.length) {
      map.fitBounds(bounds, { padding: [30, 30], maxZoom: 11 });
    }
    document.body.dataset.ready = shown > 0 ? "1" : "0";
  }

  document.getElementById("direction").addEventListener("click", function (event) {
    var button = event.target.closest("button");
    if (!button) return;
    state.dir = button.getAttribute("data-dir");
    document.querySelectorAll("#direction button").forEach(function (node) {
      node.classList.toggle("is-on", node === button);
    });
    draw();
  });
  operatorSelect.addEventListener("change", function () {
    state.operator = operatorSelect.value;
    draw();
  });
  search.addEventListener("input", function () {
    state.query = search.value.trim().toLowerCase();
    draw();
  });
  langButton.addEventListener("click", function () {
    state.lang = state.lang === "en" ? "nl" : "en";
    applyStaticText();
    updated.textContent = formatUpdated(state.data.retrieved_at);
    if (state.data.demo) banner.textContent = t("demo") + " " + (state.data.demo_note || "");
    fillOperators();
    renderLegend();
    renderCredits();
    draw();
  });

  fetch("api/map.json")
    .then(function (response) {
      if (!response.ok) throw new Error("map.json " + response.status);
      return response.json();
    })
    .then(function (data) {
      state.data = data;
      var params = new URLSearchParams(window.location.search);
      if (params.get("lang") === "nl" || params.get("lang") === "en") state.lang = params.get("lang");
      applyStaticText();
      updated.textContent = formatUpdated(data.retrieved_at);
      if (data.demo) {
        banner.hidden = false;
        banner.textContent = t("demo") + " " + (data.demo_note || "");
      }
      fillOperators();
      renderLegend();
      renderCredits();
      draw();
    })
    .catch(function (error) {
      stats.textContent = String(error);
    });
})();
