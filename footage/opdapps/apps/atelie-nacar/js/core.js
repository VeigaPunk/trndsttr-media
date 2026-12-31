/* Shared helpers: language, lookups, storage and dates. */
window.N = (function () {
  const DATA = window.NACAR;
  const LANG_KEY = "nacar.lang";
  const listeners = [];

  function guess() {
    const saved = localStorage.getItem(LANG_KEY);
    if (saved === "en" || saved === "pt") return saved;
    const nav = (navigator.language || "en").toLowerCase();
    return nav.indexOf("pt") === 0 ? "pt" : "en";
  }

  let lang = guess();

  function t(key, vars) {
    const table = DATA.ui[lang] || {};
    const fallback = DATA.ui.en || {};
    let s = table[key];
    if (s === undefined) s = fallback[key];
    if (s === undefined) return key;
    if (vars) {
      Object.keys(vars).forEach(function (k) {
        s = s.replace(new RegExp("\\{" + k + "\\}", "g"), vars[k]);
      });
    }
    return s;
  }

  function L(obj) {
    if (obj === null || obj === undefined) return "";
    if (typeof obj === "string") return obj;
    return obj[lang] !== undefined ? obj[lang] : obj.en;
  }

  function setLang(next) {
    if (next !== "en" && next !== "pt") return;
    lang = next;
    try { localStorage.setItem(LANG_KEY, next); } catch (e) {}
    document.documentElement.setAttribute("lang", next === "pt" ? "pt-BR" : "en");
    listeners.forEach(function (fn) { try { fn(next); } catch (e) { console.error(e); } });
  }

  function onLang(fn) { listeners.push(fn); }

  /* Fill every [data-i18n] element inside root and refresh the <html lang>. */
  function applyI18n(root) {
    root = root || document;
    document.documentElement.setAttribute("lang", lang === "pt" ? "pt-BR" : "en");
    root.querySelectorAll("[data-i18n]").forEach(function (el) {
      const key = el.getAttribute("data-i18n");
      const vars = {};
      const cur = el.getAttribute("data-i18n-vars");
      if (cur) cur.split(";").forEach(function (pair) {
        const bits = pair.split("=");
        if (bits.length === 2) vars[bits[0]] = bits[1];
      });
      if (key === "services.note") vars.currency = DATA.currency;
      el.textContent = t(key, vars);
    });
    root.querySelectorAll("[data-i18n-aria]").forEach(function (el) {
      el.setAttribute("aria-label", t(el.getAttribute("data-i18n-aria")));
    });
    root.querySelectorAll("[data-i18n-alt]").forEach(function (el) {
      el.setAttribute("alt", t(el.getAttribute("data-i18n-alt")));
    });
    root.querySelectorAll("[data-i18n-ph]").forEach(function (el) {
      el.setAttribute("placeholder", t(el.getAttribute("data-i18n-ph")));
    });
  }

  /* ---------- storage ---------- */
  const store = {
    get: function (key, fallback) {
      try {
        const raw = localStorage.getItem(key);
        return raw === null ? fallback : JSON.parse(raw);
      } catch (e) { return fallback; }
    },
    set: function (key, value) {
      try { localStorage.setItem(key, JSON.stringify(value)); return true; }
      catch (e) { return false; }
    },
    remove: function (key) {
      try { localStorage.removeItem(key); } catch (e) {}
    }
  };

  /* ---------- formatting ---------- */
  function locale() { return lang === "pt" ? "pt-BR" : "en-GB"; }

  function price(n) { return DATA.currency + " " + n; }

  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  function pad(n) { return n < 10 ? "0" + n : "" + n; }

  function toISO(date) {
    return date.getFullYear() + "-" + pad(date.getMonth() + 1) + "-" + pad(date.getDate());
  }

  function fromISO(iso) {
    const p = iso.split("-");
    return new Date(Number(p[0]), Number(p[1]) - 1, Number(p[2]));
  }

  function todayISO() { return toISO(new Date()); }

  function dateLong(iso) {
    return new Intl.DateTimeFormat(locale(), {
      weekday: "long", day: "numeric", month: "long"
    }).format(fromISO(iso));
  }

  function dateShort(iso) {
    return new Intl.DateTimeFormat(locale(), { day: "numeric", month: "short" }).format(fromISO(iso));
  }

  function monthShort(iso) {
    return new Intl.DateTimeFormat(locale(), { month: "short" }).format(fromISO(iso)).replace(".", "");
  }

  function weekdayShort(iso) {
    return new Intl.DateTimeFormat(locale(), { weekday: "short" }).format(fromISO(iso)).replace(".", "");
  }

  function weekdayLong(iso) {
    return new Intl.DateTimeFormat(locale(), { weekday: "long" }).format(fromISO(iso));
  }

  function minutesToTime(mins) { return pad(Math.floor(mins / 60)) + ":" + pad(mins % 60); }
  function timeToMinutes(hhmm) {
    const p = hhmm.split(":");
    return Number(p[0]) * 60 + Number(p[1]);
  }

  function duration(mins) {
    const h = Math.floor(mins / 60), m = mins % 60;
    if (lang === "pt") return (h ? h + "h" : "") + (m ? (h ? " " : "") + m + " min" : "");
    return (h ? h + "h" : "") + (m ? (h ? " " : "") + m + " min" : "");
  }

  function service(id) {
    return DATA.services.filter(function (s) { return s.id === id; })[0] || null;
  }
  function person(id) {
    return DATA.team.filter(function (p) { return p.id === id; })[0] || null;
  }
  function colour(id) {
    return DATA.lacquer.colours.filter(function (c) { return c.id === id; })[0] || DATA.lacquer.colours[0];
  }
  function finish(id) {
    return DATA.lacquer.finishes.filter(function (f) { return f.id === id; })[0] || DATA.lacquer.finishes[0];
  }
  function shape(id) {
    return DATA.lacquer.shapes.filter(function (s) { return s.id === id; })[0] || DATA.lacquer.shapes[0];
  }

  function langButton(btn) {
    function paint() {
      btn.textContent = t("lang.button");
      btn.setAttribute("aria-label", t("lang.aria"));
      btn.setAttribute("lang", lang === "pt" ? "en" : "pt-BR");
    }
    btn.addEventListener("click", function () {
      setLang(lang === "en" ? "pt" : "en");
    });
    paint();
    onLang(paint);
  }

  return {
    data: DATA, t: t, L: L, lang: function () { return lang; }, setLang: setLang,
    onLang: onLang, applyI18n: applyI18n, store: store, price: price, esc: esc,
    toISO: toISO, fromISO: fromISO, todayISO: todayISO, dateLong: dateLong, dateShort: dateShort,
    monthShort: monthShort,
    weekdayShort: weekdayShort, weekdayLong: weekdayLong, minutesToTime: minutesToTime,
    timeToMinutes: timeToMinutes, duration: duration, service: service, person: person,
    colour: colour, finish: finish, shape: shape, langButton: langButton, locale: locale
  };
})();
