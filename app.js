// MeenVazhi front end: static, no build step, no tracking. Location never leaves the phone.
// Designed around the three questions a fisher asks before leaving harbour:
//   1) Is the sea safe today?  2) Where should I go (how far, which way, how long, how much fuel)?  3) What else is nearby?
(function () {
  "use strict";

  const T = {
    tagline: "Satellite fishing-zone advisory", pick: "Your harbour", world: "World map", myloc: "Find my nearest harbour",
    choose_opt: "Choose your harbour…",
    best: "Where to go today", best_all: "All spots near you",
    more: (n) => `Show all ${n} spots near you`, less: "Show top 3 only",
    share: "Share on WhatsApp", listen: "Listen", stop: "Stop",
    fuel_h: "Your boat (for travel time and fuel)", speed: "Speed (km/h)", lph: "Fuel (L/hour)",
    about_h: "About this advisory",
    about: "Spots are where satellites see warm and cool water meeting and plankton (chlorophyll) is rich. Fish often gather there. It is a likelihood, not a guarantee.",
    privacy: "Your location stays on your phone. No sign-up, no tracking.",
    indep: "Independent open-source project, not an official government service. Sea state comes from a weather model, not an official warning.",
    night: "Night mode", emergency: "Emergency at sea",
    layer_score: "Fish map", layer_sst: "Water temperature",
    legend: { score: ["Fewer fish", "More fish likely"], sst: ["Cooler", "Warmer"] },
    tap: "Tap the map to measure from any point",
    from_you: "From your location", picked: "From selected point", back: "Back to harbour", measure: "Measure from here",
    locating: "Finding your location…", loc_err: "Could not get your location. Allow location access or choose a harbour.",
    not_covered: (h, km) => `No harbour covered near you yet. Nearest is ${h}, ${km} km away.`,
    verdict: { safe: "Calm sea: good day to go", caution: "Moderate sea: go with care", danger: "Rough sea: stay in harbour",
      unknown: "No sea forecast: check local warnings" },
    sea_tomorrow: "Tomorrow", calm: "Calm", moderate: "Moderate", rough: "Rough", unknown: "No forecast",
    rough_note: "Rough sea at this spot. Not advised.",
    trip: (dur, litres) => `${dur} each way · ${litres} L fuel`,
    none: (h, near) => near ? `No spots within 120 km of ${h} today. The nearest is ${near} km away.` : `No spots within 120 km of ${h} today.`,
    updated: (d) => `Updated ${d}`, stale: (n) => `This advisory is ${n} days old. Satellite data may be out of date.`,
    cloudy: "Clouds hid part of the sea. Spots marked 'Cloudy, less sure' use water temperature only.",
    temp_only: "Cloudy, less sure", ban: "Seasonal fishing ban in force:", official: (a) => `Always check official ${a} advisories.`,
    meta: (d) => `Water temperature from ${fmtDate(d.sst_date)}, plankton (chlorophyll) up to ${fmtDate(d.chl_last_date)}.`,
    say: (a, from) => `Spot ${a.rank}. ${Math.round(a.distance_km)} kilometres ${dirWord(a.bearing_deg)} from ${from}. Steer ${Math.round(a.bearing_deg)} degrees. About ${dur(a.distance_km)}. ${T.chance[chance(a.score)]}. Sea ${seaWord(a)}.`,
    dirs: ["north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west"],
    error: "Could not load today's advisory. Please try again later.",
    choose_h: "Choose your harbour",
    choose_p: "Pick your harbour from the list above, tap it on the map, or press the location button to find the nearest one. Dot colours show today's sea.",
    count: (h, c) => `${h} harbours in ${c} areas worldwide`,
    score_help: "Fish score: how much better this spot looks than the rest of the sea in this area today (fronts and plankton). It is not yet a measured probability of catch.",
    chance: { high: "High fish chance", good: "Good fish chance", fair: "Fair fish chance" },
    live: (hm) => `Live · ${hm}`, saved: "Saved forecast (no signal)", now: "Now",
    water: (c) => `Water ${c}°C`, air: (c) => `Air ${c}°C`,
  };
  const LEVEL = { safe: "calm", caution: "moderate", danger: "rough", unknown: "unknown" }; // pipeline level -> label key
  const PILL = { safe: "safe", caution: "caution", danger: "danger", unknown: "" };
  const SEA_ORDER = { safe: 0, unknown: 1, caution: 2, danger: 3 };
  const SEA_COLOUR = { safe: "#15803d", caution: "#d97706", danger: "#b91c1c", unknown: "#64748b" };
  const MAX_RANGE_KM = 120, DISTANCE_PENALTY = 0.4; // keep in sync with AdvisoryConfig
  const NEAR_HARBOUR_KM = 150; // GPS further than this from every covered harbour = "not covered yet"

  const store = {
    get: (k, d) => { try { return localStorage.getItem("meenvazhi." + k) ?? d; } catch { return d; } },
    set: (k, v) => { try { localStorage.setItem("meenvazhi." + k, v); } catch { /* private mode */ } },
  };
  const S = { regions: [], harbours: [], region: null, harbour: null, data: null, origin: null, list: [], all: [], showAll: false,
    map: null, layers: {}, pins: {}, routes: null, originMarker: null, active: null };
  const $ = (s) => document.querySelector(s);
  const t = (k) => T[k];

  // ---------- helpers ----------
  const rad = (d) => (d * Math.PI) / 180;
  function haversineKm(a, b, c, d) {
    const p1 = rad(a), p2 = rad(c), h = Math.sin((p2 - p1) / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin(rad(d - b) / 2) ** 2;
    return 2 * 6371.0088 * Math.asin(Math.sqrt(h));
  }
  function bearing(a, b, c, d) {
    const p1 = rad(a), p2 = rad(c), dl = rad(d - b);
    return ((Math.atan2(Math.sin(dl) * Math.cos(p2), Math.cos(p1) * Math.sin(p2) - Math.sin(p1) * Math.cos(p2) * Math.cos(dl)) * 180) / Math.PI + 360) % 360;
  }
  function dirWord(b) { return T.dirs[Math.floor((b % 360) / 45 + 0.5) % 8]; }
  function dm(v, p, n) {
    const h = v >= 0 ? p : n; v = Math.abs(v);
    let d = Math.floor(v), m = Math.round((v - d) * 600) / 10;
    if (m >= 60) { d += 1; m = 0; }
    return `${d}°${m.toFixed(1).padStart(4, "0")}′${h}`;
  }
  // Formats for typing into a boat GPS / chartplotter (degrees + decimal minutes) and phone map apps (decimal degrees).
  function gpsDDM(lat, lon) {
    const f = (v, w, p, n) => {
      const h = v >= 0 ? p : n; v = Math.abs(v);
      let d = Math.floor(v), m = (v - d) * 60;
      if (+m.toFixed(3) >= 60) { d += 1; m = 0; }
      return `${h} ${String(d).padStart(w, "0")}°${m.toFixed(3).padStart(6, "0")}′`;
    };
    return `${f(lat, 2, "N", "S")} ${f(lon, 3, "E", "W")}`;
  }
  const gpsDec = (lat, lon) => `${lat.toFixed(5)}, ${lon.toFixed(5)}`;
  async function copyText(txt) {
    try { await navigator.clipboard.writeText(txt); return true; } catch {
      const ta = el("textarea"); ta.value = txt; ta.setAttribute("readonly", ""); ta.style.position = "fixed"; ta.style.opacity = "0";
      document.body.append(ta); ta.select(); let ok = false; try { ok = document.execCommand("copy"); } catch { /* ignore */ }
      ta.remove(); return ok;
    }
  }
  const pos = (lat, lon) => `${dm(lat, "N", "S")}  ${dm(lon, "E", "W")}`;
  function fmtDate(iso) {
    if (!iso) return "–";
    return new Date(iso + "T12:00:00").toLocaleDateString("en-GB", { day: "numeric", month: "short" });
  }
  const speed = () => +$("#speed").value || 15;
  const lph = () => +$("#lph").value || 8;
  function dur(km) {
    const mins = Math.round((km / speed()) * 60);
    return mins < 60 ? `${mins} min` : `${Math.floor(mins / 60)} h ${String(mins % 60).padStart(2, "0")} min`;
  }
  const litres = (km) => Math.round(((2 * km) / speed()) * lph());
  // Fish chance from the zone score (relative to today's sea in this area), like INCOIS's Low/Medium/High.
  const chance = (score) => (score >= 0.8 ? "high" : score >= 0.6 ? "good" : "fair");
  const level = (a) => (a.sea && a.sea[0] ? a.sea[0].level : "unknown");
  function seaWord(a) { return T[LEVEL[level(a)]]; }
  function el(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function icon(id) { const ns = "http://www.w3.org/2000/svg"; const s = document.createElementNS(ns, "svg"); const u = document.createElementNS(ns, "use"); u.setAttribute("href", "#" + id); s.append(u); return s; }

  // ---------- advisories ----------
  function harbour() { return S.data ? S.data.harbours.find((h) => h.name === S.harbour) : null; }
  function originName() { return S.origin ? (S.origin.picked ? T.picked : T.from_you) : S.harbour; }

  function computeFrom(lat, lon) {
    return S.data.zones.map((z) => {
      const km = haversineKm(lat, lon, z.lat, z.lon), b = bearing(lat, lon, z.lat, z.lon);
      return { zone_id: z.zone_id, distance_km: km, distance_nm: km / 1.852, bearing_deg: b, lat: z.lat, lon: z.lon,
        sst_c: z.sst_c, chl_mg_m3: z.chl_mg_m3, confidence: z.confidence, sea: z.sea, now: z.now, score: z.score, why: z.why,
        u: z.score * (1 - DISTANCE_PENALTY * Math.min(km / MAX_RANGE_KM, 1)) };
    });
  }
  // Same ranking as the pipeline: calm sea first, then fish score discounted by distance.
  function reachable() {
    const o = S.origin || harbour();
    if (!o) return [];
    return computeFrom(o.lat, o.lon).filter((a) => a.distance_km <= MAX_RANGE_KM)
      .sort((a, b) => (SEA_ORDER[level(a)] - SEA_ORDER[level(b)]) || (b.u - a.u)).map((a, i) => ({ ...a, rank: i + 1 }));
  }

  // ---------- live sea state (fetched in the browser each time the app opens) ----------
  // Same thresholds as meenvazhi/marine.py SeaThresholds.
  const TH = { cautionWave: 1.5, dangerWave: 2.5, cautionWind: 30, dangerWind: 45, dangerGust: 60, cautionRain: 30 };
  function classify(wave, wind, gust, rain) {
    if (wave == null && wind == null && gust == null) return "unknown";
    let lv = 0;
    if (wave != null) lv = Math.max(lv, wave >= TH.dangerWave ? 2 : wave >= TH.cautionWave ? 1 : 0);
    if (wind != null) lv = Math.max(lv, wind >= TH.dangerWind ? 2 : wind >= TH.cautionWind ? 1 : 0);
    if (gust != null && gust >= TH.dangerGust) lv = 2;
    if (rain != null && rain >= TH.cautionRain) lv = Math.max(lv, 1);
    return ["safe", "caution", "danger"][lv];
  }
  function daily(hourly, v, agg) {
    const out = {};
    (hourly.time || []).forEach((tm, i) => {
      const x = (hourly[v] || [])[i]; if (x == null) return;
      const d = tm.slice(0, 10);
      out[d] = out[d] == null ? x : agg === "sum" ? out[d] + x : Math.max(out[d], x);
    });
    return out;
  }
  const r1 = (x) => (x == null ? null : Math.round(x * 10) / 10);
  async function liveSea() {
    const d = S.data;
    const pts = [...d.harbours, ...d.zones];
    if (!pts.length) return;
    const q = `latitude=${pts.map((p) => p.lat.toFixed(3)).join(",")}&longitude=${pts.map((p) => p.lon.toFixed(3)).join(",")}&timezone=auto&forecast_days=2`;
    const get = (u) => fetch(u).then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); }).then((j) => (Array.isArray(j) ? j : [j]));
    const [marine, weather] = await Promise.all([
      get(`https://marine-api.open-meteo.com/v1/marine?${q}&hourly=wave_height&current=wave_height,sea_surface_temperature`),
      get(`https://api.open-meteo.com/v1/forecast?${q}&hourly=wind_speed_10m,wind_gusts_10m,precipitation&current=temperature_2m,wind_speed_10m,wind_gusts_10m&daily=sunrise,sunset`),
    ]);
    pts.forEach((p, i) => {
      const m = marine[i] || {}, w = weather[i] || {};
      const wave = daily(m.hourly || {}, "wave_height"), wind = daily(w.hourly || {}, "wind_speed_10m");
      const gust = daily(w.hourly || {}, "wind_gusts_10m"), rain = daily(w.hourly || {}, "precipitation", "sum");
      const dates = [...new Set([...Object.keys(wave), ...Object.keys(wind)])].sort().slice(0, 2);
      if (dates.length) {
        p.sea = dates.map((dt) => ({ date: dt, level: classify(wave[dt], wind[dt], gust[dt], rain[dt]),
          wave_m: r1(wave[dt]), wind_kmh: wind[dt] == null ? null : Math.round(wind[dt]), gust_kmh: gust[dt] == null ? null : Math.round(gust[dt]) }));
      }
      const mc = m.current || {}, wc = w.current || {};
      p.now = { water_c: r1(mc.sea_surface_temperature), wave_m: r1(mc.wave_height), air_c: r1(wc.temperature_2m),
        wind_kmh: wc.wind_speed_10m == null ? null : Math.round(wc.wind_speed_10m), time: wc.time || mc.time };
      if (w.daily && w.daily.sunrise) { p.sunrise = w.daily.sunrise[0]; p.sunset = w.daily.sunset[0]; }
    });
    S.live = { at: new Date() };
  }
  async function refreshLive() {
    const rid = S.region;
    try { await liveSea(); } catch (e) { S.live = { failed: true }; }
    if (S.region === rid && S.data) renderZones();
  }

  // ---------- render ----------
  function renderStatic() {
    document.querySelectorAll("[data-i18n]").forEach((e) => { if (typeof T[e.dataset.i18n] === "string") e.textContent = T[e.dataset.i18n]; });
    document.querySelectorAll("[data-i18n-aria]").forEach((e) => e.setAttribute("aria-label", T[e.dataset.i18nAria]));
  }

  function renderStatus() {
    const box = $("#status"); box.replaceChildren();
    const src = S.origin ? (S.list[0] || null) : harbour();
    const days = src && src.sea ? src.sea : [];
    const today = days[0] || { level: "unknown" };
    box.className = "status " + (PILL[today.level] || "");
    const head = el("div", "status-head");
    head.append(el("span", "dot"), el("span", "verdict-big", T.verdict[today.level] || T.verdict.unknown));
    if (S.live && S.live.at) head.append(el("span", "live-badge", T.live(S.live.at.toTimeString().slice(0, 5))));
    else if (S.live && S.live.failed) head.append(el("span", "muted small", T.saved));
    const facts = el("div", "status-facts");
    const fact = (ic, txt) => { const s = el("span"); s.append(icon(ic), document.createTextNode(txt)); facts.append(s); };
    const now = src && src.now;
    if (now && now.water_c != null) fact("i-thermo", `${T.now}: ${T.water(now.water_c)}${now.air_c != null ? " · " + T.air(now.air_c) : ""}`);
    if (now && now.wind_kmh != null) fact("i-wind", `${T.now}: wind ${now.wind_kmh} km/h${now.wave_m != null ? ", waves " + now.wave_m + " m" : ""}`);
    if (today.wave_m != null) fact("i-wave", `Today max: waves ${today.wave_m} m, wind ${today.wind_kmh ?? "–"} km/h`);
    if (days[1]) fact("i-info", `${T.sea_tomorrow}: ${T[LEVEL[days[1].level]]}`);
    const h = !S.origin && harbour();
    if (h && h.sunrise) fact("i-sun", `${h.sunrise.slice(11, 16)} – ${h.sunset ? h.sunset.slice(11, 16) : "–"}`);
    box.append(head, facts);
  }

  function renderZones() {
    S.all = reachable();
    S.list = S.showAll ? S.all : S.all.slice(0, 3);
    $("#best-h").textContent = S.showAll ? T.best_all : T.best;
    const ol = $("#zones"); ol.replaceChildren();
    $("#actions").hidden = !S.list.length;
    const more = $("#more");
    more.hidden = S.all.length <= 3;
    more.textContent = S.showAll ? T.less : T.more(S.all.length);
    if (!S.list.length) {
      const o = S.origin || harbour();
      const near = o && S.data.zones.length ? Math.round(Math.min(...computeFrom(o.lat, o.lon).map((a) => a.distance_km))) : null;
      ol.append(el("li", "empty", T.none(originName(), near)));
    }
    const tpl = $("#zone-tpl");
    for (const a of S.list) {
      const li = tpl.content.firstElementChild.cloneNode(true);
      const lv = level(a);
      li.classList.add("lvl-" + (PILL[lv] || "unknown"), "rank-" + a.rank);
      if (S.active === a.zone_id) li.classList.add("active");
      li.querySelector(".badge").textContent = a.rank;
      li.querySelector(".km").textContent = `${Math.round(a.distance_km)} km`;
      li.querySelector(".arrow").style.transform = `rotate(${a.bearing_deg}deg)`;
      li.querySelector(".dirtxt").textContent = `${dirWord(a.bearing_deg)} · steer ${Math.round(a.bearing_deg)}°`;
      li.querySelector(".zone-pos").textContent = `${gpsDDM(a.lat, a.lon)} · ${Math.round(a.distance_nm)} NM`;
      const ch = chance(a.score);
      const tag = el("span", "chance chance-" + ch); tag.append(icon("i-fish"), document.createTextNode(`${T.chance[ch]} · ${Math.round(a.score * 100)}/100`));
      tag.title = T.score_help;
      li.querySelector(".zone-pos").before(tag);
      const meta = li.querySelector(".zone-meta");
      const m = (ic, txt) => { const s = el("span"); s.append(icon(ic), document.createTextNode(txt)); meta.append(s); };
      m("i-fuel", T.trip(dur(a.distance_km), litres(a.distance_km)));
      if (a.sea && a.sea[0] && a.sea[0].wave_m != null) m("i-wave", `${a.sea[0].wave_m} m`);
      const wt = a.now && a.now.water_c != null ? a.now.water_c : a.sst_c;
      if (wt != null) m("i-thermo", `${wt.toFixed(1)}°C`);
      if (a.confidence !== "high") meta.append(el("span", "tag", T.temp_only));
      const pill = li.querySelector(".pill");
      pill.textContent = T[LEVEL[lv]];
      pill.className = "pill " + (PILL[lv] || "");
      if (lv === "danger") li.querySelector(".zone-main").append(el("span", "rough-note", T.rough_note));
      const btn = li.querySelector(".zone-btn");
      btn.setAttribute("aria-label", `${a.rank}. ${T.chance[ch]}. ${Math.round(a.distance_km)} km ${dirWord(a.bearing_deg)}, ${dur(a.distance_km)}, ${pos(a.lat, a.lon)}, sea ${T[LEVEL[lv]]}`);
      btn.addEventListener("click", () => focusZone(a.zone_id, true));
      for (const cb of li.querySelectorAll(".copy-btn[data-fmt]")) {
        const txt = cb.dataset.fmt === "gps" ? gpsDDM(a.lat, a.lon) : gpsDec(a.lat, a.lon);
        cb.title = txt;
        cb.addEventListener("click", async () => {
          const label = cb.querySelector("span"), was = label.textContent;
          label.textContent = (await copyText(txt)) ? `Copied: ${txt}` : txt; // if copy is blocked, show it to type in
          cb.classList.add("done"); setTimeout(() => { label.textContent = was; cb.classList.remove("done"); }, 4000);
        });
      }
      // geo: opens the phone's map / navigation app (Android); Google Maps link elsewhere.
      const nav = li.querySelector(".nav-link");
      nav.href = /Android/i.test(navigator.userAgent) ? `geo:${a.lat},${a.lon}?q=${a.lat},${a.lon}(Spot ${a.rank})`
        : `https://www.google.com/maps/search/?api=1&query=${a.lat},${a.lon}`;
      renderWhy(li.querySelector(".why-body"), a);
      ol.append(li);
    }
    renderStatus();
    renderMeta();
    drawRoutes();
  }

  // "How is this score calculated?": the real numbers behind one spot, in plain words.
  const W = { temp: 0.45, pfront: 0.25, plevel: 0.30 }; // keep in sync with ScoringConfig
  function renderWhy(box, a) {
    box.replaceChildren();
    const w = a.why || {};
    const row = (title, plain, weight, v) => {
      const r = el("div", "why-row");
      const top = el("div", "why-top");
      top.append(el("b", null, title), el("span", "why-pts", v == null ? "no data (cloud)" : `${Math.round(weight * v * 100)} of ${Math.round(weight * 100)} pts`));
      const bar = el("div", "why-bar"); const fill = el("i"); fill.style.width = `${v == null ? 0 : Math.round(v * 100)}%`; bar.append(fill);
      r.append(top, bar, el("div", "why-plain", plain)); box.append(r);
    };
    const dT = w.temp_change_c_per_10km;
    row("Warm meets cool water", `Water temperature changes ${dT != null ? dT.toFixed(2) + " °C" : "–"} every 10 km here. Sharper change = stronger front, where fish feed.`, W.temp, w.temp_front);
    row("Edge of plankton patch", "How sharply the plankton (fish food) changes here.", W.pfront, w.plankton_front);
    row("Plankton amount", `${a.chl_mg_m3 != null ? a.chl_mg_m3.toFixed(2) : "–"} mg/m³ of chlorophyll. Best is 0.3 to 3: enough food, not a murky bloom.`, W.plevel, w.plankton_level);
    const total = el("div", "why-total");
    total.append(el("b", null, `Fish score: ${Math.round(a.score * 100)}/100`),
      el("span", null, a.confidence === "high" ? "Both satellites saw this spot." : "Clouds hid the plankton, so this score uses water temperature only."));
    box.append(total);
    const rankV = Math.round(a.score * (1 - DISTANCE_PENALTY * Math.min(a.distance_km / MAX_RANGE_KM, 1)) * 100);
    box.append(el("p", "why-note", `Ranking: calm sea comes first. Then the fish score is reduced for distance so closer spots save fuel: ${Math.round(a.score * 100)} × (1 − 0.4 × ${Math.round(a.distance_km)}/120) = ${rankV}.`));
    box.append(el("p", "why-note", "The score compares spots in this area today. It is a likelihood from satellite data, not a guarantee or a measured catch rate."));
  }

  function renderMeta() {
    const d = S.data;
    const age = Math.floor((Date.now() - new Date(d.run_date + "T00:00:00Z").getTime()) / 86400000);
    $("#updated").textContent = T.updated(fmtDate(d.run_date));
    const warn = $("#warn");
    const cloudy = S.list.some((z) => z.confidence !== "high");
    warn.hidden = !(age > 1 || cloudy);
    warn.textContent = age > 1 ? T.stale(age) : T.cloudy;
    warn.className = "alert " + (age > 1 ? "alert-danger" : "alert-info");
    const ban = $("#ban");
    ban.hidden = !inBan(d.fishing_ban);
    ban.textContent = d.fishing_ban ? `${T.ban} ${d.fishing_ban.note}` : "";
    $("#meta").textContent = T.meta(d) + (d.authority ? " " + T.official(d.authority.name) : "");
    const tel = $("#tel"); tel.replaceChildren();
    for (const e of d.emergency || []) {
      tel.append(document.createTextNode(`${e.label} `));
      const a = el("a", null, e.number); a.href = "tel:" + e.number; tel.append(a, document.createTextNode(" · "));
    }
    const from = $("#from");
    from.hidden = !S.origin;
    from.replaceChildren();
    if (S.origin) {
      from.append(icon("i-pin"), document.createTextNode(`${originName()} · ${pos(S.origin.lat, S.origin.lon)} `));
      const back = el("button", "link-btn", T.back); back.type = "button";
      back.addEventListener("click", clearOrigin); from.append(back);
    }
  }

  function inBan(b, now = new Date()) {
    if (!b) return false;
    const md = `${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}`;
    return b.start <= b.end ? md >= b.start && md <= b.end : md >= b.start || md <= b.end;
  }

  // ---------- map ----------
  // One map for the whole session: switching harbour or view only swaps the layers on it
  // (re-creating the map during a zoom animation breaks Leaflet).
  function baseMap(bounds) {
    if (!S.map) {
      const map = L.map("map", { zoomControl: false, worldCopyJump: true });
      L.control.zoom({ position: "bottomright" }).addTo(map);
      // Esri Ocean basemap: free with attribution, shows bathymetry (depth), which fishers use.
      const esri = "https://server.arcgisonline.com/ArcGIS/rest/services/Ocean/";
      S.tiles = [
        L.tileLayer(esri + "World_Ocean_Base/MapServer/tile/{z}/{y}/{x}", {
          maxZoom: 13, maxNativeZoom: 10, attribution: "Tiles © Esri — GEBCO, NOAA, Garmin, HERE and other contributors" }),
        L.tileLayer(esri + "World_Ocean_Reference/MapServer/tile/{z}/{y}/{x}", { maxZoom: 13, maxNativeZoom: 10 }),
      ];
      S.tiles.forEach((tl) => tl.addTo(map));
      S.map = map;
    }
    const map = S.map;
    map.stop(); map.closePopup(); map.off("click");
    map.eachLayer((l) => { if (!S.tiles.includes(l)) map.removeLayer(l); });
    S.layers = {}; S.pins = {}; S.originMarker = null; S.routes = null;
    map.fitBounds(bounds, { padding: [10, 10], animate: false });
    return map;
  }
  // Spots are drawn as numbered fish, coloured like their card (grey when the sea is rough there).
  function pinIcon(rank, lv, active) {
    return L.divIcon({ className: "", iconSize: [44, 31], iconAnchor: [22, 15],
      html: `<div class="fishpin rank-${rank} ${lv === "danger" ? "danger" : ""} ${active ? "active" : ""}"><svg viewBox="0 0 24 17"><use href="#i-fish"/></svg><b>${rank}</b></div>` });
  }
  function initMap(geo) {
    const d = S.data, base = `data/${S.region}/`;
    const map = baseMap(d.bounds);
    S.layers.score = L.imageOverlay(base + "score.png", d.bounds, { opacity: 0.7 });
    S.layers.sst = L.imageOverlay(base + "sst.png", d.bounds, { opacity: 0.7 });
    S.layers.zones = L.geoJSON(geo, { style: () => ({ color: "#0a2540", weight: 1, opacity: 0.35, fillColor: "#0e7c86", fillOpacity: 0.08 }), interactive: false }).addTo(map);
    S.layers.minor = L.layerGroup().addTo(map);
    for (const h of d.harbours) {
      L.marker([h.lat, h.lon], { icon: L.divIcon({ className: "", iconSize: [26, 26], iconAnchor: [13, 13],
        html: '<div class="harbour-pin"><svg><use href="#i-pin"/></svg></div>' }), title: h.name, keyboard: false })
        .bindTooltip(h.name, { direction: "top", offset: [0, -12] })
        .on("click", () => selectHarbour(S.region, h.name)).addTo(map);
    }
    map.on("click", (e) => {
      const b = el("button", "btn btn-small", T.measure); b.type = "button";
      b.addEventListener("click", () => { map.closePopup(); setOrigin(e.latlng.lat, e.latlng.lng, true); });
      const div = el("div"); div.append(el("div", "small", pos(e.latlng.lat, e.latlng.lng)), b);
      L.popup({ closeButton: true }).setLatLng(e.latlng).setContent(div).openOn(map);
    });
    applyLayerButtons();
  }

  function drawRoutes() {
    if (!S.map || !S.layers.minor) return;
    if (S.routes) S.routes.remove();
    for (const p of Object.values(S.pins)) p.remove();
    S.pins = {}; S.layers.minor.clearLayers();
    S.routes = L.layerGroup().addTo(S.map);
    const o = S.origin || harbour();
    const inList = new Set(S.list.map((a) => a.zone_id));
    for (const z of S.data.zones) {
      if (!inList.has(z.zone_id)) S.layers.minor.addLayer(L.marker([z.lat, z.lon], { icon: L.divIcon({ className: "", iconSize: [12, 12], html: '<div class="pin-minor"></div>' }), keyboard: false, interactive: false }));
    }
    const pts = o ? [[o.lat, o.lon]] : [];
    for (const a of S.list) {
      if (o && a.rank <= 3) { // routes for the top 3 only, so the map stays readable
        S.routes.addLayer(L.polyline([[o.lat, o.lon], [a.lat, a.lon]], { className: `route route-${a.rank}`, weight: 3, opacity: 0.9, dashArray: "6 8", interactive: false }));
        S.routes.addLayer(L.tooltip({ permanent: true, direction: "center", className: "route-label", interactive: false })
          .setLatLng([(o.lat + a.lat) / 2, (o.lon + a.lon) / 2]).setContent(`${Math.round(a.distance_km)} km`));
      }
      S.pins[a.zone_id] = L.marker([a.lat, a.lon], { icon: pinIcon(a.rank, level(a), S.active === a.zone_id), zIndexOffset: 1000 - a.rank, title: `${a.rank}` })
        .bindTooltip(`<b>${T.chance[chance(a.score)]} · ${Math.round(a.score * 100)}/100</b><br>${Math.round(a.distance_km)} km ${dirWord(a.bearing_deg)} · steer ${Math.round(a.bearing_deg)}° · ${dur(a.distance_km)}<br>Sea: ${seaWord(a)}`, { direction: "top", offset: [0, -14] })
        .on("click", () => focusZone(a.zone_id, false)).addTo(S.map);
      pts.push([a.lat, a.lon]);
    }
    if (S.originMarker) { S.originMarker.remove(); S.originMarker = null; }
    if (S.origin) {
      S.originMarker = L.marker([S.origin.lat, S.origin.lon], { icon: L.divIcon({ className: "", iconSize: [18, 18], html: '<div class="me-pin"></div>' }), keyboard: false }).addTo(S.map);
    }
    if (pts.length > 1) S.map.fitBounds(pts, { padding: [60, 60], maxZoom: 9 });
    else if (pts.length === 1) S.map.setView(pts[0], 8);
  }

  function focusZone(id, fromList) {
    S.active = id;
    document.querySelectorAll(".zone").forEach((li, i) => li.classList.toggle("active", !!S.list[i] && S.list[i].zone_id === id));
    for (const a of S.list) if (S.pins[a.zone_id]) S.pins[a.zone_id].setIcon(pinIcon(a.rank, level(a), a.zone_id === id));
    const a = S.list.find((x) => x.zone_id === id);
    if (a && S.map && fromList) S.map.setView([a.lat, a.lon], Math.max(S.map.getZoom(), 9));
    if (!fromList) { const li = document.querySelectorAll(".zone")[S.list.findIndex((x) => x.zone_id === id)]; if (li) li.scrollIntoView({ block: "nearest" }); }
  }

  function applyLayerButtons() {
    const mode = store.get("layer", "score");
    for (const [btn, key] of [["#heat", "score"], ["#sstbtn", "sst"]]) {
      const on = mode === key;
      $(btn).setAttribute("aria-pressed", String(on));
      if (S.map && S.layers[key]) { if (on) S.layers[key].addTo(S.map); else S.map.removeLayer(S.layers[key]); }
    }
    const lg = $("#legend"); lg.hidden = mode === "none" || !S.data; lg.classList.toggle("sst", mode === "sst");
    if (mode !== "none") { $("#leg-lo").textContent = T.legend[mode][0]; $("#leg-hi").textContent = T.legend[mode][1]; }
  }

  // ---------- origin ----------
  function setOrigin(lat, lon, picked) { S.origin = { lat, lon, picked }; S.active = null; renderZones(); }
  function clearOrigin() { S.origin = null; S.active = null; renderZones(); }
  function locate() {
    const from = $("#from");
    if (!navigator.geolocation) { from.hidden = false; from.textContent = T.loc_err; return; }
    from.hidden = false; from.textContent = T.locating;
    navigator.geolocation.getCurrentPosition((p) => {
      const { latitude: la, longitude: lo } = p.coords;
      let best = null, bestKm = Infinity;
      for (const h of S.harbours) { const km = haversineKm(la, lo, h.lat, h.lon); if (km < bestKm) { best = h; bestKm = km; } }
      if (!best) return;
      if (bestKm <= NEAR_HARBOUR_KM) selectHarbour(best.rid, best.name).then(() => setOrigin(la, lo, false));
      else { from.hidden = false; from.textContent = T.not_covered(`${best.name} (${best.state})`, Math.round(bestKm)); }
    }, () => { from.hidden = false; from.textContent = T.loc_err; }, { enableHighAccuracy: true, timeout: 20000, maximumAge: 60000 });
  }

  // ---------- share / voice ----------
  function shareText() {
    const top = harbour() && !S.origin ? harbour().sea : null;
    const lines = [`MeenVazhi · ${originName()} · ${fmtDate(S.data.run_date)}`];
    if (top && top[0]) lines.push(T.verdict[top[0].level] || T.verdict.unknown);
    for (const a of S.list) {
      lines.push(`${a.rank}) ${Math.round(a.distance_km)} km ${dirWord(a.bearing_deg)}, steer ${Math.round(a.bearing_deg)}° · ${dur(a.distance_km)} · GPS ${gpsDDM(a.lat, a.lon)} · sea ${seaWord(a)}`);
    }
    if (S.data.authority) lines.push(T.official(S.data.authority.name));
    lines.push(location.href.split("#")[0].split("?")[0]);
    return lines.join("\n");
  }
  function speak() {
    const sy = window.speechSynthesis; if (!sy) return;
    const label = $("#listen span");
    if (sy.speaking) { sy.cancel(); label.textContent = T.listen; return; }
    const src = S.origin ? S.list[0] : harbour();
    const verdict = src && src.sea && src.sea[0] ? T.verdict[src.sea[0].level] + ". " : "";
    const u = new SpeechSynthesisUtterance(verdict + S.list.slice(0, 3).map((a) => T.say(a, originName())).join(" "));
    u.lang = "en"; u.rate = 0.9; u.onend = () => { label.textContent = T.listen; };
    label.textContent = T.stop; sy.speak(u);
  }

  // ---------- harbour picker (worldwide) ----------
  function setPickerUI(on) {
    for (const s of ["#status", "#fuel-fold", ".map-ctrl", ".map-hint"]) $(s).hidden = on;
    if (on) for (const s of ["#ban", "#from", "#actions", "#more", "#warn", "#legend"]) $(s).hidden = true;
  }
  function showWorld() {
    S.data = null; S.region = null; S.harbour = null; S.origin = null; S.active = null; S.list = [];
    store.set("harbour", "");
    setPickerUI(true);
    $("#harbour").value = "";
    $("#best-h").textContent = T.choose_h;
    $("#updated").textContent = T.count(S.harbours.length, S.regions.length);
    const ol = $("#zones"); ol.replaceChildren();
    const li = el("li", "choose", T.choose_p);
    const lg = el("div", "harbour-dot-legend");
    for (const lv of ["safe", "caution", "danger"]) { const s = el("span"); const i = el("i"); i.style.background = SEA_COLOUR[lv]; s.append(i, document.createTextNode(T[LEVEL[lv]])); lg.append(s); }
    li.append(lg); ol.append(li);
    $("#tel").replaceChildren();
    if (!window.L) return;
    const map = baseMap(S.regions.flatMap((r) => r.bounds));
    for (const h of S.harbours) {
      L.circleMarker([h.lat, h.lon], { radius: 7, color: "#fff", weight: 2, fillColor: SEA_COLOUR[h.level] || SEA_COLOUR.unknown, fillOpacity: 0.95 })
        .bindTooltip(`<b>${h.name}</b>, ${h.state}<br>Sea today: ${T[LEVEL[h.level] || "unknown"]}`, { direction: "top" })
        .on("click", () => selectHarbour(h.rid, h.name)).addTo(map);
    }
  }

  // ---------- data ----------
  async function selectHarbour(rid, name) {
    store.set("harbour", `${rid}|${name}`);
    S.origin = null; S.active = null; S.showAll = false;
    if (rid !== S.region || !S.data) return loadRegion(rid, name);
    S.harbour = name; $("#harbour").value = `${rid}|${name}`;
    renderZones();
  }

  async function loadRegion(rid, name) {
    const base = `data/${rid}/`;
    const [data, geo] = await Promise.all([
      fetch(base + "latest.json", { cache: "no-cache" }).then((r) => r.json()),
      fetch(base + "zones.geojson", { cache: "no-cache" }).then((r) => r.json()),
    ]);
    S.data = data; S.region = rid;
    S.harbour = data.harbours.some((h) => h.name === name) ? name : (data.harbours[0] || {}).name;
    $("#harbour").value = `${rid}|${S.harbour}`;
    setPickerUI(false);
    $("#mapjson").href = base + "latest.json"; $("#mapgeo").href = base + "zones.geojson"; $("#mappng").href = base + "map.png";
    if (window.L) initMap(geo);
    S.live = null;
    renderStatic(); renderZones();
    refreshLive(); // replace the saved forecast with live sea state when there is signal
  }

  async function main() {
    const setTheme = (th) => { document.documentElement.dataset.theme = th; $("#theme").setAttribute("aria-pressed", th === "night"); };
    setTheme(store.get("theme", matchMedia("(prefers-color-scheme: dark)").matches ? "night" : "day"));
    $("#theme").addEventListener("click", () => { const th = document.documentElement.dataset.theme === "night" ? "day" : "night"; store.set("theme", th); setTheme(th); });
    for (const [id, def] of [["speed", 15], ["lph", 8]]) {
      const inp = $("#" + id); inp.value = store.get(id, def);
      inp.addEventListener("input", () => { store.set(id, inp.value); if (S.data) renderZones(); });
    }
    $("#myloc").addEventListener("click", locate);
    $("#worldbtn").addEventListener("click", showWorld);
    $("#more").addEventListener("click", () => { S.showAll = !S.showAll; S.active = null; renderZones(); });
    $("#listen").addEventListener("click", speak);
    if (!window.speechSynthesis) $("#listen").hidden = true;
    $("#share").addEventListener("click", () => window.open("https://wa.me/?text=" + encodeURIComponent(shareText()), "_blank", "noopener"));
    $("#heat").addEventListener("click", () => { store.set("layer", store.get("layer", "score") === "score" ? "none" : "score"); applyLayerButtons(); });
    $("#sstbtn").addEventListener("click", () => { store.set("layer", store.get("layer", "score") === "sst" ? "none" : "sst"); applyLayerButtons(); });
    renderStatic();

    const idx = await fetch("data/regions.json", { cache: "no-cache" }).then((r) => r.json());
    S.regions = idx.regions;
    S.harbours = S.regions.flatMap((r) => (r.harbours || []).map((h) => ({ ...h, rid: r.id, rname: r.name, group: r.group || "Other" })));
    // One harbour list for the whole world, grouped by area (continent, then region).
    const sel = $("#harbour");
    const ph = el("option", null, T.choose_opt); ph.value = ""; ph.disabled = true; sel.append(ph);
    const regions = [...S.regions].sort((a, b) => (a.group || "").localeCompare(b.group || "") || a.name.localeCompare(b.name));
    for (const r of regions) {
      const og = document.createElement("optgroup"); og.label = `${r.group ? r.group + " · " : ""}${r.name}`;
      for (const h of r.harbours || []) { const o = el("option", null, `${h.name} (${h.state})`); o.value = `${r.id}|${h.name}`; og.append(o); }
      sel.append(og);
    }
    sel.addEventListener("change", () => { const [rid, name] = sel.value.split("|"); if (rid) selectHarbour(rid, name); });

    setInterval(() => { if (S.data && !document.hidden) refreshLive(); }, 15 * 60 * 1000); // keep sea state live while open
    const [rid, name] = (store.get("harbour", "") || "").split("|");
    if (rid && S.harbours.some((h) => h.rid === rid && h.name === name)) await loadRegion(rid, name);
    else showWorld();
  }

  if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(() => {});
  main().catch((e) => { console.error(e); const w = $("#warn"); w.hidden = false; w.className = "alert alert-danger"; w.textContent = T.error; });
})();
