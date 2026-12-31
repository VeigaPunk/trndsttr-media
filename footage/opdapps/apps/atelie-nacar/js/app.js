/* The phone app: pick a service, a person, a day and a free time, then keep, move or cancel. */
(function () {
  const DATA = window.NACAR;
  const $ = function (s) { return document.querySelector(s); };
  const $$ = function (s) { return Array.prototype.slice.call(document.querySelectorAll(s)); };

  const state = {
    view: "book",
    step: 0,
    serviceId: null,
    personId: null,
    date: null,
    time: null,
    look: LacquerBar.load(),
    name: "",
    phone: "",
    errors: {},
    error: null,
    errorCode: null,
    done: null
  };

  let firstPaint = true;
  let status = "";
  let moveState = null;
  let cancelId = null;

  /* ---------- helpers ---------- */
  function stepKeys() {
    const svc = state.serviceId ? N.service(state.serviceId) : null;
    const keys = ["service", "person", "day", "time"];
    if (svc && svc.look) keys.push("look");
    keys.push("confirm");
    return keys;
  }

  function focusTitle() {
    const h = $("#step-title");
    if (h && !firstPaint) h.focus({ preventScroll: true });
  }

  function personName(id) {
    const p = N.person(id);
    return p ? p.name : "";
  }

  function digits(s) { return String(s).replace(/\D/g, ""); }

  function pearlStrip(p) {
    let html = "";
    for (let i = 0; i < p.size; i++) html += '<span class="pearl' + (i < p.filled ? " pearl--on" : "") + '"></span>';
    return '<span class="pearl-string" role="img" aria-label="' + N.esc(N.t("pearls.aria", { n: p.filled })) + '">' + html + '</span>';
  }

  /* ---------- step: service ---------- */
  function panelService() {
    let html = "";
    ["hair", "nails"].forEach(function (group) {
      html += '<h2 class="group-title">' + N.esc(N.t("services." + group)) + '</h2>';
      html += '<ul class="pick-list">';
      DATA.services.filter(function (s) { return s.group === group; }).forEach(function (s) {
        html += '<li><button class="pick" type="button" data-service="' + s.id + '" aria-pressed="' +
          (state.serviceId === s.id) + '">' +
          '<span class="pick-row"><span class="pick-name">' + N.esc(N.L(s.name)) + '</span>' +
          '<span class="pick-price tnum">' + N.price(s.price) + '</span></span>' +
          '<span class="pick-meta tnum">' + N.esc(N.t("services.min", { n: s.minutes })) + '</span>' +
          '<span class="pick-desc">' + N.esc(N.L(s.desc)) + '</span></button></li>';
      });
      html += '</ul>';
    });
    return html;
  }

  /* ---------- step: person ---------- */
  function panelPerson() {
    const svc = N.service(state.serviceId);
    const people = svc.people.map(N.person).filter(Boolean);
    let html = '<ul class="pick-list">';
    html += '<li><button class="pick" type="button" data-person="any" aria-pressed="' + (state.personId === "any") + '">' +
      '<span class="pick-row"><span class="pick-name">' + N.esc(N.t("pick.anyone")) + '</span></span>' +
      '<span class="pick-desc">' + N.esc(N.t("pick.anyoneNote")) + '</span></button></li>';
    people.forEach(function (p) {
      html += '<li><button class="pick" type="button" data-person="' + p.id + '" aria-pressed="' + (state.personId === p.id) + '">' +
        '<span class="pick-row"><span class="disc" aria-hidden="true">' + N.esc(p.initials) + '</span>' +
        '<span class="pick-stack"><span class="pick-name">' + N.esc(p.name) + '</span>' +
        '<span class="pick-meta">' + N.esc(N.L(p.role)) + '</span></span></span>' +
        '<span class="pick-desc">' + N.esc(N.L(p.bio)) + '</span></button></li>';
    });
    return html + '</ul>';
  }

  /* ---------- step: day ---------- */
  function panelDay() {
    const html = ['<p class="note">' + N.esc(dayContextNote()) + '</p><ul class="day-grid">'];
    Booking.days(DATA.bookDays).forEach(function (iso) {
      const d = N.fromISO(iso);
      const closed = !Booking.hoursFor(d);
      const free = closed ? false : Booking.dayHasSlots(iso, state.serviceId, state.personId);
      const disabled = closed || !free;
      const label = N.dateLong(iso) + " — " + (closed ? N.t("pick.closed") : free ? "" : N.t("pick.noTimes"));
      html.push('<li><button class="day" type="button" data-date="' + iso + '" aria-pressed="' + (state.date === iso) + '"' +
        (disabled ? ' disabled' : '') + ' aria-label="' + N.esc(label.trim()) + '">' +
        '<span class="day-wd">' + N.esc(N.weekdayShort(iso)) + '</span>' +
        '<span class="day-num tnum">' + d.getDate() + '</span>' +
        '<span class="day-mo">' + N.esc(N.monthShort(iso)) + '</span>' +
        '</button></li>');
    });
    html.push('</ul>');
    return html.join("");
  }

  function dayContextNote() {
    const svc = N.service(state.serviceId);
    const bits = [N.L(svc.name)];
    if (state.personId === "any") bits.push(N.t("pick.anyone"));
    else if (state.personId) bits.push(personName(state.personId));
    bits.push(N.t("pick.timeZone"));
    return bits.join(" · ");
  }

  /* ---------- step: time ---------- */
  function panelTime() {
    const slots = Booking.slotsForDay(state.date, state.serviceId, state.personId);
    const open = slots.filter(function (s) { return s.people.length > 0; });
    let html = '<p class="note">' + N.esc(N.dateLong(state.date)) + ' · ' + N.esc(
      state.personId === "any" ? N.t("pick.anyone") : personName(state.personId)) + '</p>';
    if (!open.length) {
      html += '<div class="empty"><p class="empty-title">' + N.esc(N.t("pick.noneLeft")) + '</p>' +
        '<button class="btn btn--line" type="button" id="back-day">' + N.esc(N.t("step.day")) + '</button></div>';
      return html;
    }
    html += '<ul class="time-grid">';
    slots.forEach(function (s) {
      const taken = s.people.length === 0;
      const who = !taken && s.people.length === 1 ? N.t("pick.freeWith", { name: personName(s.people[0]) }) : N.t("pick.free");
      const st = taken ? N.t("pick.booked") : who;
      html += '<li><button class="slot" type="button" data-time="' + s.time + '" aria-pressed="' + (state.time === s.time) + '"' +
        (taken ? ' disabled' : '') + ' aria-label="' + N.esc(N.t("pick.timeAria", { time: s.time, state: st })) + '">' +
        '<span class="slot-time tnum">' + s.time + '</span>' +
        '<span class="slot-state">' + N.esc(st) + '</span></button></li>';
    });
    html += '</ul>';
    return html;
  }

  /* ---------- step: look ---------- */
  function panelLook() {
    return '<p class="note">' + N.esc(N.t("look.note")) + '</p>' +
      '<div id="look-mount"></div>';
  }

  /* ---------- step: confirm ---------- */
  function summaryRows() {
    const svc = N.service(state.serviceId);
    const rows = [];
    rows.push([N.t("confirm.service"), N.L(svc.name)]);
    rows.push([N.t("confirm.person"), state.personId === "any" ? N.t("pick.anyone") : personName(state.personId)]);
    rows.push([N.t("confirm.when"), N.dateLong(state.date) + ", " + state.time]);
    rows.push([N.t("confirm.duration"), N.duration(svc.minutes)]);
    rows.push([N.t("confirm.price"), N.price(svc.price)]);
    if (svc.look) rows.push([N.t("confirm.look"), LacquerBar.colourList(state.look) + " · " + LacquerBar.detail(state.look)]);
    else rows.push([N.t("confirm.look"), N.t("confirm.lookNone")]);
    return rows;
  }

  function panelConfirm() {
    let html = '<dl class="summary">';
    summaryRows().forEach(function (row) {
      html += '<div class="summary-row"><dt>' + N.esc(row[0]) + '</dt><dd>' + N.esc(row[1]) + '</dd></div>';
    });
    html += '</dl>';
    html += '<form id="confirm-form" novalidate class="form">' +
      '<fieldset class="fields">' +
        '<legend class="field-legend">' + N.esc(N.t("form.legend")) + '</legend>' +
        '<div class="field">' +
          '<label class="field-label" for="f-name">' + N.esc(N.t("form.name")) + '</label>' +
          '<input class="input" id="f-name" name="name" type="text" autocomplete="name" inputmode="text" ' +
            'placeholder="' + N.esc(N.t("form.namePh")) + '" value="' + N.esc(state.name) + '"' +
            (state.errors.name ? ' aria-invalid="true" aria-describedby="e-name"' : '') + '>' +
          '<p class="field-error" id="e-name" role="alert"' + (state.errors.name ? '' : ' hidden') + '>' +
            N.esc(N.t("form.nameErr")) + '</p>' +
        '</div>' +
        '<div class="field">' +
          '<label class="field-label" for="f-phone">' + N.esc(N.t("form.phone")) + '</label>' +
          '<input class="input" id="f-phone" name="phone" type="tel" autocomplete="tel" inputmode="tel" ' +
            'placeholder="' + N.esc(N.t("form.phonePh")) + '" value="' + N.esc(state.phone) + '"' +
            (state.errors.phone ? ' aria-invalid="true" aria-describedby="e-phone"' : '') + '>' +
          '<p class="field-error" id="e-phone" role="alert"' + (state.errors.phone ? '' : ' hidden') + '>' +
            N.esc(N.t("form.phoneErr")) + '</p>' +
          '<p class="hint">' + N.esc(N.t("form.note")) + '</p>' +
        '</div>' +
      '</fieldset>' +
      (state.error ? '<p class="form-error" role="alert">' + N.esc(state.error) + '</p>' : '') +
      (state.errorCode === "conflict"
        ? '<button class="btn btn--line" type="button" id="reselect">' + N.esc(N.t("step.time")) + '</button>'
        : '') +
      '<button class="btn btn--ink btn--wide" type="submit">' + N.esc(N.t("confirm.submit")) + '</button>' +
      '</form>';
    return html;
  }

  /* ---------- done ---------- */
  function panelDone() {
    const b = state.done;
    const svc = N.service(b.serviceId);
    const p = Booking.pearls();
    const rows = [
      [N.t("confirm.service"), N.L(svc.name)],
      [N.t("confirm.person"), personName(b.personId)],
      [N.t("confirm.when"), N.dateLong(b.date) + ", " + b.time],
      [N.t("confirm.duration"), N.duration(b.minutes)],
      [N.t("confirm.price"), N.price(b.price)]
    ];
    if (b.look) rows.push([N.t("confirm.look"), LacquerBar.colourList(b.look) + " · " + LacquerBar.detail(b.look)]);
    let html = '<dl class="summary">';
    rows.forEach(function (row) {
      html += '<div class="summary-row"><dt>' + N.esc(row[0]) + '</dt><dd>' + N.esc(row[1]) + '</dd></div>';
    });
    html += '</dl>';
    html += '<div class="pearls-note">' + pearlStrip(p) +
      '<p>' + N.esc(p.gift ? N.t("done.gift") : N.t("done.pearl", { n: p.filled })) + '</p></div>';
    html += '<p class="demo-note" role="status">' + N.esc(N.t("done.demo")) + '</p>';
    html += '<div class="step-actions">' +
      '<button class="btn btn--ink" type="button" id="done-appts">' + N.esc(N.t("done.view")) + '</button>' +
      '<button class="btn btn--line" type="button" id="done-again">' + N.esc(N.t("done.again")) + '</button>' +
      '</div>';
    return html;
  }

  /* ---------- book view ---------- */
  function renderBook() {
    const keys = stepKeys();
    const head = $("#step-title");
    const kicker = $("#step-count");
    const bar = $("#progress-bar");
    const panel = $("#step-panel");

    if (state.done) {
      /* the confirmation only stands while the appointment is still on this phone */
      if (!Booking.find(state.done.id)) {
        state.done = null;
        state.step = 0;
        state.serviceId = null; state.personId = null; state.date = null; state.time = null;
      }
    }

    if (state.done) {
      const b = state.done;
      kicker.textContent = N.t("done.kicker");
      head.textContent = N.t("done.title", {
        service: N.L(N.service(b.serviceId).name),
        date: N.dateLong(b.date)
      });
      bar.parentElement.hidden = true;
      panel.innerHTML = panelDone();
      bindDone();
      return;
    }

    if (state.step > keys.length - 1) state.step = keys.length - 1;
    const key = keys[state.step];
    kicker.textContent = N.t("app.step", { i: state.step + 1, n: keys.length });
    head.textContent = N.t("step." + key);
    bar.parentElement.hidden = false;
    bar.style.width = ((state.step + 1) / keys.length * 100) + "%";

    let html = "";
    if (key === "service") html = panelService();
    else if (key === "person") html = panelPerson();
    else if (key === "day") html = panelDay();
    else if (key === "time") html = panelTime();
    else if (key === "look") html = panelLook();
    else if (key === "confirm") html = panelConfirm();

    html += '<div class="step-actions">';
    if (state.step > 0) {
      html += '<button class="btn btn--line" type="button" id="step-back">' + N.esc(N.t("app.back")) + '</button>';
    }
    if (key === "service" || key === "person" || key === "day" || key === "time" || key === "look") {
      const ready = {
        service: !!state.serviceId, person: !!state.personId, day: !!state.date,
        time: !!state.time, look: true
      }[key];
      html += '<button class="btn btn--ink" type="button" id="step-next"' + (ready ? "" : " disabled") + '>' +
        N.esc(N.t("app.next")) + '</button>';
    }
    html += '</div>';

    panel.innerHTML = html;
    bindStep(key);
  }

  function bindStep(key) {
    const panel = $("#step-panel");
    const next = $("#step-next");
    const back = $("#step-back");

    if (back) back.addEventListener("click", function () { state.step = Math.max(0, state.step - 1); state.error = null; render(); focusTitle(); });
    if (next) next.addEventListener("click", function () {
      if (next.disabled) return;
      state.step += 1;
      state.error = null;
      render();
      focusTitle();
    });

    if (key === "service") {
      panel.querySelectorAll("[data-service]").forEach(function (b) {
        b.addEventListener("click", function () {
          const id = b.getAttribute("data-service");
          if (state.serviceId !== id) {
            state.serviceId = id;
            state.date = null; state.time = null; state.error = null;
            const svc = N.service(id);
            if (state.personId && state.personId !== "any" && svc.people.indexOf(state.personId) < 0) state.personId = null;
          }
          state.step = 1;
          render();
          focusTitle();
        });
      });
    }

    if (key === "person") {
      panel.querySelectorAll("[data-person]").forEach(function (b) {
        b.addEventListener("click", function () {
          state.personId = b.getAttribute("data-person");
          state.date = null; state.time = null; state.error = null; state.errorCode = null;
          state.step += 1;
          render();
          focusTitle();
        });
      });
    }

    if (key === "day") {
      panel.querySelectorAll("[data-date]").forEach(function (b) {
        b.addEventListener("click", function () {
          if (b.disabled) return;
          state.date = b.getAttribute("data-date");
          state.time = null; state.error = null; state.errorCode = null;
          state.step = stepKeys().indexOf("time");
          render();
          focusTitle();
        });
      });
    }

    if (key === "time") {
      const backDay = $("#back-day");
      if (backDay) backDay.addEventListener("click", function () {
        state.step = stepKeys().indexOf("day"); state.date = null; render(); focusTitle();
      });
      panel.querySelectorAll("[data-time]").forEach(function (b) {
        b.addEventListener("click", function () {
          if (b.disabled) return;
          state.time = b.getAttribute("data-time");
          state.error = null;
          state.step = stepKeys().indexOf("look") >= 0 ? stepKeys().indexOf("look") : stepKeys().indexOf("confirm");
          render();
          focusTitle();
        });
      });
    }

    if (key === "look") {
      const mount = $("#look-mount");
      if (mount) {
        LacquerBar.mount(mount, {
          compact: true,
          showUse: false,
          look: state.look,
          onChange: function (look) { state.look = look; }
        });
      }
    }

    if (key === "confirm") bindConfirm();
  }

  function bindConfirm() {
    const form = $("#confirm-form");
    if (!form) return;
    const nameEl = $("#f-name"), phoneEl = $("#f-phone");

    form.querySelectorAll(".input").forEach(function (el) {
      el.addEventListener("input", function () {
        if (el === nameEl) state.name = el.value;
        else state.phone = el.value;
      });
      el.addEventListener("blur", function () {
        validateField(el === nameEl ? "name" : "phone", el, true);
      });
    });

    const reselect = $("#reselect");
    if (reselect) reselect.addEventListener("click", function () {
      state.error = null; state.errorCode = null; state.time = null;
      state.step = stepKeys().indexOf("time");
      render(); focusTitle();
    });

    form.addEventListener("submit", function (ev) {
      ev.preventDefault();
      const okName = validateField("name", nameEl, false);
      const okPhone = validateField("phone", phoneEl, false);
      state.name = nameEl.value;
      state.phone = phoneEl.value;
      if (!okName || !okPhone) {
        if (!okName) nameEl.focus(); else phoneEl.focus();
        return;
      }
      const btn = form.querySelector('button[type="submit"]');
      btn.disabled = true;
      btn.textContent = N.t("confirm.working");
      const svc = N.service(state.serviceId);
      const res = Booking.add({
        serviceId: state.serviceId,
        personId: state.personId,
        date: state.date,
        time: state.time,
        look: svc.look ? state.look : null,
        name: state.name.trim(),
        phone: state.phone.trim()
      });
      if (res.ok) {
        state.done = res.booking;
        state.error = null;
        state.errors = {};
        render();
        focusTitle();
        renderAppts();
        return;
      }
      btn.disabled = false;
      btn.textContent = N.t("confirm.submit");
      state.errorCode = res.reason || "generic";
      state.error = N.t("err." + state.errorCode);
      render();
      const again = $("#reselect");
      const errBox = $("#step-panel .form-error");
      if (errBox) errBox.setAttribute("tabindex", "-1");
      if (state.errorCode === "conflict" && again) again.focus();
      else if (errBox) errBox.focus();
    });
  }

  function validateField(which, el, gentle) {
    const value = el.value.trim();
    let bad = false;
    if (which === "name") bad = value.length < 2;
    else bad = digits(value).length < 8;
    const errEl = which === "name" ? $("#e-name") : $("#e-phone");
    if (bad) {
      el.setAttribute("aria-invalid", "true");
      el.setAttribute("aria-describedby", errEl.id);
      errEl.hidden = false;
      state.errors[which] = true;
      if (gentle) state[which] = value;
      return false;
    }
    el.removeAttribute("aria-invalid");
    errEl.hidden = true;
    delete state.errors[which];
    state[which] = which === "name" ? value : el.value;
    return true;
  }

  function bindDone() {
    const again = $("#done-again");
    if (again) again.addEventListener("click", function () {
      state.done = null; state.step = 0; state.time = null; state.date = null;
      state.serviceId = null; state.personId = null; state.error = null; state.errors = {};
      render(); focusTitle();
      window.scrollTo(0, 0);
    });
    const view = $("#done-appts");
    if (view) view.addEventListener("click", function () { switchView("appts"); });
  }

  /* ---------- appointments ---------- */
  function renderAppts() {
    const list = Booking.list();
    const panel = $("#appts-panel");
    const p = Booking.pearls();
    $("#appts-count").textContent = status ? status : (list.length ? N.t("appts.count", { n: list.length }) : "");
    $("#tab-count").textContent = list.length ? String(list.length) : "";
    $("#tab-count").hidden = !list.length;
    $("#tab-appts").setAttribute("aria-label",
      list.length ? N.t("app.tab.appts.count", { n: list.length }) : N.t("app.tab.appts"));

    if (!list.length) {
      panel.innerHTML = '<div class="empty">' +
        '<h2 class="empty-title">' + N.esc(N.t("appts.emptyTitle")) + '</h2>' +
        '<p class="empty-body">' + N.esc(N.t("appts.emptyBody")) + '</p>' +
        '<button class="btn btn--ink" type="button" id="empty-cta">' + N.esc(N.t("appts.emptyCta")) + '</button>' +
        '</div>' +
        '<div class="pearls-note">' + pearlStrip(p) + '<p>' + N.esc(N.t("pearls.none")) + '</p></div>';
      $("#empty-cta").addEventListener("click", function () { switchView("book"); });
      return;
    }

    let html = '<ul class="appt-list">';
    list.forEach(function (b) {
      const svc = N.service(b.serviceId);
      html += '<li class="appt">' +
        '<p class="appt-when"><span class="appt-date">' + N.esc(N.dateLong(b.date)) + '</span>' +
        '<span class="appt-time tnum">' + b.time + '</span></p>' +
        '<h2 class="appt-service">' + N.esc(N.L(svc.name)) + '</h2>' +
        '<p class="appt-meta tnum">' + N.esc(N.duration(b.minutes)) + ' · ' + N.price(b.price) + ' · ' +
          N.esc(personName(b.personId)) + '</p>' +
        (b.look ? '<p class="appt-look"><span class="kicker">' + N.esc(N.t("appts.lookLabel")) + '</span> ' +
          N.esc(LacquerBar.colourList(b.look) + ' · ' + LacquerBar.detail(b.look)) + '</p>' : '') +
        '<p class="appt-ref muted">' + N.esc(N.t("appts.ref", { ref: b.ref })) + '</p>' +
        '<div class="appt-actions">' +
          '<button class="btn btn--line" type="button" data-move="' + b.id + '">' + N.esc(N.t("appts.move")) + '</button>' +
          '<button class="btn btn--quiet" type="button" data-cancel="' + b.id + '">' + N.esc(N.t("appts.cancel")) + '</button>' +
        '</div></li>';
    });
    html += '</ul>';
    html += '<div class="pearls-note">' + pearlStrip(p) +
      '<p>' + N.esc(p.gift ? N.t("done.gift") : N.t("pearls.count", { n: p.filled })) + '</p></div>';
    panel.innerHTML = html;

    panel.querySelectorAll("[data-move]").forEach(function (b) {
      b.addEventListener("click", function () { openMove(b.getAttribute("data-move")); });
    });
    panel.querySelectorAll("[data-cancel]").forEach(function (b) {
      b.addEventListener("click", function () { openCancel(b.getAttribute("data-cancel")); });
    });
  }

  /* ---------- move dialog ---------- */
  function openMove(id) {
    const b = Booking.find(id);
    if (!b) return;
    moveState = { id: id, date: b.date, time: b.time, error: null };
    const dlg = $("#move-dialog");
    $("#move-intro").textContent = N.t("appts.moveIntro", {
      service: N.L(N.service(b.serviceId).name), person: personName(b.personId)
    });
    $("#move-error").hidden = true;
    paintMove();
    if (typeof dlg.showModal === "function") dlg.showModal(); else dlg.setAttribute("open", "");
  }

  function paintMove() {
    const b = Booking.find(moveState.id);
    if (!b) return;
    let html = '<ul class="day-grid">';
    Booking.days(DATA.bookDays).forEach(function (iso) {
      const d = N.fromISO(iso);
      const closed = !Booking.hoursFor(d);
      const free = closed ? false : Booking.slotsForDay(iso, b.serviceId, b.personId, b.id)
        .some(function (s) { return s.people.length > 0; });
      const disabled = closed || !free;
      html += '<li><button class="day" type="button" data-mdate="' + iso + '" aria-pressed="' + (moveState.date === iso) + '"' +
        (disabled ? ' disabled' : '') + ' aria-label="' + N.esc(N.dateLong(iso) + " — " + (closed ? N.t("pick.closed") : free ? "" : N.t("pick.noTimes"))) + '">' +
        '<span class="day-wd">' + N.esc(N.weekdayShort(iso)) + '</span>' +
        '<span class="day-num tnum">' + d.getDate() + '</span>' +
        '<span class="day-mo">' + N.esc(N.monthShort(iso)) + '</span></button></li>';
    });
    html += '</ul><ul class="time-grid">';
    Booking.slotsForDay(moveState.date, b.serviceId, b.personId, b.id).forEach(function (s) {
      const taken = s.people.length === 0;
      html += '<li><button class="slot" type="button" data-mtime="' + s.time + '" aria-pressed="' + (moveState.time === s.time) + '"' +
        (taken ? ' disabled' : '') + ' aria-label="' + N.esc(N.t("pick.timeAria", { time: s.time, state: taken ? N.t("pick.booked") : N.t("pick.free") })) + '">' +
        '<span class="slot-time tnum">' + s.time + '</span>' +
        '<span class="slot-state">' + N.esc(taken ? N.t("pick.booked") : N.t("pick.free")) + '</span></button></li>';
    });
    html += '</ul>';
    const panel = $("#move-panel");
    panel.innerHTML = html;

    panel.querySelectorAll("[data-mdate]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        if (btn.disabled) return;
        moveState.date = btn.getAttribute("data-mdate");
        const slots = Booking.slotsForDay(moveState.date, b.serviceId, b.personId, b.id);
        const stillFree = slots.some(function (s) { return s.time === moveState.time && s.people.length; });
        if (!stillFree) moveState.time = null;
        paintMove();
      });
    });
    panel.querySelectorAll("[data-mtime]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        if (btn.disabled) return;
        moveState.time = btn.getAttribute("data-mtime");
        paintMove();
      });
    });
    $("#move-save").disabled = !moveState.time;
  }

  /* ---------- cancel dialog ---------- */
  function openCancel(id) {
    const b = Booking.find(id);
    if (!b) return;
    cancelId = id;
    $("#cancel-body").textContent = N.t("appts.cancelBody", {
      service: N.L(N.service(b.serviceId).name),
      date: N.dateLong(b.date),
      time: b.time,
      person: personName(b.personId)
    });
    const dlg = $("#cancel-dialog");
    if (typeof dlg.showModal === "function") dlg.showModal(); else dlg.setAttribute("open", "");
  }

  /* ---------- views ---------- */
  function switchView(view) {
    state.view = view;
    $("#view-book").hidden = view !== "book";
    $("#view-appts").hidden = view !== "appts";
    $$(".tab").forEach(function (t) {
      t.setAttribute("aria-selected", t.id === "tab-" + view ? "true" : "false");
    });
    render();
    window.scrollTo(0, 0);
  }

  function render() {
    if (state.view === "appts") renderAppts();
    else renderBook();
    firstPaint = false;
  }

  /* ---------- wiring ---------- */
  N.langButton($("#lang-app"));
  $("#tab-book").addEventListener("click", function () { switchView("book"); });
  $("#tab-appts").addEventListener("click", function () { switchView("appts"); });

  $("#move-save").addEventListener("click", function () {
    if (!moveState || !moveState.time) return;
    const res = Booking.move(moveState.id, { date: moveState.date, time: moveState.time });
    if (!res.ok) {
      const err = $("#move-error");
      err.textContent = N.t("err." + (res.reason || "generic"));
      err.hidden = false;
      return;
    }
    status = N.t("appts.moved", { date: N.dateLong(res.booking.date), time: res.booking.time });
    $("#move-dialog").close();
    renderAppts();
  });
  $("#move-close").addEventListener("click", function () { $("#move-dialog").close(); });

  $("#cancel-keep").addEventListener("click", function () { $("#cancel-dialog").close(); });
  $("#cancel-yes").addEventListener("click", function () {
    if (cancelId) {
      Booking.cancel(cancelId);
      status = N.t("appts.cancelled");
      /* if the confirmation screen belongs to the appointment just cancelled, let it go */
      if (state.done && state.done.id === cancelId) {
        state.done = null;
        state.step = 0;
        state.serviceId = null;
        state.personId = null;
        state.date = null;
        state.time = null;
      }
      cancelId = null;
    }
    $("#cancel-dialog").close();
    renderAppts();
    if (state.view === "book") render();
  });

  N.onLang(function () {
    N.applyI18n(document);
    status = "";
    renderAppts();
    render();
  });

  /* preselect a service coming from the website */
  (function preset() {
    const params = new URLSearchParams(window.location.search);
    const wanted = params.get("service");
    if (wanted && N.service(wanted)) {
      state.serviceId = wanted;
      state.step = 1;
    }
  })();

  N.applyI18n(document);
  render();
  renderAppts();
})();
