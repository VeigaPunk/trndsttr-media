/* Ateliê Nácar — the booking app (São Paulo).
   Four taps fill a visit: service, person, day, time. Each choice glides to the
   next question; going back keeps every choice. On the confirmation screen the
   Lacquer Bar stays pinned at the top while you choose, and the button above it
   says the next step. */
(function () {
  'use strict';

  var N = window.NACAR;
  var I = window.I18N;
  var SCH = window.NacarSchedule;
  var LQ = window.NacarLacquer;

  var STORE = 'nacar.bookings.v1';
  var LOOKKEY = 'nacar.look';
  var DRAFTKEY = 'nacar.draft.v1';

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c];
    });
  }
  function el(id) { return document.getElementById(id); }
  function text() { return N.text[I.lang]; }
  function appText() { return text().app; }
  function reducedMotion() {
    return !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  }

  function service(id) {
    for (var i = 0; i < N.services.length; i++) if (N.services[i].id === id) return N.services[i];
    return null;
  }
  function person(id) {
    for (var i = 0; i < N.team.length; i++) if (N.team[i].id === id) return N.team[i];
    return null;
  }
  function lacquerById(id) {

    for (var j = 0; j < N.lacquers.length; j++) if (N.lacquers[j].id === id) return N.lacquers[j];
    return null;
  }
  function newId() {
    return 'v' + Date.now().toString(36) + Math.floor(Math.random() * 1e4).toString(36);
  }

  /* ---------- storage ---------- */

  function load() {
    try {
      var raw = window.localStorage.getItem(STORE);
      var list = raw ? JSON.parse(raw) : [];
      return Array.isArray(list) ? list.filter(function (b) { return b && b.id && b.date && b.time; }) : [];
    } catch (e) { return []; }
  }
  function save() {
    try { window.localStorage.setItem(STORE, JSON.stringify(bookings)); } catch (e) { /* private mode */ }
  }
  function recomputeGifts() {
    bookings.sort(function (a, b) { return String(a.createdAt).localeCompare(String(b.createdAt)); });
    bookings.forEach(function (b, i) { b.gift = (i + 1) % N.loyalty.total === 0; });
  }

  var bookings = load();
  recomputeGifts();

  var carriedLook = null;
  try {
    var rawLook = window.localStorage.getItem(LOOKKEY);
    if (rawLook) {
      var parsed = JSON.parse(rawLook);
      if (parsed && parsed.nails && parsed.nails.length === 5) carriedLook = parsed.nails.slice();
    }
  } catch (e) { carriedLook = null; }

  var prePerson = null;
  try {
    prePerson = new URLSearchParams(window.location.search).get('person');
    if (prePerson && !person(prePerson)) prePerson = null;
  } catch (e) { prePerson = null; }

  var state = {
    tab: 'book',
    stage: 'service',
    history: [],
    serviceId: null, personId: prePerson, date: null, time: null,
    look: carriedLook ? carriedLook.slice() : null,
    lookChosen: false,
    catFilter: 'hair',
    month: monthStart(new Date()),
    moveId: null,
    lastBookingId: null, lastWasMove: false,
    newBarPearlIndex: -1,
    cancelAsk: null, notice: null, error: null
  };

  /* Restore an unfinished booking draft after reload or an interruption.
     Never restore a draft that was already saved as an appointment. */
  function saveDraft() {
    try {
      if (state.stage === 'done') {
        window.localStorage.setItem(DRAFTKEY, JSON.stringify({
          stage: 'done', lastBookingId: state.lastBookingId, lastWasMove: state.lastWasMove,
          savedBookingIds: bookings.map(function (b) { return b.id; })
        }));
        return;
      }
      if (!state.serviceId && !state.personId && !state.moveId) {
        window.localStorage.removeItem(DRAFTKEY);
        return;
      }
      window.localStorage.setItem(DRAFTKEY, JSON.stringify({
        tab: state.tab, stage: state.stage, history: state.history,
        serviceId: state.serviceId, personId: state.personId,
        date: state.date, time: state.time, look: state.look,
        catFilter: state.catFilter, moveId: state.moveId,
        month: SCH.iso(state.month), lastBookingId: state.lastBookingId
      }));
    } catch (e) { /* private mode: session memory still works */ }
  }

  function loadDraft(forceBookTab) {
    try {
      var raw = window.localStorage.getItem(DRAFTKEY);
      if (!raw) return;
      var d = JSON.parse(raw);
      if (!d) return;
      if (d.stage === 'done') {
        if (!forceBookTab) return;
        var b = bookingById(d.lastBookingId);
        if (b) {
          state.stage = 'done'; state.lastBookingId = b.id; state.lastWasMove = !!d.lastWasMove;
          state.tab = 'book';
        }
        return;
      }
      if (d.serviceId && !service(d.serviceId)) return;
      if (d.personId && !person(d.personId)) return;
      state.serviceId = d.serviceId || null;
      state.personId = d.personId || prePerson;
      state.date = d.date || null;
      state.time = d.time || null;
      state.look = d.look || state.look;
      state.catFilter = d.catFilter === 'nails' ? 'nails' : 'hair';
      state.moveId = d.moveId && bookingById(d.moveId) ? d.moveId : null;
      state.stage = ['service', 'person', 'day', 'time', 'review'].indexOf(d.stage) !== -1 ? d.stage : 'service';
      state.history = Array.isArray(d.history) ? d.history : [];
      if (forceBookTab) state.tab = 'book';
      state.month = d.month ? monthStart(SCH.parseISO(d.month)) : monthStart(new Date());
      /* prune stale steps that no longer make sense after reload */
      if (state.stage === 'person' && !state.serviceId) state.stage = 'service';
      if ((state.stage === 'day' || state.stage === 'time') && (!state.serviceId || !state.personId)) state.stage = state.serviceId ? 'person' : 'service';
      if (state.stage === 'review' && (!state.serviceId || !state.personId || !state.date || !state.time)) state.stage = 'service';
    } catch (e) { /* ignore malformed draft */ }
  }

  var barHost = null, bar = null;
  var glideDir = 'next';

  /* ---------- date helpers ---------- */

  function monthStart(d) { return new Date(d.getFullYear(), d.getMonth(), 1); }
  function addMonths(d, n) { return new Date(d.getFullYear(), d.getMonth() + n, 1); }
  function today() { return SCH.startOfDay(new Date()); }
  function svc() { return service(state.serviceId); }
  function per() { return person(state.personId); }
  function date() { return state.date ? SCH.parseISO(state.date) : null; }
  function excludeId() { return state.moveId || undefined; }
  function bookingById(id) {
    for (var i = 0; i < bookings.length; i++) if (bookings[i].id === id) return bookings[i];
    return null;
  }
  function isPast(b) {
    var d = SCH.parseISO(b.date);
    var now = new Date();
    if (SCH.iso(d) < SCH.iso(now)) return true;
    if (SCH.iso(d) === SCH.iso(now)) return SCH.toMin(b.time) + b.minutes <= now.getHours() * 60 + now.getMinutes();
    return false;
  }
  function freeFor(personObj, svcObj, dateObj) {
    return SCH.freeSlots(personObj, dateObj, svcObj.minutes, bookings, { excludeId: excludeId() });
  }

  /* First day from today within 3 months that still has a free time. */
  function firstFreeDay(p, s) {
    var now = today();
    for (var i = 0; i < 93; i++) {
      var d = SCH.addDays(now, i);
      var res = freeFor(p, s, d);
      if (!res.closed && res.free.length) return { date: d, iso: SCH.iso(d) };
    }
    return null;
  }

  function personDays(p) {
    var names = text().team.weekdays;
    var days = p.days.slice().sort(function (a, b) { return a - b; }).map(function (d) { return (d + 6) % 7; });
    var contiguous = days.every(function (v, i) { return i === 0 || v === days[i - 1] + 1; });
    var label = contiguous && days.length > 1
      ? names[days[0]] + '–' + names[days[days.length - 1]]
      : days.map(function (v) { return names[v]; }).join(', ');
    return label + ' · ' + p.hours.start + '–' + p.hours.end;
  }

  function lookMini(look) {
    if (!look || !look.length) return '';
    var out = '<span class="lookmini" aria-hidden="true">';
    for (var i = 0; i < look.length; i++) {
      var l = lacquerById(look[i]);
      if (l) out += '<span class="lookmini__oval" style="background:' + esc(LQ.swatchCss(l)) + '"></span>';
    }
    return out + '</span>';
  }

  function stringHTML(filled, total, newIndex) {
    var out = '';
    for (var i = 1; i <= total; i++) {
      var cls = 'pearl';
      if (i > filled) cls += ' pearl--empty';
      if (i === total) cls += ' pearl--gift';
      if (i - 1 === newIndex) cls += ' pearl--new';
      out += '<li class="' + cls + '"></li>';
    }
    return '<ol class="string" role="img" aria-label="' + esc(I.ui('pearls.stringLabel')) + '">' + out + '</ol>';
  }

  var ICONS = {
    book: '<svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M12 6.4C9.4 4.6 5.6 4.4 3.5 5.4v13.2c2.1-1 5.9-.8 8.5 1 2.6-1.8 6.4-2 8.5-1V5.4c-2.1-1-5.9-.8-8.5 1Z" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/><path d="M12 6.4v13.2" stroke="currentColor" stroke-width="1.6"/></svg>',
    visits: '<svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><circle cx="12" cy="12" r="8.4" stroke="currentColor" stroke-width="1.6"/><path d="M12 7.4V12l3.2 2" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    pearls: '<svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M2.5 16.5C6 10.5 18 10.5 21.5 16.5" stroke="currentColor" stroke-width="1.4"/><circle cx="5.6" cy="14.6" r="2.9" fill="var(--paper-2)" stroke="currentColor" stroke-width="1.6"/><circle cx="12" cy="11.8" r="3.3" fill="var(--paper-2)" stroke="currentColor" stroke-width="1.6"/><circle cx="18.4" cy="14.6" r="2.9" fill="var(--paper-2)" stroke="currentColor" stroke-width="1.6"/></svg>'
  };

  /* ---------- chrome ---------- */

  function renderHeader() {
    var cs = appText();
    el('appHeader').innerHTML =
      '<div class="apphdr__bar">' +
        '<a class="hdr__mark" href="../index.html" aria-label="' + esc(cs.brandHome) + '">' +
          '<span class="mark" aria-hidden="true"></span>' +
          '<span class="hdr__name">' + esc(N.brand.name) + '</span>' +
        '</a>' +
        '<button class="lang" type="button" id="langBtn" aria-label="' + esc(I.ui('lang.label')) + '">' + esc(I.ui('lang.code')) + '</button>' +
      '</div>';
  }

  function renderTabbar() {
    var cs = appText();
    var upcoming = bookings.some(function (b) { return !isPast(b); });
    el('tabbar').setAttribute('aria-label', cs.tabsLabel);
    el('tabbar').innerHTML = ['book', 'visits', 'pearls'].map(function (key) {
      var on = state.tab === key;
      return '<button type="button" class="tabbtn" data-tab="' + key + '"' + (on ? ' aria-current="page"' : '') + '>' +
        ICONS[key] +
        (key === 'visits' && upcoming ? '<span class="tabbtn__dot" aria-hidden="true"></span>' : '') +
        '<span>' + esc(cs.tabs[key]) + '</span>' +
      '</button>';
    }).join('');
    syncChromeMetrics();
  }

  function syncChromeMetrics() {
    var tb = el('tabbar');
    if (tb) {
      var h = Math.ceil(tb.getBoundingClientRect().height);
      if (h > 0) document.documentElement.style.setProperty('--tabbar-h', h + 'px');
    }
  }

  /* The footer lives only in Visits and Pearls — never repeated under a question. */
  function renderFooter() {
    var f = el('appFooter');
    if (state.tab === 'visits' || state.tab === 'pearls') {
      f.hidden = false;
      f.innerHTML = '<p class="demofoot">' + esc(text().footer.demo) + '</p>';
    } else {
      f.hidden = true;
      f.innerHTML = '';
    }
  }

  /* ---------- flow ---------- */

  function stages() {
    if (state.moveId) return ['day', 'time', 'review'];
    return ['service', 'person', 'day', 'time', 'review'];
  }

  /* The bottom button always says what happens next. */
  function renderBottomCta() {
    var cta = el('bottomCta');
    var cs = appText();
    if (state.tab !== 'book' || state.stage === 'done') {
      cta.hidden = true; cta.innerHTML = '';
      el('main').classList.remove('has-cta');
      return;
    }
    var label = '', act = '', disabled = false, sub = null;
    if (state.stage === 'service') {
      label = cs.nextPerson; act = 'next-step';
      disabled = !state.serviceId;
    } else if (state.stage === 'person') {
      label = cs.nextDay; act = 'next-step';
      disabled = !state.personId;
    } else if (state.stage === 'day') {
      label = cs.nextTime; act = 'next-step';
      disabled = !state.date || !dayHasFree(state.date);
    } else if (state.stage === 'time') {
      label = cs.nextReview; act = 'next-step';
      disabled = !state.time || timeHasPassed(state.date, state.time);
    } else if (state.stage === 'review') {
      if (state.moveId) {
        var mb = bookingById(state.moveId);
        var changed = mb && (mb.date !== state.date || mb.time !== state.time);
        label = cs.moveConfirm;
        act = 'confirm';
        disabled = !(state.date && state.time && changed && !timeHasPassed(state.date, state.time));
        sub = { label: cs.keepOriginalShort, act: 'keep-original' };
      } else {
        label = cs.confirm;
        act = 'confirm';
        disabled = !(state.date && state.time && !timeHasPassed(state.date, state.time));
      }
    }
    if (!label) {
      cta.hidden = true; cta.innerHTML = '';
      el('main').classList.remove('has-cta');
      return;
    }
    cta.hidden = false;
    el('main').classList.add('has-cta');
    cta.innerHTML = '<div class="bottomcta__inner">' +
      '<button type="button" class="btn" data-act="' + esc(act) + '"' + (disabled ? ' disabled' : '') + '>' + esc(label) + '</button>' +
      (sub ? '<button type="button" class="bottomcta__alt" data-act="' + esc(sub.act) + '">' + esc(sub.label) + '</button>' : '') +
      '</div>';
  }

  function chevron(left) {
    return '<svg width="20" height="20" viewBox="0 0 20 20" fill="none" aria-hidden="true">' +
      '<path d="' + (left ? 'M12.5 4.5 7 10l5.5 5.5' : 'M7.5 4.5 13 10l-5.5 5.5') + '" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  }

  function frameTop(title, note) {
    var cs = appText();
    var flow = stages();
    var idx = flow.indexOf(state.stage);
    var pct = idx < 0 ? 100 : Math.round((idx / Math.max(1, flow.length - 1)) * 100);
    var backBtn = state.history.length > 0 || state.moveId;

    var html = '<div class="stepbar">' +
      (backBtn ? '<button type="button" class="stepbtn" data-act="back" data-key="back">' + chevron(true) + '<span>' + esc(cs.back) + '</span></button>' : '<span></span>') +
      '<div class="progressline" aria-hidden="true"><span style="width:' + Math.max(12, pct) + '%"></span></div>' +
    '</div>';

    if (!state.moveId && state.stage !== 'done') {
      var chips = [];
      if (state.serviceId) chips.push('<button type="button" data-goto="service">' + esc(I.t(svc().name)) + '</button>');
      if (per() && state.stage !== 'person') chips.push('<button type="button" data-goto="person">' + esc(per().name) + '</button>');
      if (date() && state.stage !== 'day') chips.push('<button type="button" data-goto="day">' + esc(I.dayShort(date())) + '</button>');
      if (state.time && state.stage !== 'time' && state.stage !== 'day') chips.push('<button type="button" data-goto="time">' + esc(state.time) + '</button>');
      if (chips.length) html += '<div class="crumb">' + chips.join('<span aria-hidden="true">·</span>') + '</div>';
    }

    if (state.moveId) {
      var mb = bookingById(state.moveId);
      if (mb) {
        var ms = service(mb.serviceId), mp = person(mb.personId);
        html += '<p class="movenote" role="status">' + esc(cs.movingNote.replace('{service}', ms ? I.t(ms.name) : '').replace('{person}', mp ? mp.name : '')) + '</p>';
      }
    }

    html += '<div class="qhead"><h1 tabindex="-1">' + esc(title) + '</h1>' +
      (note ? '<p class="qnote">' + esc(note) + '</p>' : '') + '</div>';
    return html;
  }

  /* ---------- screens ---------- */

  function serviceScreen() {
    var cs = appText(), s = text().services;
    var html = frameTop(cs.qService, cs.qServiceNote);
    html += '<div class="cats" role="group" aria-label="' + esc(s.title) + '">' +
      '<button type="button" class="catbtn" data-act="cat" data-cat="hair" aria-pressed="' + (state.catFilter === 'hair') + '">' + esc(s.hair) + '</button>' +
      '<button type="button" class="catbtn" data-act="cat" data-cat="nails" aria-pressed="' + (state.catFilter === 'nails') + '">' + esc(s.nails) + '</button>' +
      '</div><div class="optlist">';
    N.services.filter(function (x) { return x.cat === state.catFilter; }).forEach(function (x) {
      html += '<button type="button" class="optrow" data-act="svc" data-id="' + esc(x.id) + '" data-key="svc:' + esc(x.id) + '" aria-pressed="' + (state.serviceId === x.id) + '">' +
        '<span class="optrow__top"><span class="optrow__name">' + esc(I.t(x.name)) + '</span>' +
        '<span class="optrow__price">' + esc(I.money(x.price)) + '</span></span>' +
        '<span class="optrow__blurb">' + esc(I.t(x.blurb)) + '</span>' +
        '<span class="optrow__meta"><span>' + esc(I.minutes(x.minutes)) + '</span></span>' +
      '</button>';
    });
    return html + '</div>';
  }

  function personScreen() {
    var cs = appText(), s = svc();
    if (!s) return frameTop(cs.qPerson, null);
    var html = frameTop(cs.qPerson, I.t(s.name) + ' · ' + I.minutes(s.minutes) + ' · ' + I.money(s.price));
    html += '<div class="optlist">';
    N.team.filter(function (p) { return s.people.indexOf(p.id) !== -1; }).forEach(function (p) {
      var ph = p.photo;
      html += '<button type="button" class="personrow" data-act="person" data-id="' + esc(p.id) + '" data-key="person:' + esc(p.id) + '" aria-pressed="' + (state.personId === p.id) + '">' +
        '<span class="personrow__photo" style="background-image:url(../' + esc(ph.src) + ');background-size:' + esc(ph.zoom || 100) + '%;background-position:' + esc(ph.position) + '" role="img" aria-label="' + esc(I.t(ph.alt)) + '"></span>' +
        '<span class="personrow__body">' +
          '<span class="personrow__name">' + esc(p.name) + '</span>' +
          '<span class="personrow__role">' + esc(I.t(p.role)) + '</span>' +
          '<span class="personrow__days">' + esc(cs.personDays) + ': ' + esc(personDays(p)) + '</span>' +
        '</span>' +
      '</button>';
    });
    return html + '</div>';
  }

  function dayScreen() {
    var cs = appText(), p = per(), s = svc();
    if (!p || !s) return frameTop(cs.qDay, null);
    var now = today();
    var todayIso = SCH.iso(now);
    var first = monthStart(state.month);
    var minM = monthStart(now), maxM = addMonths(minM, 2);
    var wd = text().team.weekdays;
    var nextFirst = addMonths(first, 1);

    /* This month opens on this week, not on the 1st: weeks that are over are left out,
       and the grid runs on into next month until it has five rows. Near the end of a
       month the calendar used to open on a page of days that had already gone by. */
    var isCurrent = first.getTime() === minM.getTime();
    var from = isCurrent ? now : first;
    var cursor = SCH.addDays(from, -((from.getDay() + 6) % 7));
    var cells = [];
    while (true) {
      var inMonth = cursor.getMonth() === first.getMonth() && cursor.getFullYear() === first.getFullYear();
      var after = cursor >= nextFirst;
      if (after && cells.length % 7 === 0 && (!isCurrent || cells.length >= 35)) break;
      if (!inMonth && !(after && isCurrent)) cells.push(null);
      else cells.push(new Date(cursor.getFullYear(), cursor.getMonth(), cursor.getDate()));
      cursor = SCH.addDays(cursor, 1);
      if (cells.length >= 42) break;
    }
    var spills = cells.some(function (c) { return c && c >= nextFirst; });
    var monthName = function (d) { return I.monthYear(d).replace(/\s+(de\s+)?\d{4}$/, ''); };
    var title = spills ? monthName(first) + ' – ' + monthName(nextFirst) : I.monthYear(first);
    var tagged = false;

    var html = frameTop(cs.qDay, cs.dayLegend);
    html += '<div class="cal"><div class="cal__head">' +
      '<span class="cal__month">' + esc(title) + '</span>' +
      '<span class="cal__nav">' +
        '<button type="button" data-act="prev" data-key="prev" aria-label="' + esc(cs.prevMonth) + '"' + (first <= minM ? ' disabled' : '') + '>' + chevron(true) + '</button>' +
        '<button type="button" data-act="next" data-key="next" aria-label="' + esc(cs.nextMonth) + '"' + (first >= maxM ? ' disabled' : '') + '>' + chevron(false) + '</button>' +
      '</span></div><div class="cal__grid">';
    wd.forEach(function (w) { html += '<span class="cal__wd" aria-hidden="true">' + esc(w) + '</span>'; });
    cells.forEach(function (dt) {
      if (!dt) { html += '<span class="cal__cell cal__cell--pad" aria-hidden="true"></span>'; return; }
      var iso = SCH.iso(dt);
      var past = iso < todayIso;
      var next = dt >= nextFirst;
      var res = past ? { free: [], closed: false } : freeFor(p, s, dt);
      var has = !past && !res.closed && res.free.length > 0;
      var label = I.dayLong(dt) + (past ? '' : (res.closed ? ', ' + cs.closed : (has ? '' : ', ' + cs.noSlots)));
      /* the first day of next month carries its name, so the eye knows where the month turns */
      var tag = '';
      if (next && !tagged) {
        tagged = true;
        var mn = I.monthShort(dt);
        tag = '<span class="cal__tag" aria-hidden="true">' + esc(I.lang === 'pt' ? mn.toLowerCase() : mn) + '</span>';
      }
      html += '<button type="button" class="cal__cell' + (iso === todayIso ? ' cal__cell--today' : '') + (past ? ' cal__cell--past' : '') + (next ? ' cal__cell--next' : '') + '" data-act="day" data-key="day:' + iso + '" data-iso="' + iso + '"' +
        ' aria-pressed="' + (state.date === iso) + '" aria-label="' + esc(label) + '"' + (has ? '' : ' disabled') + '>' +
        tag +
        '<span aria-hidden="true">' + dt.getDate() + '</span>' +
        (has ? '<span class="cal__dot" aria-hidden="true"></span>' : '') +
      '</button>';
    });
    html += '</div></div>';
    return html;
  }

  function timeScreen() {
    var cs = appText(), p = per(), s = svc(), d = date();
    var note = (d && p) ? I.dayLong(d) + ' · ' + p.name : null;
    var html = frameTop(cs.qTime, note);
    if (state.error) html += '<p class="errormsg" role="alert">' + esc(state.error) + '</p>';
    if (!p || !s || !d) return html + '<p class="hinttext">' + esc(cs.noSlots) + '</p>';
    var res = freeFor(p, s, d);
    if (res.closed || !res.all.length) {
      return html + '<p class="hinttext">' + esc(res.closed ? cs.closed : cs.noSlots) + '</p>' +
        '<div><button type="button" class="btn btn--ghost" data-act="back">' + esc(cs.back) + '</button></div>';
    }
    /* morning and afternoon, free times clear, taken ones quiet */
    var morning = res.all.filter(function (t) { return SCH.toMin(t) < 12 * 60; });
    var afternoon = res.all.filter(function (t) { return SCH.toMin(t) >= 12 * 60; });
    function group(list, label) {
      if (!list.length) return '';
      var g = '<section class="timesec"><h2 class="timesec__title">' + esc(label) + '</h2><div class="times">';
      list.forEach(function (time) {
        var free = res.free.indexOf(time) !== -1;
        g += '<button type="button" class="timebtn" data-act="time" data-key="time:' + time + '" data-time="' + time + '"' +
          ' aria-pressed="' + (state.time === time) + '"' + (free ? '' : ' disabled') +
          ' aria-label="' + time + (free ? '' : ', ' + cs.taken) + '">' + time + '</button>';
      });
      return g + '</div></section>';
    }
    return html + group(morning, cs.morning) + group(afternoon, cs.afternoon);
  }

  function dayHasFree(isoStr) {
    var p = per(), s = svc();
    if (!p || !s || !isoStr) return false;
    var d = SCH.parseISO(isoStr);
    if (d < today()) return false;
    var res = freeFor(p, s, d);
    return !res.closed && res.free.length > 0;
  }

  function timeHasPassed(isoStr, hhmm) {
    if (!isoStr || !hhmm) return true;
    var now = new Date();
    var todayIso = SCH.iso(now);
    if (isoStr < todayIso) return true;
    if (isoStr === todayIso) return SCH.toMin(hhmm) <= now.getHours() * 60 + now.getMinutes() + SCH.LEAD;
    return false;
  }

  /* Review: whole summary (service, person, day, time) and total together ABOVE
     the hand photo, so nothing is hidden under the photo or behind the bars. */
  function reviewScreen() {
    var cs = appText(), s = svc(), p = per(), d = date();
    var hasNailBar = !state.moveId && svc() && svc().cat === 'nails';
    var html = '';

    function summaryRows() {
      return '<div class="revsummary revlist">' +
        (state.moveId ? '' : '<div class="revrow"><span class="revrow__k">' + esc(cs.steps.service) + '</span><span class="revrow__v">' + esc(I.t(s.name)) + '</span></div>') +
        (state.moveId ? '' : '<div class="revrow"><span class="revrow__k">' + esc(cs.steps.person) + '</span><span class="revrow__v">' + esc(p.name) + '</span></div>') +
        '<div class="revrow"><span class="revrow__k">' + esc(cs.steps.day) + '</span><span class="revrow__v"><strong>' + esc(I.dayShort(d)) + '</strong></span></div>' +
        '<div class="revrow"><span class="revrow__k">' + esc(cs.steps.time) + '</span><span class="revrow__v"><strong>' + esc(state.time || '') + '</strong></span></div>' +
        '<div class="revrow revrow--total"><span class="revrow__k">' + esc(cs.total) + '</span><span class="revrow__v">' + esc(I.money(s.price)) + '</span></div>' +
      '</div>';
    }

    var willGift = (!state.moveId && ((bookings.length + 1) % N.loyalty.total === 0)) ||
      (state.moveId && bookingById(state.moveId) && bookingById(state.moveId).gift);
    var giftHtml = willGift ? '<p class="giftline">' + esc(cs.gift) + '</p>' : '';

    if (hasNailBar) {
      html += '<div class="revcompact">' +
        '<div class="revcompact__bar">' +
          '<button type="button" class="stepbtn" data-act="back" data-key="back">' + chevron(true) + '<span>' + esc(cs.back) + '</span></button>' +
          '<h1 tabindex="-1" class="revcompact__title">' + esc(cs.qReview) + '</h1>' +
        '</div>' +
        summaryRows() +
        giftHtml +
      '</div>';
      if (state.error) html += '<p class="errormsg rev-err" role="alert">' + esc(state.error) + '</p>';
      html += '<div class="revbarsticky" id="revBarMount"></div>' +
        '<p class="demofoot">' + esc(text().footer.demo) + '</p>';
      return html;
    }

    html = frameTop(cs.qReview, null) + summaryRows() + giftHtml;
    if (state.error) html += '<p class="errormsg" role="alert">' + esc(state.error) + '</p>';
    html += '<p class="demofoot">' + esc(text().footer.demo) + '</p>';
    return html;
  }

  function qScrollTarget() { return el('view') ? el('view').querySelector('.revcompact, .qhead') : null; }

  function attachReviewBar() {
    var mount = el('revBarMount');
    if (!mount || !barHost || !bar) return;
    mount.appendChild(barHost);
    if (state.look) bar.setLook(state.look, state.lookChosen || bar.getState().touched);
  }

  /* ---------- confirmation keepsake ---------- */

  function doneScreen() {
    var cs = appText();
    var b = bookingById(state.lastBookingId);
    if (!b) return '<div class="stepwrap">' + frameTop(cs.title, null) + '<button type="button" class="btn" data-act="restart">' + esc(cs.whatNext) + '</button></div>';
    var s = service(b.serviceId), p = person(b.personId);
    var d = SCH.parseISO(b.date);
    var count = bookings.length;
    var hasLook = !!(b.look && b.look.length === 5);
    /* a hair visit keeps a picture of hair; the painted hand belongs to nail visits only */
    var isNails = !s || s.cat === 'nails';
    var plate = isNails ? null : hairPlate(s, p);
    var filled = count % N.loyalty.total || (count ? N.loyalty.total : 0);
    var pearlMsg = b.gift ? cs.gift : cs.pearlsCount.replace('{n}', count % N.loyalty.total).replace('{total}', N.loyalty.total);
    var newIdx = state.newBarPearlIndex;
    state.newBarPearlIndex = -1;

    return '<div class="stepwrap">' +
      '<article class="keepsake" data-od-id="booking-keepsake">' +
        '<div class="keepsake__head">' +
          '<p class="keepsake__brand"><span class="mark" aria-hidden="true"></span>' + esc(N.brand.name) + '</p>' +
          '<h1 class="keepsake__title">' + esc(state.lastWasMove ? cs.movedHeadline : cs.bookedHeadline) + '</h1>' +
          '<p class="keepsake__when">' + esc(I.dayLong(d)) + '</p>' +
          '<p class="keepsake__time">' + esc(b.time) + '</p>' +
        '</div>' +
        (isNails
          ? '<div class="keepsake__canvaswrap"><canvas class="keepsake__canvas" id="keepsakeCanvas" role="img" aria-label="' + esc(N.barPhoto.alt[I.lang]) + '"></canvas></div>'
          : (plate ? '<figure class="keepsake__photo"><img src="../' + esc(plate.src) + '" width="' + plate.width + '" height="' + plate.height + '" alt="' + esc(I.t(plate.alt)) + '" style="object-position:' + esc(plate.position || '50% 30%') + '" decoding="async"></figure>' : '')) +
        '<div class="keepsake__body">' +
          '<p class="keepsake__line">' + esc(s ? I.t(s.name) : '') + ' · ' + esc(p ? p.name : '') + '</p>' +
          '<p class="keepsake__sub">' + esc(I.minutes(b.minutes)) + ' · ' + esc(I.money(b.price)) + '</p>' +
          (isNails
            ? '<p class="keepsake__line">' + esc(cs.paintedLook) + (hasLook ? ': ' + esc(b.look.map(function (id) { var l = lacquerById(id); return l ? I.t(l.name) : ''; }).filter(function (v, i, arr) { return arr.indexOf(v) === i; }).join(', ')) : '') + '</p>' +
              (!hasLook ? '<p class="keepsake__sub">' + esc(cs.noLookNote) + '</p>' : '')
            : (s ? '<p class="keepsake__sub">' + esc(I.t(s.blurb)) + '</p>' : '')) +
          '<div class="keepsake__pearlbox">' +
            stringHTML(Math.min(N.loyalty.total, filled), N.loyalty.total, newIdx) +
            '<p class="keepsake__gift">' + esc(pearlMsg) + '</p>' +
          '</div>' +
          '<p class="keepsake__demo" role="note">' + esc(cs.demoAfter) + '</p>' +
        '</div>' +
      '</article>' +
      '<div class="doneactions">' +
        '<button type="button" class="btn" data-act="see-visits">' + esc(cs.seeVisits) + '</button>' +
        '<button type="button" class="btn btn--ghost" data-act="restart">' + esc(cs.whatNext) + '</button>' +
      '</div>' +
    '</div>';
  }

  /* the picture for a hair visit: the work that matches the service, else the person's own plate */
  var HAIR_PLATES = { 'curl-couture': 'hair-curls.jpg', 'cut-finish': 'hair-bob.jpg', 'pearl-gloss': 'hair-bob.jpg', 'copper-glaze': 'hair-copper-crop.jpg', 'colour-correction': 'hair-copper-crop.jpg' };
  function hairPlate(s, p) {
    var src = (s && HAIR_PLATES[s.id]) || (p && p.photo && p.photo.src) || null;
    if (!src) return null;
    for (var i = 0; i < N.gallery.length; i++) if (N.gallery[i].src === src) return N.gallery[i];
    return null;
  }

  function paintKeepsake() {
    var c = el('keepsakeCanvas');
    var b = bookingById(state.lastBookingId);
    if (!c || !b || !bar) return;
    var ids = (b.look && b.look.length === 5) ? b.look :
      [N.defaultLacquer, N.defaultLacquer, N.defaultLacquer, N.defaultLacquer, N.defaultLacquer];
    var phase = window.NacarNacre ? window.NacarNacre.getPhase() : 0;
    var tries = 0;
    function attempt() {
      if (!c.isConnected || tries++ > 12) return;
      if (!bar.renderStill(c, ids, phase)) setTimeout(attempt, 200);
    }
    attempt();
  }

  /* ---------- Visits & Pearls ---------- */

  function visitHTML(b) {
    var cs = appText();
    var s = service(b.serviceId), p = person(b.personId);
    var past = isPast(b);
    var html = '<article class="visitrow' + (past ? ' visitrow--past' : '') + '" data-visit="' + esc(b.id) + '">' +
      '<p class="visitrow__when">' + esc(I.dayLong(SCH.parseISO(b.date))) + ' · ' + esc(b.time) + '</p>' +
      '<p class="visitrow__line">' + esc(s ? I.t(s.name) : '') + ' · ' + esc(p ? p.name : '') + '</p>' +
      '<div class="visitrow__meta">' +
        '<span>' + esc(I.minutes(b.minutes)) + '</span><span aria-hidden="true">·</span><span>' + esc(I.money(b.price)) + '</span>' +
        (b.look ? lookMini(b.look) : '') +
        (past ? '<span>' + esc(cs.pastBadge) + '</span>' : '') +
      '</div>';
    if (b.gift) html += '<p class="giftline">' + esc(cs.gift) + '</p>';
    if (!past) {
      if (state.cancelAsk === b.id) {
        html += '<p class="visitrow__line" role="status">' + esc(cs.cancelAsk) + '</p>' +
          '<div class="visitrow__actions">' +
            '<button type="button" class="btn btn--sm" data-act="cancel-yes" data-id="' + esc(b.id) + '" data-key="cyes:' + esc(b.id) + '">' + esc(cs.cancelYes) + '</button>' +
            '<button type="button" class="btn btn--ghost btn--sm" data-act="cancel-no" data-id="' + esc(b.id) + '" data-key="cno:' + esc(b.id) + '">' + esc(cs.cancelNo) + '</button>' +
          '</div>';
      } else {
        html += '<div class="visitrow__actions">' +
          '<button type="button" class="btn btn--sm" data-act="move" data-id="' + esc(b.id) + '" data-key="move:' + esc(b.id) + '">' + esc(cs.move) + '</button>' +
          '<button type="button" class="btn btn--ghost btn--sm" data-act="cancel" data-id="' + esc(b.id) + '" data-key="cancel:' + esc(b.id) + '">' + esc(cs.cancel) + '</button>' +
        '</div>';
      }
    }
    return html + '</article>';
  }

  function visitsScreen() {
    var cs = appText();
    var sorted = bookings.slice().sort(function (a, b) { return (a.date + a.time).localeCompare(b.date + b.time); });
    var up = sorted.filter(function (b) { return !isPast(b); });
    var past = sorted.filter(isPast).reverse();
    var html = '<div class="visitshead"><h1 tabindex="-1">' + esc(cs.mine) + '</h1></div>';
    if (state.notice) html += '<p class="noteline" role="status">' + esc(state.notice) + '</p>';
    if (!bookings.length) {
      return html + '<div class="emptybox"><p>' + esc(cs.mineEmpty) + '</p><button type="button" class="btn" data-tab="book">' + esc(cs.bookFirst) + '</button></div>';
    }
    if (up.length) html += '<section class="visitgroup"><h2 class="visitgroup__title">' + esc(cs.upcoming) + '</h2>' + up.map(visitHTML).join('') + '</section>';
    if (past.length) html += '<section class="visitgroup"><h2 class="visitgroup__title">' + esc(cs.past) + '</h2>' + past.map(visitHTML).join('') + '</section>';
    return html;
  }

  function pearlsScreen() {
    var cs = appText();
    var total = N.loyalty.total;
    var count = bookings.length;
    var filled = count % total || (count ? total : 0);
    var msg = count && count % total === 0 ? cs.giftReady : cs.pearlsToGo.replace('{n}', total - (count % total));
    return '<div class="pearlspage">' +
      '<h1 tabindex="-1">' + esc(cs.pearlsTitle) + '</h1>' +
      '<p class="pearlscount">' + esc(cs.pearlsCount.replace('{n}', count % total || (count ? total : 0)).replace('{total}', total)) + '</p>' +
      '<div>' + stringHTML(count ? filled : 0, total, -1) + '</div>' +
      '<div class="pearlscopy">' +
        '<p>' + esc(msg) + '</p>' +
        '<p>' + esc(I.t(N.loyalty.copy)) + '</p>' +
        '<p><em>' + esc(text().pearls.gift) + ':</em> ' + esc(I.t(N.loyalty.gift)) + '</p>' +
      '</div>' +
    '</div>';
  }

  /* ---------- rendering ---------- */

  function scrollTopNow() {
    /* instant jump before focusing anything: never leaves the top cut off */
    document.documentElement.scrollTop = 0;
    document.body.scrollTop = 0;
    window.scrollTo(0, 0);
  }

  function render(opts) {
    opts = opts || {};
    saveDraft();
    var active = document.activeElement;
    var key = (!opts.focusHead && active && el('view').contains(active)) ? active.getAttribute('data-key') : null;

    el('skipLink').textContent = text().nav.skip;
    renderHeader();
    renderTabbar();
    renderFooter();

    var html = '';
    if (state.tab === 'visits') html = visitsScreen();
    else if (state.tab === 'pearls') html = pearlsScreen();
    else {
      if (state.stage === 'service') html = serviceScreen();
      else if (state.stage === 'person') html = personScreen();
      else if (state.stage === 'day') html = dayScreen();
      else if (state.stage === 'time') html = timeScreen();
      else if (state.stage === 'review') html = reviewScreen();
      else if (state.stage === 'done') { renderBottomCta(); el('view').innerHTML = doneScreen(); paintKeepsake(); focusAfter(opts, key); return; }
      else html = serviceScreen();
      html = '<div class="stepwrap' + (opts.glide ? ' glide-' + opts.glide : '') + '">' + html + '</div>';
    }

    el('view').innerHTML = html;
    el('main').setAttribute('data-stage', state.tab === 'book' ? state.stage : state.tab);
    if (state.date) el('main').setAttribute('data-date', state.date);
    if (state.tab === 'book' && state.stage === 'review') {
      attachReviewBar();
      /* on phones, align the review screen so the hand sits right under the top bar */
      var hb = qScrollTarget();
      if (hb && window.innerWidth < 900) {
        document.documentElement.scrollTop = 0; window.scrollTo(0, 0);
      }
    }
    renderBottomCta();
    focusAfter(opts, key);
  }

  function focusAfter(opts, key) {
    if (opts.focusHead) {
      var h = el('view').querySelector('h1');
      if (h) h.focus({ preventScroll: true });
    } else if (key) {
      var next = el('view').querySelector('[data-key="' + key + '"]');
      if (next && !next.disabled) next.focus({ preventScroll: true });
    }
  }

  function renderAll() {
    document.title = appText().title + ' — ' + N.brand.name;
    if (bar) bar.refresh();
    render();
  }

  function goToStage(nextStage, direction) {
    state.history.push(state.stage);
    state.stage = nextStage;
    glideDir = direction || 'next';
    scrollTopNow();
    render({ focusHead: true, glide: glideDir });
  }

  function switchTab(tab) {
    state.tab = tab;
    if (tab !== 'visits') { state.cancelAsk = null; state.notice = null; }
    if (window.history && history.replaceState) {
      try { history.replaceState(null, '', '#' + tab); } catch (e) { /* file protocol */ }
    }
    scrollTopNow();
    render({ focusHead: true });
  }

  /* ---------- choices (each one glides forward by itself) ---------- */

  function pickService(id) {
    var s = service(id);
    if (!s || state.moveId) return;
    state.serviceId = id;
    state.catFilter = s.cat;
    state.error = null;

    if (state.personId && s.people.indexOf(state.personId) === -1) {
      state.personId = null; state.date = null; state.time = null;
    } else if (state.personId && state.date) {
      var res = freeFor(per(), s, date());
      if (res.closed || res.free.indexOf(state.time) === -1) state.date = null;
    }

    if (s.cat === 'nails') {
      if (!state.look) { state.look = bar ? bar.getState().nails : null; }
    } else {
      state.look = null;
    }
    state.history = [];
    goToStage('person', 'next');
  }

  function pickPerson(id) {
    state.personId = id;
    state.error = null;
    var p = person(id), s = svc();
    /* check the chosen day still fits, and open the calendar on the first free day */
    var keepDay = false;
    if (state.date && s && p) {
      var chk = freeFor(p, s, date());
      keepDay = !chk.closed && chk.free.length > 0;
    }
    if (!keepDay && p && s) {
      var ff = firstFreeDay(p, s);
      if (ff) {
        state.month = monthStart(ff.date);
        state.date = ff.iso;   /* first day with a free time */
        state.time = null;
      } else {
        state.date = null; state.time = null;
      }
    }
    goToStage('day', 'next');
  }

  function pickDay(iso) {
    var d = SCH.parseISO(iso);
    var res = freeFor(per(), svc(), d);
    var now = today();
    if (d < now || res.closed || !res.free.length) {
      state.error = appText().fullDayMove;
      render();
      return;
    }
    state.date = iso;
    state.month = monthStart(d);
    state.error = null;
    if (res.free.indexOf(state.time) === -1) state.time = null;
    goToStage('time', 'next');
  }

  function pickTime(time) {
    var res = freeFor(per(), svc(), date());
    if (res.free.indexOf(time) === -1 || timeHasPassed(state.date, time)) {
      state.error = timeHasPassed(state.date, time) ? appText().pastTime : appText().conflict;
      render();
      return;
    }
    state.time = time;
    state.error = null;
    goToStage('review', 'next');
  }

  function nextStepAction() {
    /* used by the bottom CTA if the user does not tap an option directly */
    if (state.stage === 'service' && state.serviceId) goToStage('person', 'next');
    else if (state.stage === 'person' && state.personId) goToStage('day', 'next');
    else if (state.stage === 'day' && state.date) goToStage('time', 'next');
    else if (state.stage === 'time' && state.time) goToStage('review', 'next');
  }

  function startMove(id) {
    var b = bookingById(id);
    if (!b || isPast(b)) return;
    state.moveId = id;
    state.serviceId = b.serviceId;
    state.personId = b.personId;
    state.date = b.date;
    state.time = b.time;
    state.month = monthStart(SCH.parseISO(b.date));
    state.history = [];
    state.stage = 'day';
    state.tab = 'book';
    state.error = null;
    state.cancelAsk = null;
    state.notice = null;
    state.lastBookingId = null;
    if (window.history && history.replaceState) {
      try { history.replaceState(null, '', '#book'); } catch (e) { /* ignore */ }
    }
    scrollTopNow();
    render({ focusHead: true, glide: 'next' });
  }

  function endMove() {
    state.moveId = null;
    state.serviceId = null; state.personId = null; state.date = null; state.time = null;
    state.history = []; state.error = null;
    switchTab('visits');
  }

  var confirmLock = false;
  function confirm() {
    if (confirmLock || state.stage === 'done') return;
    var s = svc(), p = per(), d = date();
    if (!s || !p || !d || !state.time) {
      state.error = appText().fullDayMove;
      if (state.stage !== 'review') return;
      render();
      return;
    }
    confirmLock = true;
    try {
      /* merge latest saved appointments from storage/other tabs, then check again */
      var fresh = load();
      bookings = fresh;
      var cs = appText();

      /* has the chosen time already passed while sitting on review? */
      if (timeHasPassed(state.date, state.time)) {
        state.error = cs.pastTime;
        state.time = null;
        if (state.stage !== 'time') state.history.push(state.stage);
        state.stage = 'time';
        scrollTopNow();
        render({ focusHead: true });
        return;
      }

      var dayFree = freeFor(p, s, d);
      if (!dayFree.free.length) {
        state.error = cs.fullDayMove;
        state.time = null;
        state.date = null;
        state.stage = 'day';
        state.history = [];
        scrollTopNow();
        render({ focusHead: true });
        return;
      }

      var ok = SCH.isFree(p, d, state.time, s.minutes, bookings, { excludeId: state.moveId || undefined });
      if (!ok) {
        state.error = cs.conflict;
        state.time = null;
        if (state.stage !== 'time') state.history.push(state.stage);
        state.stage = 'time';
        scrollTopNow();
        render({ focusHead: true });
        return;
      }

    if (state.moveId) {
      var b = bookingById(state.moveId);
      if (!b) { endMove(); return; }
      b.date = state.date; b.time = state.time;
      recomputeGifts(); save();
      state.lastBookingId = b.id;
      state.lastWasMove = true;
      state.moveId = null;
      state.newBarPearlIndex = -1;
      resetFlowFields();
      state.stage = 'done';
      saveDraft();
      scrollTopNow();
      render({ focusHead: true, glide: 'next' });
      return;
    }

    /* double-check nobody booked this exact person & start time in another tab */
    var dup = bookings.some(function (b) {
      return b.personId === p.id && b.date === state.date && b.time === state.time && !isPast(b);
    });
    if (dup) {
      state.error = appText().conflict;
      state.time = null;
      state.stage = 'time';
      scrollTopNow();
      render({ focusHead: true });
      return;
    }

    var barState = bar ? bar.getState() : null;
    var finalLook = (s.cat === 'nails' && barState && (barState.touched || state.look)) ? barState.nails.slice() : (s.cat === 'nails' && state.look ? state.look.slice() : null);
    var prevFilled = bookings.length % N.loyalty.total;
    var booking = {
      id: newId(), serviceId: s.id, personId: p.id,
      date: state.date, time: state.time, minutes: s.minutes, price: s.price,
      look: finalLook, gift: false, createdAt: new Date().toISOString()
    };
    bookings.push(booking);
    recomputeGifts();
    save();

    state.lastBookingId = booking.id;
    state.lastWasMove = false;
    state.newBarPearlIndex = booking.gift ? N.loyalty.total - 1 : prevFilled;
    carriedLook = null;
    try { window.localStorage.removeItem(LOOKKEY); } catch (e) { /* ignore */ }
    resetFlowFields();
    state.stage = 'done';
    saveDraft();
    scrollTopNow();
    render({ focusHead: true, glide: 'next' });
    } finally {
      confirmLock = false;
    }
  }

  function resetFlowFields() {
    state.serviceId = null; state.personId = null; state.date = null; state.time = null;
    state.look = null; state.lookChosen = false;
    state.history = []; state.error = null;
  }

  function cancelVisit(id) {
    bookings = bookings.filter(function (b) { return b.id !== id; });
    recomputeGifts(); save();
    state.cancelAsk = null;
    state.notice = appText().cancelled;
    if (state.moveId === id) { endMove(); return; }
    render();
  }

  function goBack() {
    if (state.moveId && !state.history.length) { endMove(); return; }
    var flow = stages();
    var prev = state.history.pop();
    while (prev && flow.indexOf(prev) === -1) prev = state.history.pop();
    state.stage = prev || (state.moveId ? 'day' : 'service');
    state.error = null;
    scrollTopNow();
    render({ focusHead: true, glide: 'back' });
  }

  function onClick(ev) {
    var t = ev.target;
    var closest = function (sel) { return t.closest ? t.closest(sel) : null; };

    if (closest('#langBtn')) {
      I.toggle();
      var btn = el('langBtn');
      if (btn) btn.focus();
      return;
    }
    var tabBtn = closest('[data-tab]');
    if (tabBtn) { switchTab(tabBtn.getAttribute('data-tab')); return; }

    var gotoBtn = closest('[data-goto]');
    if (gotoBtn) {
      var target = gotoBtn.getAttribute('data-goto');
      state.error = null;
      /* going back through the crumb keeps everything chosen */
      var flow = stages();
      if (flow.indexOf(target) < flow.indexOf(state.stage)) {
        while (state.history.length && state.history[state.history.length - 1] !== target) state.history.pop();
        if (state.history.length) state.history.pop();
        state.stage = target;
        glideDir = 'back';
        scrollTopNow();
        render({ focusHead: true, glide: 'back' });
      } else {
        goToStage(target, 'next');
      }
      return;
    }

    var btn = closest('[data-act]');
    if (!btn || btn.disabled) return;
    var act = btn.getAttribute('data-act');

    if (act === 'back') goBack();
    else if (act === 'next-step') nextStepAction();
    else if (act === 'cat') { state.catFilter = btn.getAttribute('data-cat'); render(); }
    else if (act === 'svc') pickService(btn.getAttribute('data-id'));
    else if (act === 'person') pickPerson(btn.getAttribute('data-id'));
    else if (act === 'day') pickDay(btn.getAttribute('data-iso'));
    else if (act === 'time') pickTime(btn.getAttribute('data-time'));
    else if (act === 'prev') { state.month = addMonths(state.month, -1); render(); }
    else if (act === 'next') { state.month = addMonths(state.month, 1); render(); }
    else if (act === 'confirm') confirm();
    else if (act === 'keep-original') endMove();
    else if (act === 'see-visits') { state.lastBookingId = null; switchTab('visits'); }
    else if (act === 'restart') { resetFlowFields(); state.lastBookingId = null; state.stage = 'service'; scrollTopNow(); render({ focusHead: true }); }
    else if (act === 'move') startMove(btn.getAttribute('data-id'));
    else if (act === 'cancel') { state.cancelAsk = btn.getAttribute('data-id'); state.notice = null; render(); }
    else if (act === 'cancel-no') { state.cancelAsk = null; render(); }
    else if (act === 'cancel-yes') cancelVisit(btn.getAttribute('data-id'));
  }

  /* keep the live look in sync while painting on the review bar */
  function init() {
    document.documentElement.style.scrollBehavior = 'auto';
    var hash = (window.location.hash || '').replace('#', '');
    if (hash === 'visits' || hash === 'pearls' || hash === 'book') state.tab = hash;

    barHost = document.createElement('div');
    bar = LQ.create(barHost, {
      src: '../' + N.barPhoto.src,
      initial: carriedLook || null,
      touched: !!carriedLook,
      compact: true,
      onChange: function (st) {
        state.look = st.look;
      }
    });
    state.look = bar.getState().nails.slice();

    var hadHashTab = (hash === 'visits' || hash === 'pearls');
    loadDraft(!hadHashTab);
    render();
    document.addEventListener('click', onClick);
    window.addEventListener('hashchange', function () {
      var h = (window.location.hash || '').replace('#', '');
      if ((h === 'book' || h === 'visits' || h === 'pearls') && h !== state.tab) switchTab(h);
    });
    I.onChange(renderAll);
    if ('serviceWorker' in navigator && location.protocol !== 'file:') {
      window.addEventListener('load', function () {
        navigator.serviceWorker.register('../sw.js', { scope: '../' }).catch(function () { /* offline only */ });
      });
    }
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
