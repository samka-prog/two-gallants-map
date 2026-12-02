/* Two Gallants: MapLibre walking map.
 * Data: window.TG from data.js (written by src/export_web.py).
 * One channel per meaning: hue = character, lightness = story time (baked into
 * each route piece), line style = certainty, gold = the coin only.
 */
(() => {
  const TG = window.TG;
  const [T0, T1] = TG.tRange;
  const WASH_MAX = 0.38; // evening wash at P92; capped so the map stays readable outdoors
  const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const CERTAINTY = {
    stated: "Joyce states this",
    inferred: "inferred from the text",
    conjectural: "conjecture",
  };
  const CHAR_COLOUR = {Lenehan: "#8b0a0a", Corley: "#4a2a0c"};
  const charColour = (c) => CHAR_COLOUR[c] || "#2a8dd4";
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));

  const state = {t: T1, chapter: null, playing: false, harpOpen: false};

  const map = new maplibregl.Map({
    container: "map",
    style: "https://tiles.openfreemap.org/styles/positron",
    center: [-6.2603, 53.3420],
    zoom: 14,
    attributionControl: {compact: true},
  });
  window.tgMap = map; // handy for debugging and scripted screenshots
  map.on("error", (e) => console.error("map error:", e.error?.message || e));
  map.addControl(new maplibregl.NavigationControl({showCompass: false}), "top-right");
  map.addControl(new maplibregl.GeolocateControl({trackUserLocation: true}), "top-right");

  // ---- helpers ----------------------------------------------------------
  function boundsOf(features) {
    const b = new maplibregl.LngLatBounds();
    for (const f of features) {
      const g = f.geometry;
      (g.type === "Point" ? [g.coordinates] : g.coordinates).forEach((c) => b.extend(c));
    }
    return b;
  }
  const lerp = (a, b, f) => a + (b - a) * f;

  // ---- layers -------------------------------------------------------------
  map.on("load", () => {
    const layers = map.getStyle().layers;
    const firstSymbol = layers.find((l) => l.type === "symbol")?.id;
    for (const l of layers) {
      if (l.type === "symbol" && (/shield/.test(l.id) || /\bref\b/.test(JSON.stringify(l.layout?.["text-field"] ?? ""))))
        map.setLayoutProperty(l.id, "visibility", "none");
    }

    // Evening wash: a navy veil that thickens with story time, under the street labels
    map.addSource("wash", {type: "geojson", data: {type: "Feature", geometry: {type: "Polygon",
      coordinates: [[[-6.6, 53.1], [-5.9, 53.1], [-5.9, 53.6], [-6.6, 53.6], [-6.6, 53.1]]]}}});
    map.addLayer({id: "wash", type: "fill", source: "wash",
      paint: {"fill-color": "#1d2540", "fill-opacity": 0}}, firstSymbol);

    map.addSource("routes", {type: "geojson", data: TG.routes});
    map.addSource("ghosts", {type: "geojson", data: TG.ghosts});
    map.addSource("motifs", {type: "geojson", data: TG.motifs});
    map.addSource("sound", {type: "geojson", data: TG.sound});
    map.addSource("violins", {type: "geojson", data: TG.violins});
    map.addSource("crossings", {type: "geojson", data: TG.crossings});

    map.addLayer({id: "ghosts", type: "circle", source: "ghosts", paint: {
      "circle-radius": ["case", ["get", "building"], 8, 9],
      "circle-color": ["case", ["get", "building"], "#444", "#8a8a8a"],
      "circle-opacity": ["case", ["get", "building"], 0.15, 0.06],
      "circle-stroke-color": ["case", ["get", "building"], "#444", "#8a8a8a"],
      "circle-stroke-width": 1.5,
      "circle-stroke-opacity": 0.8,
    }});

    // Lamp light: a pale halo (not gold: gold is the coin's alone)
    map.addLayer({id: "lamp-glow", type: "circle", source: "motifs", filter: ["==", ["get", "kind"], "lamp"], paint: {
      "circle-radius": ["interpolate", ["linear"], ["zoom"], 13, 18, 17, 70],
      "circle-color": "#fff6d6", "circle-blur": 1, "circle-opacity": 0,
    }});
    map.addLayer({id: "lamp-shadow", type: "circle", source: "motifs",
      filter: ["all", ["==", ["get", "kind"], "lamp"], ["get", "shadow"]], paint: {
        "circle-radius": ["interpolate", ["linear"], ["zoom"], 13, 5, 17, 18],
        "circle-color": "#10131f", "circle-blur": 0.8, "circle-opacity": 0,
        "circle-translate": [6, 4],
      }});

    // Violin: where Joyce gives only the two ends, the area the plausible routes cover:
    // pinched at the stated places, wide where the routes spread
    map.addLayer({id: "violin-fill", type: "fill", source: "violins", paint: {"fill-color": ["get", "color"], "fill-opacity": 0.2}});
    map.addLayer({id: "violin-edge", type: "line", source: "violins",
      paint: {"line-color": ["get", "color"], "line-width": 1.2, "line-opacity": 0.7, "line-dasharray": [3, 2]}});

    const lineBase = {type: "line", source: "routes", layout: {"line-cap": "round", "line-join": "round"}};
    map.addLayer({...lineBase, id: "route-offmap", filter: ["==", ["get", "kind"], "offmap"],
      paint: {"line-color": ["get", "color"], "line-width": 3, "line-dasharray": [0.2, 2.4]}});
    map.addLayer({...lineBase, id: "route-fan", filter: ["==", ["get", "kind"], "unnarrated"],
      layout: {"line-cap": "butt", "line-join": "round"},
      paint: {"line-color": ["get", "color"], "line-width": 1.6, "line-dasharray": [3, 2.5]}});
    map.addLayer({...lineBase, id: "route-walked", filter: ["==", ["get", "kind"], "walked"],
      paint: {"line-color": ["get", "color"], "line-width": ["interpolate", ["linear"], ["zoom"], 13, 2.5, 17, 5]}});

    // Crossings: where Joyce says they crossed (ringed in ink) and where the walk crosses today (grey)
    map.addLayer({id: "crossings", type: "circle", source: "crossings", minzoom: 15, paint: {
      "circle-radius": ["case", ["==", ["get", "kind"], "story"], 6.5, 4.5],
      "circle-color": "#fff",
      "circle-stroke-color": ["case", ["==", ["get", "kind"], "story"], "#1f2430", "#8a8f99"],
      "circle-stroke-width": ["case", ["==", ["get", "kind"], "story"], 2.5, 1.5],
    }});

    // Sound: rings that travel from the harpist up Kildare Street and stop at the Green
    map.addLayer({id: "sound", type: "circle", source: "sound", paint: {
      "circle-radius": 0, "circle-color": "rgba(0,0,0,0)",
      "circle-stroke-color": "#1d2540", "circle-stroke-width": 1.4, "circle-stroke-opacity": 0,
    }});

    addMarkers();
    buildChapters();
    buildKey();
    buildTicks();
    map.on("click", "ghosts", (e) => openStop(e.features[0].properties, null));
    map.on("click", "crossings", (e) => {
      const p = e.features[0].properties;
      new maplibregl.Popup({maxWidth: "280px"}).setLngLat(e.lngLat)
        .setHTML(`<div class="xing"><b>${p.kind === "story" ? "Joyce’s crossing" : "Crossing today"}</b><br>${esc(p.label)}</div>`).addTo(map);
    });
    map.on("click", "violin-fill", (e) => {
      if (map.queryRenderedFeatures(e.point, {layers: ["crossings", "ghosts"]}).length) return;
      const p = e.features[0].properties;
      new maplibregl.Popup({maxWidth: "280px"}).setLngLat(e.lngLat)
        .setHTML(`<div class="xing"><b>Not narrated</b><br>${esc(p.label)}<br>${p.n} plausible route${p.n > 1 ? "s" : ""}: the shaded area shows where they run.</div>`).addTo(map);
    });
    for (const id of ["crossings", "violin-fill"]) {
      map.on("mouseenter", id, () => (map.getCanvas().style.cursor = "pointer"));
      map.on("mouseleave", id, () => (map.getCanvas().style.cursor = ""));
    }
    map.on("mouseenter", "ghosts", () => (map.getCanvas().style.cursor = "pointer"));
    map.on("mouseleave", "ghosts", () => (map.getCanvas().style.cursor = ""));
    for (const id of ["route-walked", "route-fan", "route-offmap"]) {
      map.on("mousemove", id, (e) => {
        const p = e.features[0].properties;
        map.getCanvas().title = `${p.char}: ${p.label}${p.kind === "unnarrated" ? " (one of several plausible routes)" : ""}`;
      });
      map.on("mouseleave", id, () => (map.getCanvas().title = ""));
    }
    setChapter(null, false);
    map.fitBounds(boundsOf(TG.stops.features), {padding: 60, duration: 0});
    setTime(state.t);
    requestAnimationFrame(animate);
  });

  // ---- markers -----------------------------------------------------------
  const stopMarkers = [];
  let harpMarker, coinMarker;

  function addMarkers() {
    const seen = [];
    for (const f of TG.stops.features) {
      const p = f.properties;
      const outer = document.createElement("div");
      const el = outer.appendChild(document.createElement("div"));
      el.className = "stop";
      const n = p.colors.length;
      el.style.background = `linear-gradient(90deg, ${p.colors.map((c, i) => `${c} ${(i * 100) / n}% ${((i + 1) * 100) / n}%`).join(",")})`;
      el.textContent = p.n;
      el.title = `${p.n}. ${p.place}`;
      el.addEventListener("click", (e) => { e.stopPropagation(); openStop(p, f); });
      // stops at the same spot sit side by side
      const key = f.geometry.coordinates.map((c) => c.toFixed(4)).join();
      const k = seen.filter((s) => s === key).length;
      seen.push(key);
      const m = new maplibregl.Marker({element: outer, offset: [k * 20, 0]}).setLngLat(f.geometry.coordinates).addTo(map);
      stopMarkers.push({m, el, p});
    }
    for (const f of TG.motifs.features) {
      const p = f.properties;
      if (p.kind !== "harp" && p.kind !== "coin") continue;
      const outer = document.createElement("div");
      const el = outer.appendChild(document.createElement("div"));
      el.className = p.kind;
      if (p.kind === "harp") el.textContent = "♪";
      el.title = p.kind === "harp" ? "The harpist: “Silent, O Moyle” [P53]" : "A small gold coin [P92]";
      el.addEventListener("click", (e) => { e.stopPropagation(); openMotif(p); });
      const m = new maplibregl.Marker({element: outer, offset: p.kind === "harp" ? [-26, -22] : [16, -16]})
        .setLngLat(f.geometry.coordinates).addTo(map);
      if (p.kind === "harp") harpMarker = {el, p}; else coinMarker = {el, p};
    }
  }

  // ---- time ---------------------------------------------------------------
  const slider = document.getElementById("t");
  slider.addEventListener("input", () => { stopPlay(); setTime(+slider.value); });

  function setTime(t) {
    state.t = t;
    slider.value = t;
    const f = (t - T0) / (T1 - T0);
    if (!map.getLayer("wash")) return;
    map.setPaintProperty("wash", "fill-opacity", lerp(0, WASH_MAX, f));
    const past = ["<=", ["get", "t"], t + 0.01];
    map.setPaintProperty("route-walked", "line-opacity", ["case", past, 0.92, 0.1]);
    map.setPaintProperty("route-fan", "line-opacity", ["case", past, 0.75, 0.08]);
    map.setPaintProperty("violin-fill", "fill-opacity", ["case", past, 0.2, 0.04]);
    map.setPaintProperty("violin-edge", "line-opacity", ["case", past, 0.7, 0.12]);
    map.setPaintProperty("crossings", "circle-opacity", ["case", past, 1, 0.25]);
    map.setPaintProperty("crossings", "circle-stroke-opacity", ["case", past, 1, 0.25]);
    map.setPaintProperty("route-offmap", "line-opacity", ["case", past, 0.6, 0.07]);
    map.setPaintProperty("lamp-glow", "circle-opacity", ["case", ["<=", ["get", "t"], t + 0.01], 0.85, 0]);
    map.setPaintProperty("lamp-shadow", "circle-opacity", ["case", ["<=", ["get", "t"], t + 0.01], 0.55, 0]);
    for (const s of stopMarkers) s.el.classList.toggle("future", s.p.t > t + 0.01);
    if (coinMarker) coinMarker.el.classList.toggle("unseen", t < coinMarker.p.t - 0.01);
    if (harpMarker) harpMarker.el.classList.toggle("unseen", t < harpMarker.p.t - 0.01);
    updateMoon(t);
    updateNow(t);
  }

  function updateMoon(t) {
    const moon = document.getElementById("moon");
    // Joyce shows the moon at P16 and, nearly veiled, at P31; we keep it up until the clock at P42
    moon.hidden = !(t >= 16 && t < 42);
    moon.classList.toggle("veiled", t >= 31);
  }
  document.getElementById("moon").addEventListener("click", () => {
    openMotif({kind: "moon", ...TG.text[state.t >= 31 ? "moon_veiled" : "moon"]});
  });

  function updateNow(t) {
    const now = document.getElementById("now");
    const active = activeSound(t);
    let html;
    if (active) {
      const tx = TG.text[active.key];
      html = `<b>[P${tx.para}]</b> “${esc(tx.quote)}”`;
    } else if (t >= 92) {
      html = `<b>[P92]</b> “A small gold coin shone in the palm.”`;
    } else {
      const last = [...TG.stops.features].reverse().find((f) => f.properties.t <= t + 0.01);
      html = last ? `<b>[P${last.properties.para}] ${last.properties.n}. ${esc(last.properties.place)}</b>`
                  : `<b>[P1]</b> “${esc(TG.text.evening.quote)}”`;
      if (t < 16) html = `<b>[P1]</b> “${esc(TG.text.evening.quote)}”`;
    }
    now.innerHTML = html;
  }

  // ---- sound animation ---------------------------------------------------
  const soundGroups = (() => {
    const g = {};
    for (const f of TG.sound.features) g[f.properties.key] ??= f.properties;
    return Object.values(g);
  })();
  function activeSound(t) {
    return soundGroups.find((g) => t >= g.t0 && t < g.t1);
  }

  function animate(ms) {
    if (map.getLayer("sound")) {
      const act = activeSound(state.t);
      const showKey = act ? act.key : state.harpOpen ? "silence" : null;
      if (!showKey) {
        map.setPaintProperty("sound", "circle-stroke-opacity", 0);
      } else {
        const phase = reduceMotion ? 0.5 : (ms / 2600) % 1;
        // a ring's life: born at the harpist, carried up the street (d = 0 → 1), fading as it goes
        const local = ["%", ["+", phase + 1, ["*", -0.85, ["get", "d"]]], 1];
        map.setFilter("sound", ["==", ["get", "key"], showKey]);
        map.setPaintProperty("sound", "circle-radius", ["+", 3, ["*", 16, local]]);
        map.setPaintProperty("sound", "circle-stroke-opacity",
          ["*", ["get", "strength"], ["-", 1, local], ["-", 1, ["*", 0.65, ["get", "d"]]]]);
      }
    }
    if (state.playing) {
      state.t = Math.min(T1, state.t + 0.04);
      setTime(state.t);
      if (state.t >= T1) stopPlay();
    }
    requestAnimationFrame(animate);
  }

  const playBtn = document.getElementById("play");
  playBtn.addEventListener("click", () => {
    if (state.playing) return stopPlay();
    if (state.t >= T1) setTime(T0);
    state.playing = true;
    playBtn.textContent = "❚❚";
    playBtn.setAttribute("aria-label", "Pause");
  });
  function stopPlay() {
    state.playing = false;
    playBtn.textContent = "▶";
    playBtn.setAttribute("aria-label", "Play the story");
  }

  // ---- chapters -----------------------------------------------------------
  function chapterRange(i) {
    const ts = TG.routes.features.filter((f) => f.properties.chapter === i).map((f) => f.properties.t);
    const st = TG.stops.features.filter((f) => f.properties.chapter === i).map((f) => f.properties.t);
    return [Math.min(...ts, ...st), Math.max(...st)];
  }

  function buildChapters() {
    const nav = document.getElementById("chapters");
    const all = document.createElement("button");
    all.textContent = "Whole walk";
    all.addEventListener("click", () => setChapter(null));
    nav.append(all);
    TG.chapters.forEach((c, i) => {
      const b = document.createElement("button");
      b.innerHTML = `${esc(c.name)} <small>${c.km} km · ${c.minutes} min</small>`;
      b.addEventListener("click", () => setChapter(i));
      nav.append(b);
    });
  }

  function setChapter(i, fly = true) {
    state.chapter = i;
    [...document.querySelectorAll("#chapters button")].forEach((b, k) =>
      b.setAttribute("aria-pressed", String(k === (i === null ? 0 : i + 1))));
    const chap = i === null ? true : ["==", ["get", "chapter"], i];
    map.setFilter("route-offmap", ["all", ["==", ["get", "kind"], "offmap"], chap]);
    map.setFilter("route-fan", ["all", ["==", ["get", "kind"], "unnarrated"], chap]);
    map.setFilter("route-walked", ["all", ["==", ["get", "kind"], "walked"], chap]);
    for (const id of ["violin-fill", "violin-edge", "crossings"]) map.setFilter(id, chap === true ? null : chap);
    for (const s of stopMarkers) s.el.classList.toggle("hidden", i !== null && s.p.chapter !== i);
    if (!fly) return;
    if (i === null) {
      map.fitBounds(boundsOf(TG.stops.features), {padding: 60});
      setTime(T1);
    } else {
      const feats = TG.routes.features.filter((f) => f.properties.chapter === i && f.properties.kind !== "offmap");
      map.fitBounds(boundsOf(feats), {padding: {top: 90, bottom: 130, left: 40, right: 40}, maxZoom: 17});
      setTime(chapterRange(i)[1]);
    }
  }

  // ---- ticks and key -------------------------------------------------------
  function buildTicks() {
    const ticks = document.getElementById("ticks");
    for (const c of TG.clocks) {
      const s = document.createElement("span");
      s.style.left = `${((c.t - T0) / (T1 - T0)) * 100}%`;
      s.textContent = c.t === 92 ? "●" : `P${c.t}`;
      s.title = c.label;
      if (c.t === 92) s.className = "coin";
      s.addEventListener("click", () => { stopPlay(); setTime(c.t); });
      ticks.append(s);
    }
  }

  function buildKey() {
    const ramp = (name, label) => `<div class="row"><span class="who">${label}</span>
      <span class="ramp" style="background:linear-gradient(90deg,${TG.ramps[name][0]},${TG.ramps[name][1]})"></span></div>`;
    const line = (dash, cap = "butt") => `<svg width="34" height="8"><line x1="2" y1="4" x2="32" y2="4" stroke="#555"
      stroke-width="3" stroke-linecap="${cap}" stroke-dasharray="${dash}"/></svg>`;
    const woman = Object.keys(TG.ramps).find((k) => k !== "Lenehan" && k !== "Corley");
    document.getElementById("key-body").innerHTML = `
      <div class="small">Colour darkens as the story goes on, [P1] → [P92]</div>
      ${ramp("Lenehan", "Lenehan")}${ramp("Corley", "Corley")}${ramp(woman, "the young woman")}
      <hr>
      <div class="row">${line("0")}<span>walk Joyce narrates</span></div>
      <div class="row"><svg width="34" height="18"><path d="M2 9 C10 1 24 1 32 9 C24 17 10 17 2 9Z" fill="#c0392b" fill-opacity=".2" stroke="#c0392b" stroke-dasharray="3 2"/><path d="M2 9 C12 4 22 4 32 9 M2 9 L32 9" fill="none" stroke="#c0392b" stroke-width="1.2" stroke-dasharray="3 2.5"/></svg><span>not narrated: the routes they could have taken (violin)</span></div>
      <div class="row">${line("1 6", "round")}<span>unseen, off the map</span></div>
      <div class="row"><svg width="34" height="18"><circle cx="17" cy="9" r="7" fill="#8a8a8a" fill-opacity=".08" stroke="#8a8a8a" stroke-width="1.5"/></svg><span>place only mentioned</span></div>
      <div class="row"><svg width="34" height="18"><circle cx="11" cy="9" r="5.5" fill="#fff" stroke="#1f2430" stroke-width="2.5"/><circle cx="26" cy="9" r="4" fill="#fff" stroke="#8a8f99" stroke-width="1.5"/></svg><span>where Joyce has them cross · a crossing today (zoom in, tap)</span></div>
      <hr>
      <div class="row"><svg width="34" height="22"><circle cx="17" cy="11" r="10" fill="#fff6d6" stroke="#e8dcae"/></svg><span>a lamp in the text</span></div>
      <div class="row"><svg width="34" height="22"><circle cx="17" cy="11" r="5" fill="none" stroke="#1d2540"/><circle cx="17" cy="11" r="9" fill="none" stroke="#1d2540" opacity=".4"/></svg><span>the harp’s music, carried up the street</span></div>
      <div class="row"><svg width="34" height="22"><circle cx="17" cy="11" r="7" fill="#c9971c"/></svg><span>the coin: the only gold on the map</span></div>
      <div class="small">The map darkens with the evening. Drag the timeline or press ▶.</div>`;
    if (innerWidth >= 1100) document.getElementById("key").open = true;
  }

  // ---- stop card -----------------------------------------------------------
  const card = document.getElementById("card");
  const cardBody = document.getElementById("card-body");
  card.querySelector(".close").addEventListener("click", closeCard);
  map.on("click", (e) => {
    if (!map.queryRenderedFeatures(e.point, {layers: ["ghosts"]}).length) closeCard();
  });
  function closeCard() { card.hidden = true; state.harpOpen = false; }

  const MOTIFS_AT = {S13: ["harp"], S29: ["lamp"], S31b: ["lamp", "coin"]};
  const MOTIF_LABEL = {harp: "♪ the harp", lamp: "a lamp", coin: "the coin"};

  function readingsHtml(id) {
    const list = TG.readings[id];
    if (!list?.length) return "";
    return `<details><summary>Critics’ reading (${list.length})</summary>${list.map((r) => `
      <div class="reading"><div class="theme">${esc(r.theme)}</div><p>${esc(r.claim)}</p>
      <div class="by">${esc(r.critic)} · <a href="${esc(r.url)}" target="_blank" rel="noopener">read the post ↗</a>
      ${r.checked === "summary" ? `<span class="warn"> · from a summary, not yet checked against the post</span>` : ""}</div></div>`).join("")}
      <p class="notes">A critic’s interpretation, not part of Joyce’s text.</p></details>`;
  }

  const STOP_BY_ID = Object.fromEntries(TG.stops.features.map((f) => [f.properties.id, f.properties]));
  function walkHtml(id) {
    const legs = TG.legs.filter((l) => l.a === id);
    if (!legs.length) return "";
    const who = (cs) => cs.map((c) => `<i style="background:${charColour(c)}"></i>${esc(c)}`).join(" ");
    const body = legs.map((l) => {
      const to = STOP_BY_ID[l.b];
      const head = `<div class="leg-head">${who(l.chars)} → ${to ? `${to.n}. ${esc(to.place)}` : esc(l.b)}</div>`;
      if (l.kind === "walked") {
        return `${head}<div class="leg-label">${esc(l.label)}</div><ol>${l.steps.map((s) => `<li>${esc(s)}</li>`).join("")}</ol>`;
      }
      if (l.kind === "unnarrated") {
        const lo = Math.min(...l.m), hi = Math.max(...l.m);
        return `${head}<p class="leg-label">Joyce doesn’t say which way. The shaded violin shows ${l.n} plausible route${l.n > 1 ? "s" : ""}
          (${lo === hi ? lo : `${lo}–${hi}`} m). The most direct goes by ${esc(l.streets.join(", "))}.</p>`;
      }
      return `${head}<p class="leg-label">${esc(l.label)}: not walkable.</p>`;
    }).join("");
    return `<details class="walk" open><summary>Walk on</summary>${body}</details>`;
  }

  function openStop(p, f) {
    const chars = typeof p.characters === "string" ? JSON.parse(p.characters) : p.characters;
    const colors = typeof p.colors === "string" ? JSON.parse(p.colors) : p.colors;
    const motifs = MOTIFS_AT[p.id] || [];
    const num = p.n ? `<span class="num" style="background:${colors?.at(-1) || "#555"}">${p.n}</span>` : "";
    cardBody.innerHTML = `
      <h2>${num}${esc(p.place)}</h2>
      <div class="who">${chars.map((c) => `<span><i style="background:${charColour(c)}"></i>${esc(c)}</span>`).join("")}
        ${p.n ? "" : `<span>· ${esc(p.status)}</span>`}</div>
      ${p.quote ? `<blockquote>“${esc(p.quote)}” <span class="para">[P${p.para}]</span></blockquote>` : ""}
      <div class="facts">
        <span class="chip ${esc(p.certainty)}">${esc(CERTAINTY[p.certainty] || p.certainty)}</span>
        <span class="chip">precision: ${esc(p.precision)}</span>
        ${p.story_time ? `<span class="chip">${esc(p.story_time)}</span>` : ""}
        ${motifs.map((m) => `<span class="chip motif ${m === "coin" ? "gold" : ""}" data-motif="${m}">${MOTIF_LABEL[m]}</span>`).join("")}
      </div>
      ${walkHtml(p.id)}
      ${readingsHtml(p.id)}
      <details><summary>Mapping notes</summary><p class="notes">${esc(p.position)}</p><p class="notes">${esc(p.note)}</p></details>`;
    cardBody.querySelectorAll("[data-motif]").forEach((el) => el.addEventListener("click", () => {
      const m = TG.motifs.features.find((x) => x.properties.kind === el.dataset.motif && x.properties.stop === p.id);
      if (m) openMotif(m.properties);
    }));
    card.hidden = false;
    state.harpOpen = p.id === "S13";
    if (f && p.t !== undefined && p.t > state.t) setTime(p.t);
  }

  function openMotif(p) {
    const title = {harp: "The harpist in Kildare Street", coin: "The coin", lamp: "A lamp", moon: "The moon"}[p.kind] || "";
    const note = {
      harp: "On the map, rings carry the tune up Kildare Street and stop at the Green, where “the noise of trams, the lights and the crowd released them from their silence” [P54]. It comes back to Lenehan on Merrion Square [P72].",
      coin: "The last image of the story, and the only gold on the map. Joyce never says outright where it came from, but the story makes it plain. At the Baggot Street house the young woman goes down into the area; then “a woman” comes out of the hall-door, runs down the front steps to Corley and back up, his broad figure hiding her for a few seconds [P83]. Minutes later the coin is in his palm. She is not named and nothing is shown passing between them, yet the reading is unavoidable: she brought him money, most likely from the house where she works. This is the story’s tragedy: the “gallantry” ends in a servant girl giving money that is probably not hers to a man who has only been using her.",
      lamp: "Lamps mentioned in the text are drawn as pools of pale light.",
      moon: "Lenehan watches the moon while Corley eyes the passing girls [P16]; at [P31] Corley gazes at it too, “now nearly veiled”.",
    }[p.kind];
    cardBody.innerHTML = `<h2>${title}</h2>
      <blockquote>“${esc(p.quote)}” <span class="para">[P${p.para}]</span></blockquote>
      <p class="notes">${note}</p>
      ${p.stop ? readingsHtml(p.stop) : ""}`;
    card.hidden = false;
    state.harpOpen = p.kind === "harp";
  }
})();
