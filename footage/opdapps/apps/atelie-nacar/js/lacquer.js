/* The Lacquer Bar: one drawn hand, five nails, twelve lacquers, three finishes, four shapes. */
window.LacquerBar = (function () {
  const DATA = window.NACAR;
  const KEY = "nacar.look.v1";
  let uidCounter = 0;

  /* The hand, drawn in a 186 × 210 window that starts at y = 62. */
  const DIGITS = [
    { cx: 50, w: 28, top: 160, bottom: 240, rot: "rotate(-38 50 215)", nailTop: 167 },
    { cx: 58, w: 32, top: 86, bottom: 170 },
    { cx: 95, w: 34, top: 68, bottom: 172 },
    { cx: 132, w: 32, top: 84, bottom: 170 },
    { cx: 166, w: 28, top: 112, bottom: 166 }
  ];
  const PALM = "M42,150 H180 V214 Q180,264 134,264 H88 Q42,264 42,214 Z";

  function digitOutline(d) {
    const x0 = d.cx - d.w / 2, x1 = d.cx + d.w / 2, r = d.w / 2;
    return "M" + x0 + "," + d.bottom + " L" + x0 + "," + (d.top + r) +
      " A" + r + "," + r + " 0 0 1 " + x1 + "," + (d.top + r) + " L" + x1 + "," + d.bottom;
  }

  function nailPath(shape, cx, y0, w, h) {
    const x0 = cx - w / 2, x1 = cx + w / 2, y1 = y0 + h;
    if (shape === "square") {
      const r = w * 0.16;
      return "M" + x0 + "," + y1 + " L" + x0 + "," + (y0 + r) + " Q" + x0 + "," + y0 + " " + (x0 + r) + "," + y0 +
        " L" + (x1 - r) + "," + y0 + " Q" + x1 + "," + y0 + " " + x1 + "," + (y0 + r) + " L" + x1 + "," + y1 + " Z";
    }
    if (shape === "almond") {
      const k = w * 0.27;
      return "M" + x0 + "," + y1 + " C" + x0 + "," + (y0 + h * 0.42) + " " + (cx - k) + "," + y0 + " " + cx + "," + y0 +
        " C" + (cx + k) + "," + y0 + " " + x1 + "," + (y0 + h * 0.42) + " " + x1 + "," + y1 + " Z";
    }
    if (shape === "coffin") {
      const k = w * 0.3;
      return "M" + x0 + "," + y1 + " L" + (cx - k) + "," + y0 + " L" + (cx + k) + "," + y0 + " L" + x1 + "," + y1 + " Z";
    }
    const r = w / 2; /* round */
    return "M" + x0 + "," + y1 + " L" + x0 + "," + (y0 + r) +
      " A" + r + "," + r + " 0 0 1 " + x1 + "," + (y0 + r) + " L" + x1 + "," + y1 + " Z";
  }

  function defaults() {
    return { nails: ["coral", "coral", "coral", "coral", "coral"], finish: "pearl", shape: "round" };
  }

  function valid(look) {
    return !!look && Array.isArray(look.nails) && look.nails.length === DIGITS.length &&
      typeof look.finish === "string" && typeof look.shape === "string";
  }

  function load() {
    const saved = N.store.get(KEY, null);
    return valid(saved) ? saved : defaults();
  }

  function save(look) { N.store.set(KEY, look); return look; }

  function clone(look) {
    return { nails: look.nails.slice(), finish: look.finish, shape: look.shape };
  }

  /* One phrase describing the look, for confirmations and appointment lists. */
  function summary(look) {
    if (!valid(look)) return N.t("look.mixed");
    const first = look.nails[0];
    if (!look.nails.every(function (n) { return n === first; })) return N.t("look.mixed");
    if (!first) return N.t("look.bare");
    return N.t("look.allSame", { colour: N.L(N.colour(first).name) });
  }

  function detail(look) {
    if (!valid(look)) return "";
    return N.L(N.finish(look.finish).name) + " · " + N.L(N.shape(look.shape).name);
  }

  /* The five nails as a list: "Coral de Nácar ×4, Tidepool ×1" or "Bare". */
  function colourList(look) {
    if (!valid(look)) return N.t("look.mixed");
    const order = [];
    const counts = {};
    look.nails.forEach(function (id) {
      const key = id || "bare";
      if (!counts[key]) { counts[key] = 0; order.push(key); }
      counts[key]++;
    });
    return order.map(function (key) {
      const name = key === "bare" ? N.t("look.bare") : N.L(N.colour(key).name);
      return counts[key] > 1 ? name + " ×" + counts[key] : name;
    }).join(", ");
  }

  function mount(root, opts) {
    opts = opts || {};
    const uid = "lb" + (++uidCounter);
    let look = opts.look ? clone(opts.look) : load();
    let active = 0;
    let status = "";

    const digits = DATA.lacquer.digits;
    const colours = DATA.lacquer.colours;
    const finishes = DATA.lacquer.finishes;
    const shapes = DATA.lacquer.shapes;

    function shell() {
      return '' +
      '<div class="lb' + (opts.compact ? ' lb--compact' : '') + '">' +
        '<div class="lb-stage">' +
          '<svg class="lb-svg" viewBox="0 62 186 210" role="group" aria-label="' + N.esc(N.t("lacquer.handAria")) + '">' +
            '<defs>' +
              '<linearGradient id="' + uid + '-pearl" x1="0" y1="0" x2="1" y2="1">' +
                '<stop offset="0" stop-color="#ffffff"/><stop offset=".3" stop-color="#c3e6da"/>' +
                '<stop offset=".56" stop-color="#dfd0ea"/><stop offset=".8" stop-color="#f7cec6"/>' +
                '<stop offset="1" stop-color="#ffffff"/></linearGradient>' +
              '<linearGradient id="' + uid + '-chrome" x1="0" y1="0" x2="1" y2=".2">' +
                '<stop offset="0" stop-color="#0d241f" stop-opacity=".62"/><stop offset=".16" stop-color="#ffffff" stop-opacity=".96"/>' +
                '<stop offset=".38" stop-color="#7b8f89" stop-opacity=".72"/><stop offset=".56" stop-color="#ffffff" stop-opacity=".96"/>' +
                '<stop offset=".8" stop-color="#1e3a34" stop-opacity=".66"/><stop offset="1" stop-color="#e2eae7" stop-opacity=".92"/>' +
              '</linearGradient>' +
              '<linearGradient id="' + uid + '-cream" x1=".2" y1="0" x2=".8" y2="1">' +
                '<stop offset="0" stop-color="#ffffff" stop-opacity=".62"/><stop offset=".55" stop-color="#ffffff" stop-opacity=".06"/>' +
                '<stop offset="1" stop-color="#0d241f" stop-opacity=".08"/></linearGradient>' +
            '</defs>' +
            '<g class="lb-handline">' +
              '<path class="lb-palm" d="' + PALM + '"/>' +
              DIGITS.map(function (d) {
                const p = '<path class="lb-digit" d="' + digitOutline(d) + '"/>';
                return d.rot ? '<g transform="' + d.rot + '">' + p + '</g>' : p;
              }).join("") +
            '</g>' +
            '<g class="lb-nails"></g>' +
            '<g class="lb-marks"></g>' +
          '</svg>' +
          '<p class="lb-active"></p>' +
        '</div>' +
        '<div class="lb-controls">' +
          '<div class="lb-group">' +
            '<h3 class="lb-label" id="' + uid + '-shelf">' + N.esc(N.t("lacquer.shelf")) + '</h3>' +
            '<div class="lb-swatches" role="group" aria-labelledby="' + uid + '-shelf">' +
              colours.map(function (c) {
                return '<button type="button" class="lb-swatch" data-colour="' + c.id + '" aria-pressed="false" style="--chip:' + c.hex + '">' +
                  '<span class="lb-chip" aria-hidden="true"></span>' +
                  '<span class="lb-name">' + N.esc(N.L(c.name)) + '</span></button>';
              }).join("") +
            '</div>' +
          '</div>' +
          '<div class="lb-pair">' +
            '<fieldset class="lb-group lb-field">' +
              '<legend class="lb-label">' + N.esc(N.t("lacquer.finish")) + '</legend>' +
              finishes.map(function (f) {
                return '<label class="lb-opt"><input type="radio" name="' + uid + '-finish" value="' + f.id + '">' +
                  '<span>' + N.esc(N.L(f.name)) + '</span></label>';
              }).join("") +
            '</fieldset>' +
            '<fieldset class="lb-group lb-field">' +
              '<legend class="lb-label">' + N.esc(N.t("lacquer.shape")) + '</legend>' +
              shapes.map(function (s) {
                return '<label class="lb-opt"><input type="radio" name="' + uid + '-shape" value="' + s.id + '">' +
                  '<span>' + N.esc(N.L(s.name)) + '</span></label>';
              }).join("") +
            '</fieldset>' +
          '</div>' +
          '<div class="lb-actions">' +
            '<button type="button" class="btn btn--ink lb-use"' + (opts.showUse ? '' : ' hidden') + '>' + N.esc(N.t("lacquer.use")) + '</button>' +
            '<button type="button" class="btn btn--line lb-reset">' + N.esc(N.t("lacquer.reset")) + '</button>' +
            '<p class="lb-saved" role="status" aria-live="polite"></p>' +
          '</div>' +
        '</div>' +
      '</div>';
    }

    function nailLabel(i) {
      const lacquerId = look.nails[i];
      return N.t("lacquer.say", {
        digit: N.L(digits)[i],
        colour: lacquerId ? N.L(N.colour(lacquerId).name) : N.t("look.bare"),
        finish: N.L(N.finish(look.finish).name),
        shape: N.L(N.shape(look.shape).name)
      });
    }

    function nailMarkup(d, i) {
      const w = d.w * 0.66;
      const h = Math.round(d.w * 0.95);
      const y0 = d.nailTop || d.top + 7;
      const lacquerId = look.nails[i];
      const base = lacquerId ? N.colour(lacquerId).hex : "var(--nail-bare)";
      const path = nailPath(look.shape, d.cx, y0, w, h);
      let over = "";
      if (lacquerId) {
        if (look.finish === "pearl") over = '<path d="' + path + '" fill="url(#' + uid + '-pearl)" opacity=".6"/>';
        else if (look.finish === "chrome") over = '<path d="' + path + '" fill="url(#' + uid + '-chrome)" opacity=".82"/>';
        else over = '<path d="' + path + '" fill="url(#' + uid + '-cream)" opacity=".55"/>';
      }
      /* a generous invisible pad so each nail is a full-size touch target */
      const pad = '<rect x="' + (d.cx - w / 2 - 6) + '" y="' + (y0 - 6) + '" width="' + (w + 12) + '" height="' + (h + 12) +
        '" rx="6" fill="#ffffff" fill-opacity="0"/>';
      return '<g class="lb-nail" data-i="' + i + '" tabindex="0" role="button" aria-pressed="' + (i === active ? "true" : "false") +
        '" aria-label="' + N.esc(nailLabel(i)) + '">' + pad +
        '<path d="' + path + '" fill="' + base + '"/>' + over +
        '<path d="' + path + '" fill="none" stroke="#0d2b24" stroke-opacity=".34" stroke-width="1.1" stroke-linejoin="round"/>' +
        '</g>';
    }

    /* ---------- paint (no listeners, safe to call on every change) ---------- */
    function paint() {
      const nailsG = root.querySelector(".lb-nails");
      const marksG = root.querySelector(".lb-marks");
      const activeLabel = root.querySelector(".lb-active");
      const hint = root.querySelector(".lb-hint");
      if (!nailsG || !marksG) return;

      /* the ring and the dot that show which nail is waiting */
      const d = DIGITS[active];
      const w = d.w * 0.66, h = Math.round(d.w * 0.95);
      const y0 = d.nailTop || d.top + 7;
      const ringPath = nailPath(look.shape, d.cx, y0, w, h);
      const ring = '<path d="' + ringPath + '" fill="none" stroke="#0d2b24" stroke-width="2.4" stroke-linejoin="round"/>' +
        '<path d="M' + d.cx + ',' + (y0 - 13) + ' l-5,-7 h10 z" fill="#0d2b24"/>';
      marksG.innerHTML = d.rot ? '<g transform="' + d.rot + '">' + ring + '</g>' : ring;

      nailsG.innerHTML = DIGITS.map(nailMarkup).join("");
      nailsG.querySelectorAll(".lb-nail").forEach(function (el) {
        const i = Number(el.getAttribute("data-i"));
        el.addEventListener("click", function () { select(i); });
        el.addEventListener("keydown", function (ev) {
          if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); select(i); }
        });
      });

      root.querySelectorAll(".lb-swatch").forEach(function (b) {
        b.setAttribute("aria-pressed", look.nails[active] === b.getAttribute("data-colour") ? "true" : "false");
      });
      root.querySelectorAll('input[type="radio"]').forEach(function (r) {
        const group = r.name.slice(uid.length + 1);
        r.checked = (group === "finish" ? look.finish : look.shape) === r.value;
      });

      if (activeLabel) activeLabel.textContent = N.t("lacquer.selectNail") + ": " + N.L(digits)[active];
      if (hint) hint.textContent = status || N.t("lacquer.hint");
    }

    /* ---------- listeners on the shell, bound once per build ---------- */
    function bindStatic() {
      const savedNote = root.querySelector(".lb-saved");

      root.querySelectorAll(".lb-swatch").forEach(function (b) {
        b.addEventListener("click", function () { applyColour(b.getAttribute("data-colour")); });
      });

      root.querySelectorAll('input[type="radio"]').forEach(function (r) {
        const group = r.name.slice(uid.length + 1);
        r.addEventListener("change", function () {
          if (!r.checked) return;
          if (group === "finish") look.finish = r.value;
          else look.shape = r.value;
          status = "";
          if (savedNote) savedNote.textContent = "";
          commit();
        });
      });

      root.querySelector(".lb-reset").addEventListener("click", function () {
        look = { nails: [null, null, null, null, null], finish: look.finish, shape: look.shape };
        active = 0;
        status = N.t("lacquer.undressed");
        if (savedNote) savedNote.textContent = "";
        commit();
      });

      root.querySelector(".lb-use").addEventListener("click", function () {
        save(look);
        if (savedNote) {
          savedNote.textContent = N.t("lacquer.ready", {
            colour: summary(look),
            finish: N.L(N.finish(look.finish).name),
            shape: N.L(N.shape(look.shape).name)
          }) + " " + N.t("lacquer.savedHint");
        }
        if (opts.onUse) opts.onUse(clone(look));
      });
    }

    function commit() {
      save(look);
      paint();
      if (opts.onChange) opts.onChange(clone(look));
    }

    function select(i) {
      active = i;
      status = N.t("lacquer.selectNail") + ": " + N.L(digits)[i];
      paint();
    }

    function applyColour(colourId) {
      look.nails[active] = colourId;
      const i = active;
      const colourName = N.L(N.colour(colourId).name);
      const isLast = i === DIGITS.length - 1;
      const complete = look.nails.every(function (n) { return n; });
      active = (i + 1) % DIGITS.length;
      status = (isLast && complete)
        ? N.t("lacquer.allDone", { colour: colourName })
        : N.t("lacquer.moved", { colour: colourName, digit: N.L(digits)[i], next: N.L(digits)[active] });
      const savedNote = root.querySelector(".lb-saved");
      if (savedNote) savedNote.textContent = "";
      commit();
    }

    /* Build the shell. The live region exists before any status text is written into it. */
    function draw() {
      root.innerHTML = shell();
      const inner = root.querySelector(".lb");
      if (!inner) return;
      const hint = document.createElement("p");
      hint.className = "lb-hint";
      hint.setAttribute("role", "status");
      hint.setAttribute("aria-live", "polite");
      inner.querySelector(".lb-stage").appendChild(hint);
      bindStatic();
      paint();
    }

    draw();

    return {
      get: function () { return clone(look); },
      set: function (next) { if (valid(next)) { look = clone(next); status = ""; commit(); } },
      redraw: function () { draw(); },
      nailLabel: nailLabel
    };
  }

  return {
    mount: mount, load: load, save: save, defaults: defaults,
    summary: summary, detail: detail, colourList: colourList
  };
})();
