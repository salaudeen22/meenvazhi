// MeenVazhi front end: static, no build step, no tracking. Location never leaves the phone.
(function () {
  "use strict";

  // Malayalam and Kannada strings are drafts and need native-speaker review before launch (see README).
  const I18N = {
    en: {
      tagline: "Satellite fishing-zone advisory", region: "Region", pick: "Departure harbour", myloc: "Use my location",
      best: "Today's best zones", share: "Share on WhatsApp", listen: "Listen", stop: "Stop",
      fuel_h: "Your boat (for fuel estimate)", speed: "Speed (km/h)", lph: "Fuel (L/hour)", price: "Fuel price / L",
      about_h: "About this advisory",
      about: "Zones are where satellites see warm and cool water meeting and plankton (chlorophyll) is rich. Fish often gather there. It is a likelihood, not a guarantee.",
      privacy: "Your location stays on your phone. No sign-up, no tracking.", indep: "Independent open-source project, not an official government service. Sea state comes from a weather model, not an official warning.", night: "Night mode",
      emergency: "Emergency at sea", layer_score: "Fish likelihood", layer_sst: "Sea temperature", low: "Low", high_l: "High",
      tap: "Tap the map to measure from any point",
      from_you: "From your location", picked: "From selected point", back: "Back to harbour", measure: "Measure from here",
      locating: "Finding your location…", loc_err: "Could not get your location. Allow location access or choose a harbour.",
      sea_today: "Sea today", sea_tomorrow: "Tomorrow", calm: "Calm", moderate: "Moderate", rough: "Rough", unknown: "No forecast",
      forecast: "forecast", rough_note: "Rough sea forecast. Not advised.",
      round_trip: "round trip",
      none: (h, near) => near ? `No zones within 120 km of ${h} today. Nearest zone is ${near} km away.` : `No zones within 120 km of ${h} today.`,
      updated: (d) => `Updated ${d}`, stale: (n) => `This advisory is ${n} days old. Satellite data may be out of date.`,
      cloudy: "Clouds hid part of the sea. Zones marked 'temperature only' have lower confidence.",
      temp_only: "temperature only", ban: "Seasonal fishing ban in force:", official: (a) => `Always check official ${a} advisories.`,
      meta: (d) => `Sea temperature from ${fmtDate(d.sst_date)}, chlorophyll up to ${fmtDate(d.chl_last_date)}.`,
      say: (a, from) => `Zone ${a.rank}. ${Math.round(a.distance_km)} kilometres ${dirWord(a.bearing_deg)} from ${from}. Bearing ${Math.round(a.bearing_deg)} degrees. Sea ${seaWord(a)}.`,
      dirs: ["north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west"],
      error: "Could not load today's advisory. Please try again later.",
    },
    ml: {
      tagline: "ഉപഗ്രഹ മത്സ്യബന്ധന മേഖല വിവരം", region: "പ്രദേശം", pick: "പുറപ്പെടുന്ന തുറമുഖം", myloc: "എന്റെ സ്ഥാനം ഉപയോഗിക്കുക",
      best: "ഇന്നത്തെ മികച്ച മേഖലകൾ", share: "വാട്ട്സ്ആപ്പിൽ പങ്കിടുക", listen: "കേൾക്കുക", stop: "നിർത്തുക",
      fuel_h: "നിങ്ങളുടെ ബോട്ട് (ഇന്ധന കണക്ക്)", speed: "വേഗം (കി.മീ/മ)", lph: "ഇന്ധനം (ലി/മ)", price: "ഇന്ധന വില / ലി",
      about_h: "ഈ വിവരത്തെക്കുറിച്ച്",
      about: "ചൂടുള്ളതും തണുത്തതുമായ വെള്ളം ചേരുന്നതും പ്ലവകങ്ങൾ (ക്ലോറോഫിൽ) കൂടുതലുള്ളതുമായ സ്ഥലങ്ങളാണ് മേഖലകൾ. മത്സ്യം അവിടെ കൂടാൻ സാധ്യതയുണ്ട്; ഉറപ്പല്ല.",
      privacy: "നിങ്ങളുടെ സ്ഥാനം ഫോണിൽ തന്നെ നിൽക്കും. രജിസ്ട്രേഷനോ ട്രാക്കിങ്ങോ ഇല്ല.", indep: "ഇത് ഒരു സ്വതന്ത്ര ഓപ്പൺ സോഴ്സ് പദ്ധതിയാണ്, ഔദ്യോഗിക സർക്കാർ സേവനമല്ല. കടൽ നില കാലാവസ്ഥാ മാതൃകയിൽ നിന്നുള്ളതാണ്, ഔദ്യോഗിക മുന്നറിയിപ്പല്ല.", night: "രാത്രി മോഡ്",
      emergency: "കടലിൽ അടിയന്തരാവസ്ഥ", layer_score: "മത്സ്യ സാധ്യത", layer_sst: "കടൽ താപനില", low: "കുറവ്", high_l: "കൂടുതൽ",
      tap: "മാപ്പിൽ തൊട്ട് ഏത് സ്ഥലത്തുനിന്നും അളക്കാം",
      from_you: "നിങ്ങളുടെ സ്ഥാനത്തു നിന്ന്", picked: "തിരഞ്ഞെടുത്ത സ്ഥലത്തു നിന്ന്", back: "തുറമുഖത്തേക്ക് മടങ്ങുക", measure: "ഇവിടെ നിന്ന് അളക്കുക",
      locating: "സ്ഥാനം കണ്ടെത്തുന്നു…", loc_err: "സ്ഥാനം കണ്ടെത്താനായില്ല. അനുമതി നൽകുക അല്ലെങ്കിൽ തുറമുഖം തിരഞ്ഞെടുക്കുക.",
      sea_today: "ഇന്ന് കടൽ", sea_tomorrow: "നാളെ", calm: "ശാന്തം", moderate: "ഇടത്തരം", rough: "പ്രക്ഷുബ്ധം", unknown: "പ്രവചനമില്ല",
      forecast: "പ്രവചനം", rough_note: "പ്രക്ഷുബ്ധമായ കടൽ പ്രവചനം. പോകരുത്.",
      round_trip: "പോയി വരാൻ",
      none: (h, near) => near ? `ഇന്ന് ${h} ന് 120 കി.മീ ഉള്ളിൽ മേഖലകളില്ല. ഏറ്റവും അടുത്തത് ${near} കി.മീ.` : `ഇന്ന് ${h} ന് 120 കി.മീ ഉള്ളിൽ മേഖലകളില്ല.`,
      updated: (d) => `പുതുക്കിയത് ${d}`, stale: (n) => `ഈ വിവരം ${n} ദിവസം പഴയതാണ്.`,
      cloudy: "മേഘങ്ങൾ കാരണം ചില മേഖലകൾ താപനില മാത്രം അടിസ്ഥാനമാക്കിയാണ്.",
      temp_only: "താപനില മാത്രം", ban: "മത്സ്യബന്ധന നിരോധനം നിലവിലുണ്ട്:", official: (a) => `ഔദ്യോഗിക ${a} മുന്നറിയിപ്പുകൾ എപ്പോഴും പരിശോധിക്കുക.`,
      meta: (d) => `കടൽ താപനില ${fmtDate(d.sst_date)}, ക്ലോറോഫിൽ ${fmtDate(d.chl_last_date)} വരെ.`,
      say: (a, from) => `മേഖല ${a.rank}. ${from} ${Math.round(a.distance_km)} കിലോമീറ്റർ ${dirWord(a.bearing_deg)}. ദിശ ${Math.round(a.bearing_deg)} ഡിഗ്രി. കടൽ ${seaWord(a)}.`,
      dirs: ["വടക്ക്", "വടക്കുകിഴക്ക്", "കിഴക്ക്", "തെക്കുകിഴക്ക്", "തെക്ക്", "തെക്കുപടിഞ്ഞാറ്", "പടിഞ്ഞാറ്", "വടക്കുപടിഞ്ഞാറ്"],
      error: "ഇന്നത്തെ വിവരം ലോഡ് ചെയ്യാനായില്ല. പിന്നീട് ശ്രമിക്കുക.",
    },
    kn: {
      tagline: "ಉಪಗ್ರಹ ಮೀನುಗಾರಿಕೆ ವಲಯ ಸಲಹೆ", region: "ಪ್ರದೇಶ", pick: "ಹೊರಡುವ ಬಂದರು", myloc: "ನನ್ನ ಸ್ಥಳವನ್ನು ಬಳಸಿ",
      best: "ಇಂದಿನ ಉತ್ತಮ ವಲಯಗಳು", share: "ವಾಟ್ಸಾಪ್‌ನಲ್ಲಿ ಹಂಚಿಕೊಳ್ಳಿ", listen: "ಕೇಳಿ", stop: "ನಿಲ್ಲಿಸಿ",
      fuel_h: "ನಿಮ್ಮ ದೋಣಿ (ಇಂಧನ ಅಂದಾಜು)", speed: "ವೇಗ (ಕಿ.ಮೀ/ಗಂ)", lph: "ಇಂಧನ (ಲೀ/ಗಂ)", price: "ಇಂಧನ ಬೆಲೆ / ಲೀ",
      about_h: "ಈ ಸಲಹೆಯ ಬಗ್ಗೆ",
      about: "ಬೆಚ್ಚಗಿನ ಮತ್ತು ತಂಪಾದ ನೀರು ಸೇರುವ ಹಾಗೂ ಪ್ಲವಕ (ಕ್ಲೋರೋಫಿಲ್) ಹೆಚ್ಚಿರುವ ಸ್ಥಳಗಳು ವಲಯಗಳು. ಮೀನು ಅಲ್ಲಿ ಸೇರುವ ಸಾಧ್ಯತೆ ಇದೆ; ಖಚಿತವಲ್ಲ.",
      privacy: "ನಿಮ್ಮ ಸ್ಥಳ ನಿಮ್ಮ ಫೋನ್‌ನಲ್ಲೇ ಇರುತ್ತದೆ. ನೋಂದಣಿ ಇಲ್ಲ, ಟ್ರ್ಯಾಕಿಂಗ್ ಇಲ್ಲ.", indep: "ಇದು ಸ್ವತಂತ್ರ ಮುಕ್ತ-ಮೂಲ ಯೋಜನೆ, ಅಧಿಕೃತ ಸರ್ಕಾರಿ ಸೇವೆಯಲ್ಲ. ಸಮುದ್ರ ಸ್ಥಿತಿ ಹವಾಮಾನ ಮಾದರಿಯಿಂದ ಬಂದದ್ದು, ಅಧಿಕೃತ ಎಚ್ಚರಿಕೆಯಲ್ಲ.", night: "ರಾತ್ರಿ ಮೋಡ್",
      emergency: "ಸಮುದ್ರದಲ್ಲಿ ತುರ್ತು", layer_score: "ಮೀನು ಸಾಧ್ಯತೆ", layer_sst: "ಸಮುದ್ರ ತಾಪಮಾನ", low: "ಕಡಿಮೆ", high_l: "ಹೆಚ್ಚು",
      tap: "ನಕ್ಷೆಯಲ್ಲಿ ಸ್ಪರ್ಶಿಸಿ ಯಾವುದೇ ಸ್ಥಳದಿಂದ ಅಳೆಯಿರಿ",
      from_you: "ನಿಮ್ಮ ಸ್ಥಳದಿಂದ", picked: "ಆಯ್ಕೆ ಮಾಡಿದ ಸ್ಥಳದಿಂದ", back: "ಬಂದರಿಗೆ ಹಿಂತಿರುಗಿ", measure: "ಇಲ್ಲಿಂದ ಅಳೆಯಿರಿ",
      locating: "ಸ್ಥಳ ಹುಡುಕಲಾಗುತ್ತಿದೆ…", loc_err: "ಸ್ಥಳ ಪತ್ತೆಯಾಗಲಿಲ್ಲ. ಅನುಮತಿ ನೀಡಿ ಅಥವಾ ಬಂದರನ್ನು ಆಯ್ಕೆಮಾಡಿ.",
      sea_today: "ಇಂದು ಸಮುದ್ರ", sea_tomorrow: "ನಾಳೆ", calm: "ಶಾಂತ", moderate: "ಮಧ್ಯಮ", rough: "ಪ್ರಕ್ಷುಬ್ಧ", unknown: "ಮುನ್ಸೂಚನೆ ಇಲ್ಲ",
      forecast: "ಮುನ್ಸೂಚನೆ", rough_note: "ಪ್ರಕ್ಷುಬ್ಧ ಸಮುದ್ರದ ಮುನ್ಸೂಚನೆ. ಹೋಗಬೇಡಿ.",
      round_trip: "ಹೋಗಿ ಬರಲು",
      none: (h, near) => near ? `ಇಂದು ${h} ನಿಂದ 120 ಕಿ.ಮೀ ಒಳಗೆ ವಲಯಗಳಿಲ್ಲ. ಹತ್ತಿರದ ವಲಯ ${near} ಕಿ.ಮೀ.` : `ಇಂದು ${h} ನಿಂದ 120 ಕಿ.ಮೀ ಒಳಗೆ ವಲಯಗಳಿಲ್ಲ.`,
      updated: (d) => `ನವೀಕರಿಸಲಾಗಿದೆ ${d}`, stale: (n) => `ಈ ಸಲಹೆ ${n} ದಿನ ಹಳೆಯದು.`,
      cloudy: "ಮೋಡಗಳಿಂದಾಗಿ ಕೆಲವು ವಲಯಗಳು ತಾಪಮಾನವನ್ನು ಮಾತ್ರ ಆಧರಿಸಿವೆ.",
      temp_only: "ತಾಪಮಾನ ಮಾತ್ರ", ban: "ಮೀನುಗಾರಿಕೆ ನಿಷೇಧ ಜಾರಿಯಲ್ಲಿದೆ:", official: (a) => `ಅಧಿಕೃತ ${a} ಸಲಹೆಗಳನ್ನು ಯಾವಾಗಲೂ ಪರಿಶೀಲಿಸಿ.`,
      meta: (d) => `ಸಮುದ್ರ ತಾಪಮಾನ ${fmtDate(d.sst_date)}, ಕ್ಲೋರೋಫಿಲ್ ${fmtDate(d.chl_last_date)} ವರೆಗೆ.`,
      say: (a, from) => `ವಲಯ ${a.rank}. ${from} ${Math.round(a.distance_km)} ಕಿಲೋಮೀಟರ್ ${dirWord(a.bearing_deg)}. ದಿಕ್ಕು ${Math.round(a.bearing_deg)} ಡಿಗ್ರಿ. ಸಮುದ್ರ ${seaWord(a)}.`,
      dirs: ["ಉತ್ತರ", "ಈಶಾನ್ಯ", "ಪೂರ್ವ", "ಆಗ್ನೇಯ", "ದಕ್ಷಿಣ", "ನೈಋತ್ಯ", "ಪಶ್ಚಿಮ", "ವಾಯುವ್ಯ"],
      error: "ಇಂದಿನ ಸಲಹೆ ಲೋಡ್ ಆಗಲಿಲ್ಲ. ನಂತರ ಪ್ರಯತ್ನಿಸಿ.",
    },
  };
  const VOICE = { en: "en-IN", ml: "ml-IN", kn: "kn-IN" };
  const LEVEL = { safe: "calm", caution: "moderate", danger: "rough", unknown: "unknown" }; // pipeline level -> label key
  const PILL = { safe: "safe", caution: "caution", danger: "danger", unknown: "" };
  const SEA_ORDER = { safe: 0, unknown: 1, caution: 2, danger: 3 };
  const MAX_RANGE_KM = 120, DISTANCE_PENALTY = 0.4; // keep in sync with AdvisoryConfig

  const store = {
    get: (k, d) => { try { return localStorage.getItem("meenvazhi." + k) ?? d; } catch { return d; } },
    set: (k, v) => { try { localStorage.setItem("meenvazhi." + k, v); } catch { /* private mode */ } },
  };
  const S = { lang: store.get("lang", "en"), region: null, regions: [], data: null, origin: null, list: [],
    map: null, layers: {}, pins: {}, routes: null, originMarker: null, active: null };
  const $ = (s) => document.querySelector(s);
  const t = (k) => I18N[S.lang][k] ?? I18N.en[k];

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
  function dirWord(b) { return t("dirs")[Math.floor((b % 360) / 45 + 0.5) % 8]; }
  function dm(v, pos, neg) {
    const h = v >= 0 ? pos : neg; v = Math.abs(v);
    let d = Math.floor(v), m = Math.round((v - d) * 600) / 10;
    if (m >= 60) { d += 1; m = 0; }
    return `${d}°${m.toFixed(1).padStart(4, "0")}′${h}`;
  }
  const pos = (lat, lon) => `${dm(lat, "N", "S")}  ${dm(lon, "E", "W")}`;
  function fmtDate(iso) {
    if (!iso) return "–";
    const d = new Date(iso + "T12:00:00");
    return d.toLocaleDateString(S.lang === "en" ? "en-IN" : S.lang + "-IN", { day: "numeric", month: "short" });
  }
  const level = (a) => (a.sea && a.sea[0] ? a.sea[0].level : "unknown");
  function seaWord(a) { return t(LEVEL[level(a)]); }
  function el(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function icon(id) { const ns = "http://www.w3.org/2000/svg"; const s = document.createElementNS(ns, "svg"); const u = document.createElementNS(ns, "use"); u.setAttribute("href", "#" + id); s.append(u); return s; }

  // ---------- advisories ----------
  function harbour() { return S.data.harbours.find((h) => h.name === $("#harbour").value); }
  function originName() { return S.origin ? (S.origin.picked ? t("picked") : t("from_you")) : $("#harbour").value; }

  function computeFrom(lat, lon) {
    return S.data.zones.map((z) => {
      const km = haversineKm(lat, lon, z.lat, z.lon), b = bearing(lat, lon, z.lat, z.lon);
      return { zone_id: z.zone_id, distance_km: km, distance_nm: km / 1.852, bearing_deg: b, lat: z.lat, lon: z.lon,
        sst_c: z.sst_c, chl_mg_m3: z.chl_mg_m3, confidence: z.confidence, sea: z.sea, score: z.score,
        u: z.score * (1 - DISTANCE_PENALTY * Math.min(km / MAX_RANGE_KM, 1)) };
    });
  }
  function currentList() {
    if (S.origin) {
      return computeFrom(S.origin.lat, S.origin.lon).filter((a) => a.distance_km <= MAX_RANGE_KM)
        .sort((a, b) => (SEA_ORDER[level(a)] - SEA_ORDER[level(b)]) || (b.u - a.u)).slice(0, 3).map((a, i) => ({ ...a, rank: i + 1 }));
    }
    return S.data.advisories.filter((a) => a.harbour === $("#harbour").value).sort((a, b) => a.rank - b.rank);
  }

  // ---------- render ----------
  function renderStatic() {
    document.documentElement.lang = S.lang;
    document.querySelectorAll("[data-i18n]").forEach((e) => { e.textContent = t(e.dataset.i18n); });
    document.querySelectorAll("[data-i18n-aria]").forEach((e) => e.setAttribute("aria-label", t(e.dataset.i18nAria)));
    $("#lang").value = S.lang;
  }

  function renderStatus() {
    const box = $("#status"); box.replaceChildren();
    const src = S.origin ? (S.list[0] || null) : harbour();
    const days = src && src.sea ? src.sea : [];
    const today = days[0] || { level: "unknown" };
    box.className = "status " + (PILL[today.level] || "");
    const head = el("div", "status-head");
    head.append(el("span", "dot"), el("span", null, `${t("sea_today")}: ${t(LEVEL[today.level])}`), el("span", "muted small", `(${t("forecast")})`));
    const facts = el("div", "status-facts");
    const fact = (ic, txt) => { const s = el("span"); s.append(icon(ic), document.createTextNode(txt)); facts.append(s); };
    if (today.wave_m != null) fact("i-wave", `${today.wave_m} m`);
    if (today.wind_kmh != null) fact("i-wind", `${today.wind_kmh} km/h`);
    if (days[1]) fact("i-info", `${t("sea_tomorrow")}: ${t(LEVEL[days[1].level])}`);
    const h = !S.origin && harbour();
    if (h && h.sunrise) fact("i-sun", `${h.sunrise.slice(11, 16)} – ${h.sunset ? h.sunset.slice(11, 16) : "–"}`);
    box.append(head, facts);
  }

  function fuel(km) {
    const sp = +$("#speed").value || 15, lph = +$("#lph").value || 8, pr = +$("#price").value || 0;
    const litres = ((2 * km) / sp) * lph, cur = S.data.currency || "";
    return `${Math.round(litres)} L${pr ? ` · ${cur}${Math.round(litres * pr).toLocaleString("en-IN")}` : ""} ${t("round_trip")}`;
  }

  function renderZones() {
    S.list = currentList();
    const ol = $("#zones"); ol.replaceChildren();
    $("#actions").hidden = !S.list.length;
    if (!S.list.length) {
      const o = S.origin || harbour();
      const near = o && S.data.zones.length ? Math.round(Math.min(...computeFrom(o.lat, o.lon).map((a) => a.distance_km))) : null;
      ol.append(el("li", "empty", t("none")(originName(), near)));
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
      li.querySelector(".dirtxt").textContent = `${dirWord(a.bearing_deg)} · ${Math.round(a.bearing_deg)}°`;
      li.querySelector(".zone-pos").textContent = `${pos(a.lat, a.lon)} · ${Math.round(a.distance_nm)} NM`;
      const meta = li.querySelector(".zone-meta");
      const m = (ic, txt) => { const s = el("span"); s.append(icon(ic), document.createTextNode(txt)); meta.append(s); };
      m("i-fuel", fuel(a.distance_km));
      if (a.sea && a.sea[0] && a.sea[0].wave_m != null) m("i-wave", `${a.sea[0].wave_m} m`);
      m("i-thermo", `${a.sst_c.toFixed(1)}°C`);
      if (a.confidence !== "high") meta.append(el("span", "tag", t("temp_only")));
      const pill = li.querySelector(".pill");
      pill.textContent = t(LEVEL[lv]);
      pill.className = "pill " + (PILL[lv] || "");
      if (lv === "danger") li.querySelector(".zone-main").append(el("span", "rough-note", t("rough_note")));
      const btn = li.querySelector(".zone-btn");
      btn.setAttribute("aria-label", `${a.rank}. ${Math.round(a.distance_km)} km ${dirWord(a.bearing_deg)}, ${pos(a.lat, a.lon)}, ${t("sea_today")} ${t(LEVEL[lv])}`);
      btn.addEventListener("click", () => focusZone(a.zone_id, true));
      ol.append(li);
    }
    renderStatus();
    renderMeta();
    drawRoutes();
  }

  function renderMeta() {
    const d = S.data;
    const age = Math.floor((Date.now() - new Date(d.run_date + "T00:00:00Z").getTime()) / 86400000);
    $("#updated").textContent = t("updated")(fmtDate(d.run_date));
    const warn = $("#warn");
    const cloudy = S.list.some((z) => z.confidence !== "high");
    warn.hidden = !(age > 1 || cloudy);
    warn.textContent = age > 1 ? t("stale")(age) : t("cloudy");
    warn.className = "alert " + (age > 1 ? "alert-danger" : "alert-info");
    const ban = $("#ban");
    ban.hidden = !inBan(d.fishing_ban);
    ban.textContent = d.fishing_ban ? `${t("ban")} ${d.fishing_ban.note}` : "";
    $("#meta").textContent = t("meta")(d) + (d.authority ? " " + t("official")(d.authority.name) : "");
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
      const back = el("button", "link-btn", t("back")); back.type = "button";
      back.addEventListener("click", clearOrigin); from.append(back);
    }
  }

  function inBan(b, now = new Date()) {
    if (!b) return false;
    const md = `${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}`;
    return b.start <= b.end ? md >= b.start && md <= b.end : md >= b.start || md <= b.end;
  }

  // ---------- map ----------
  function pinIcon(rank, lv, active) {
    return L.divIcon({ className: "", iconSize: [30, 30], iconAnchor: [15, 15],
      html: `<div class="pin rank-${rank} ${lv === "danger" ? "danger" : ""} ${active ? "active" : ""}">${rank}</div>` });
  }
  function initMap(geo) {
    const d = S.data, base = `data/${S.region}/`;
    if (S.map) { S.map.remove(); S.map = null; }
    S.layers = {}; S.pins = {}; S.originMarker = null; S.routes = null;
    const map = L.map("map", { zoomControl: false }).fitBounds(d.bounds, { padding: [10, 10] });
    L.control.zoom({ position: "bottomright" }).addTo(map);
    // Esri Ocean basemap: free with attribution, shows bathymetry (depth), which fishers use.
    const esri = "https://server.arcgisonline.com/ArcGIS/rest/services/Ocean/";
    L.tileLayer(esri + "World_Ocean_Base/MapServer/tile/{z}/{y}/{x}", {
      maxZoom: 13, maxNativeZoom: 10, attribution: "Tiles © Esri — GEBCO, NOAA, Garmin, HERE and other contributors" }).addTo(map);
    L.tileLayer(esri + "World_Ocean_Reference/MapServer/tile/{z}/{y}/{x}", { maxZoom: 13, maxNativeZoom: 10 }).addTo(map);
    S.layers.score = L.imageOverlay(base + "score.png", d.bounds, { opacity: 0.7 });
    S.layers.sst = L.imageOverlay(base + "sst.png", d.bounds, { opacity: 0.7 });
    S.layers.zones = L.geoJSON(geo, { style: () => ({ color: "#0a2540", weight: 1, opacity: 0.35, fillColor: "#0e7c86", fillOpacity: 0.08 }), interactive: false }).addTo(map);
    S.layers.minor = L.layerGroup().addTo(map);
    for (const h of d.harbours) {
      L.marker([h.lat, h.lon], { icon: L.divIcon({ className: "", iconSize: [26, 26], iconAnchor: [13, 13],
        html: '<div class="harbour-pin"><svg><use href="#i-pin"/></svg></div>' }), title: h.name, keyboard: false })
        .bindTooltip(h.name, { direction: "top", offset: [0, -12] })
        .on("click", () => { $("#harbour").value = h.name; onHarbour(); }).addTo(map);
    }
    map.on("click", (e) => {
      const b = el("button", "btn btn-small", t("measure")); b.type = "button";
      b.addEventListener("click", () => { map.closePopup(); setOrigin(e.latlng.lat, e.latlng.lng, true); });
      const div = el("div"); div.append(el("div", "small", pos(e.latlng.lat, e.latlng.lng)), b);
      L.popup({ closeButton: true }).setLatLng(e.latlng).setContent(div).openOn(map);
    });
    S.map = map;
    applyLayerButtons();
  }

  function drawRoutes() {
    if (!S.map) return;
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
      if (o) {
        S.routes.addLayer(L.polyline([[o.lat, o.lon], [a.lat, a.lon]], { className: `route route-${a.rank}`, weight: 3, opacity: 0.9, dashArray: "6 8", interactive: false }));
        S.routes.addLayer(L.tooltip({ permanent: true, direction: "center", className: "route-label", interactive: false })
          .setLatLng([(o.lat + a.lat) / 2, (o.lon + a.lon) / 2]).setContent(`${Math.round(a.distance_km)} km`));
      }
      S.pins[a.zone_id] = L.marker([a.lat, a.lon], { icon: pinIcon(a.rank, level(a), S.active === a.zone_id), zIndexOffset: 1000 - a.rank, title: `${a.rank}` })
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
    const mode = store.get("layer", "none");
    for (const [btn, key] of [["#heat", "score"], ["#sstbtn", "sst"]]) {
      const on = mode === key;
      $(btn).setAttribute("aria-pressed", String(on));
      if (S.map && S.layers[key]) { if (on) S.layers[key].addTo(S.map); else S.map.removeLayer(S.layers[key]); }
    }
    const lg = $("#legend"); lg.hidden = mode === "none"; lg.classList.toggle("sst", mode === "sst");
  }

  // ---------- origin ----------
  function setOrigin(lat, lon, picked) { S.origin = { lat, lon, picked }; S.active = null; renderZones(); }
  function clearOrigin() { S.origin = null; S.active = null; renderZones(); }
  function locate() {
    const from = $("#from");
    if (!navigator.geolocation) { from.hidden = false; from.textContent = t("loc_err"); return; }
    from.hidden = false; from.textContent = t("locating");
    navigator.geolocation.getCurrentPosition((p) => {
      const { latitude: la, longitude: lo } = p.coords;
      const r = S.regions.find((x) => la >= x.bounds[0][0] && la <= x.bounds[1][0] && lo >= x.bounds[0][1] && lo <= x.bounds[1][1]);
      if (r && r.id !== S.region) loadRegion(r.id).then(() => setOrigin(la, lo, false));
      else setOrigin(la, lo, false);
    }, () => { from.textContent = t("loc_err"); }, { enableHighAccuracy: true, timeout: 20000, maximumAge: 60000 });
  }

  // ---------- share / voice ----------
  function shareText() {
    const lines = [`MeenVazhi · ${originName()} · ${fmtDate(S.data.run_date)}`];
    for (const a of S.list) {
      lines.push(`${a.rank}) ${Math.round(a.distance_km)} km ${dirWord(a.bearing_deg)} (${Math.round(a.bearing_deg)}°) · ${pos(a.lat, a.lon)} · ${t("sea_today")}: ${seaWord(a)}`);
    }
    if (S.data.authority) lines.push(t("official")(S.data.authority.name));
    lines.push(location.href.split("#")[0]);
    return lines.join("\n");
  }
  function speak() {
    const sy = window.speechSynthesis; if (!sy) return;
    const label = $("#listen span");
    if (sy.speaking) { sy.cancel(); label.textContent = t("listen"); return; }
    const u = new SpeechSynthesisUtterance(S.list.map((a) => t("say")(a, originName())).join(" "));
    u.lang = VOICE[S.lang];
    const v = sy.getVoices().find((x) => x.lang && x.lang.toLowerCase().startsWith(S.lang)); if (v) u.voice = v;
    u.rate = 0.9; u.onend = () => { label.textContent = t("listen"); };
    label.textContent = t("stop"); sy.speak(u);
  }

  // ---------- data ----------
  function onHarbour() { store.set("harbour." + S.region, $("#harbour").value); S.origin = null; S.active = null; renderZones(); }

  async function loadRegion(id) {
    S.region = id; store.set("region", id); $("#region").value = id;
    const base = `data/${id}/`;
    const [data, geo] = await Promise.all([
      fetch(base + "latest.json", { cache: "no-cache" }).then((r) => r.json()),
      fetch(base + "zones.geojson", { cache: "no-cache" }).then((r) => r.json()),
    ]);
    S.data = data; S.origin = null; S.active = null;
    const sel = $("#harbour"); sel.replaceChildren();
    for (const h of data.harbours) { const o = el("option", null, `${h.name} · ${h.state}`); o.value = h.name; sel.append(o); }
    const saved = store.get("harbour." + id, "");
    const withZones = data.harbours.find((h) => data.advisories.some((a) => a.harbour === h.name));
    sel.value = data.harbours.some((h) => h.name === saved) ? saved : (withZones || data.harbours[0] || {}).name || "";
    $("#mapjson").href = base + "latest.json"; $("#mapgeo").href = base + "zones.geojson"; $("#mappng").href = base + "map.png";
    $("#price").placeholder = data.currency || "";
    if (window.L) initMap(geo);
    renderStatic(); renderZones();
  }

  async function main() {
    const setTheme = (th) => { document.documentElement.dataset.theme = th; $("#theme").setAttribute("aria-pressed", th === "night"); };
    setTheme(store.get("theme", matchMedia("(prefers-color-scheme: dark)").matches ? "night" : "day"));
    $("#theme").addEventListener("click", () => { const th = document.documentElement.dataset.theme === "night" ? "day" : "night"; store.set("theme", th); setTheme(th); });
    $("#lang").addEventListener("change", (e) => { S.lang = e.target.value; store.set("lang", S.lang); renderStatic(); if (S.data) renderZones(); });
    for (const [id, def] of [["speed", 15], ["lph", 8], ["price", ""]]) {
      const inp = $("#" + id); inp.value = store.get(id, def);
      inp.addEventListener("input", () => { store.set(id, inp.value); if (S.data) renderZones(); });
    }
    $("#myloc").addEventListener("click", locate);
    $("#listen").addEventListener("click", speak);
    if (!window.speechSynthesis) $("#listen").hidden = true;
    $("#share").addEventListener("click", () => window.open("https://wa.me/?text=" + encodeURIComponent(shareText()), "_blank", "noopener"));
    $("#harbour").addEventListener("change", onHarbour);
    $("#heat").addEventListener("click", () => { store.set("layer", store.get("layer", "none") === "score" ? "none" : "score"); applyLayerButtons(); });
    $("#sstbtn").addEventListener("click", () => { store.set("layer", store.get("layer", "none") === "sst" ? "none" : "sst"); applyLayerButtons(); });
    renderStatic();
    const idx = await fetch("data/regions.json", { cache: "no-cache" }).then((r) => r.json());
    S.regions = idx.regions;
    const rs = $("#region");
    for (const r of idx.regions) { const o = el("option", null, r.name); o.value = r.id; rs.append(o); }
    rs.addEventListener("change", () => loadRegion(rs.value));
    const saved = store.get("region", "");
    await loadRegion(idx.regions.some((r) => r.id === saved) ? saved : idx.regions[0].id);
  }

  if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(() => {});
  main().catch((e) => { console.error(e); const w = $("#warn"); w.hidden = false; w.className = "alert alert-danger"; w.textContent = t("error"); });
})();
