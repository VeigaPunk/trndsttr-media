/* Ateliê Nácar — the website. Every string comes from data.js. */
(function () {
  'use strict';

  var N = window.NACAR;
  var I = window.I18N;
  var LQ = window.NacarLacquer;
  var bar = null;
  var lacquerHead = null;

  function el(id) { return document.getElementById(id); }

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c];
    });
  }
  function t(v) { return esc(I.t(v)); }
  function ui(p, vars) { return esc(I.ui(p, vars)); }
  function text() { return N.text[I.lang]; }

  function person(id) {
    for (var i = 0; i < N.team.length; i++) if (N.team[i].id === id) return N.team[i];
    return null;
  }

  function daysLabel(p) {
    var names = text().team.weekdays;
    var days = p.days.slice().sort(function (a, b) { return a - b; });
    var idx = days.map(function (d) { return (d + 6) % 7; });
    var contiguous = idx.every(function (v, i) { return i === 0 || v === idx[i - 1] + 1; });
    var label = contiguous && idx.length > 1
      ? names[idx[0]] + '–' + names[idx[idx.length - 1]]
      : idx.map(function (v) { return names[v]; }).join(', ');
    return label + ' · ' + p.hours.start + '–' + p.hours.end;
  }

  function headHTML(title, lead) {
    return '<header class="sec__head"><h2>' + title + '</h2>' + (lead ? '<p class="deck">' + lead + '</p>' : '') + '</header>';
  }

  /* ---------- pearl string (the live nacre is in CSS) ---------- */

  function stringHTML(filled, total) {
    var out = '';
    for (var i = 1; i <= total; i++) {
      var cls = 'pearl';
      if (i > filled) cls += ' pearl--empty';
      if (i === total) cls += ' pearl--gift';
      out += '<li class="' + cls + '"></li>';
    }
    return '<ol class="string" role="img" aria-label="' + ui('pearls.stringLabel') + '">' + out + '</ol>';
  }

  /* ---------- sections ---------- */

  function renderHeader() {
    var nav = text().nav;
    var links = [
      ['lacquer', nav.bar], ['services', nav.services], ['team', nav.team],
      ['gallery', nav.gallery], ['studio', nav.studio]
    ];
    el('siteHeader').innerHTML =
      '<div class="wrap hdr__bar">' +
        '<a class="hdr__mark" href="#top">' +
          '<span class="mark" aria-hidden="true"></span>' +
          '<span class="hdr__name">' + esc(N.brand.name) + '</span>' +
        '</a>' +
        '<nav class="hdr__nav" aria-label="' + esc(nav.label) + '"><ul>' +
          links.map(function (l) {
            return '<li><a href="#' + l[0] + '">' + esc(l[1]) + '</a></li>';
          }).join('') +
        '</ul></nav>' +
        '<div class="hdr__side">' +
          '<button class="lang" type="button" id="langBtn" aria-label="' + ui('lang.label') + '">' + ui('lang.code') + '</button>' +
          '<a class="btn btn--sm" href="app/index.html">' + esc(nav.book) + '</a>' +
        '</div>' +
      '</div>';
  }

  function renderHero() {
    var s = text().hero;
    var p = N.heroPhoto;
    el('top').innerHTML =
      '<div class="hero__media">' +
        '<img src="' + esc(p.src) + '" width="' + p.width + '" height="' + p.height + '" alt="' + t(p.alt) + '" fetchpriority="high" decoding="async">' +
      '</div>' +
      '<div class="wrap hero__inner">' +
        '<p class="hero__meta">' + esc(s.meta) + '</p>' +
        '<h1 class="hero__title">' + esc(s.title) + '</h1>' +
        '<p class="hero__tagline">' + esc(s.tagline) + '</p>' +
        '<a class="btn hero__cta" href="app/index.html">' + esc(s.cta) + '</a>' +
      '</div>';
  }

  function renderStatement() {
    var s = text().statement;
    el('house').innerHTML =
      '<div class="wrap statement__inner">' +
        '<p class="statement__quote">' + esc(s.quote) + '</p>' +
        '<p class="statement__text">' + esc(s.body) + '</p>' +
      '</div>';
  }

  function updateLacquerHead() {
    var s = text().barSection;
    lacquerHead.innerHTML = headHTML(esc(s.title), t(s.deck));
  }

  function renderServices() {
    var s = text().services;
    function group(cat, title) {
      var items = N.services.filter(function (x) { return x.cat === cat; });
      return '<div class="svcgroup">' +
        '<h3 class="svcgroup__title">' + esc(title) + '</h3>' +
        '<ul>' + items.map(function (x) {
          var people = x.people.map(function (id) { var p = person(id); return p ? p.name : ''; }).join(' · ');
          return '<li class="svc">' +
            '<div class="svc__row">' +
              '<h4 class="svc__name">' + t(x.name) + '</h4>' +
              '<span class="svc__lead" aria-hidden="true"></span>' +
              '<span class="svc__price">' + esc(I.money(x.price)) + '</span>' +
            '</div>' +
            '<p class="svc__blurb">' + t(x.blurb) + '</p>' +
            '<p class="svc__meta">' +
              '<span>' + esc(I.minutes(x.minutes)) + '</span>' +
              '<span>' + esc(people) + '</span>' +
              (x.signature ? '<span class="svc__sig">' + esc(s.signature) + '</span>' : '') +
            '</p>' +
          '</li>';
        }).join('') + '</ul></div>';
    }
    el('services').innerHTML =
      '<div class="wrap">' +
        headHTML(esc(s.title), esc(s.note)) +
        '<div class="services__lists">' + group('hair', s.hair) + group('nails', s.nails) + '</div>' +
      '</div>';
  }

  function renderTeam() {
    var s = text().team;
    el('team').innerHTML =
      '<div class="wrap">' +
        headHTML(esc(s.title)) +
      '</div>' +
      '<div class="wrap teamrail__wrap">' +
        '<ul class="people" tabindex="0" aria-label="' + esc(s.title) + '">' + N.team.map(function (p) {
          var ph = p.photo;
          return '<li class="person">' +
            '<figure class="person__photo" style="background-image:url(' + esc(ph.src) + ');background-size:' + esc(ph.zoom || 100) + '%;background-position:' + esc(ph.position) + '" role="img" aria-label="' + t(ph.alt) + '"></figure>' +
            '<div class="person__id">' +
              '<h3 class="person__name">' + esc(p.name) + '</h3>' +
              '<p class="person__role">' + t(p.role) + '</p>' +
            '</div>' +
            '<div class="person__body">' +
              '<p class="person__line">' + t(p.line) + '</p>' +
              '<p class="person__note">' + t(p.note) + '</p>' +
              '<p class="person__days">' + esc(daysLabel(p)) + '</p>' +
            '</div>' +
            '<a class="link person__book" href="app/index.html?person=' + encodeURIComponent(p.id) + '">' +
              esc(s.bookWith.replace('{name}', p.name)) + '</a>' +
          '</li>';
        }).join('') + '</ul>' +
        '<p class="teample">' + esc(s.swipeHint) + '</p>' +
      '</div>';
  }

  function renderGallery() {
    var s = text().gallery;
    el('gallery').innerHTML =
      '<div class="wrap">' +
        headHTML(esc(s.title)) +
        '<div class="mosaic">' + N.gallery.map(function (g, i) {
          return '<figure class="plate plate--' + (i + 1) + '">' +
            '<div class="plate__frame">' +
              '<img class="plate__img" src="' + esc(g.src) + '" width="' + g.width + '" height="' + g.height + '" style="object-position:' + esc(g.position) + '" alt="' + t(g.alt) + '" loading="lazy" decoding="async">' +
            '</div>' +
            '<figcaption class="plate__cap">' + t(g.caption) + '</figcaption>' +
          '</figure>';
        }).join('') + '</div>' +
      '</div>';
  }

  function renderStudio() {
    var s = text().studio;
    var st = N.studio;
    var rows = st.hours.map(function (h) {
      return '<div class="hours__row"><dt>' + t(h.label) + '</dt><dd>' + esc(h.open + s.hoursDash + h.close) + '</dd></div>';
    }).join('') +
      '<div class="hours__row hours__row--closed"><dt>' + t(st.closedLabel) + '</dt><dd>' + esc(s.closed) + '</dd></div>';
    el('studio').innerHTML =
      '<div class="wrap">' +
        headHTML(esc(s.title)) +
        '<figure class="studio__photo">' +
          '<img src="' + esc(st.photo.src) + '" width="' + st.photo.width + '" height="' + st.photo.height + '" alt="' + t(st.photo.alt) + '" loading="lazy" decoding="async">' +
        '</figure>' +
        '<div class="studio__grid">' +
          '<div class="studio__copy">' +
            '<p class="lead">' + t(st.copy) + '</p>' +
            '<ul class="studio__details">' + st.details.map(function (d) { return '<li>' + t(d) + '</li>'; }).join('') + '</ul>' +
          '</div>' +
          '<div class="hours">' +
            '<h3 class="hours__title">' + esc(s.hours) + '</h3>' +
            '<dl>' + rows + '</dl>' +
          '</div>' +
        '</div>' +
      '</div>';
  }

  function renderPearls() {
    var s = text().pearls;
    el('pearls').innerHTML =
      '<div class="wrap pearls__inner">' +
        '<div class="pearls__copy">' +
          '<h2>' + esc(s.title) + '</h2>' +
          '<p class="lead">' + t(N.loyalty.copy) + '</p>' +
        '</div>' +
        '<div class="stringwrap">' +
          stringHTML(N.loyalty.total, N.loyalty.total) +
          '<p class="string__cap"><em>' + esc(s.gift) + ':</em> ' + t(N.loyalty.gift) + '</p>' +
        '</div>' +
      '</div>';
  }

  function renderBooking() {
    var s = text().bookingSection;
    el('book').innerHTML =
      '<div class="wrap">' +
        headHTML(esc(s.title)) +
        '<ol class="steps">' + N.steps.map(function (st) {
          return '<li><p class="steps__text">' + t(st) + '</p></li>';
        }).join('') + '</ol>' +
        '<div class="booking__cta">' +
          '<a class="btn" href="app/index.html">' + esc(s.cta) + '</a>' +
          '<p class="booking__note">' + esc(s.note) + '</p>' +
        '</div>' +
      '</div>';
  }

  function renderGetApp() {
    var host = el('getApp');
    if (!host) return;
    /* Only in a normal browser. Inside the Android/iOS wrappers it is not shown at all. */
    if ((I.isEmbedded && I.isEmbedded()) || window.NacarForceHideGetApp) {
      host.hidden = true;
      host.innerHTML = '';
      return;
    }
    host.hidden = false;
    var s = N.getApp[I.lang] || N.getApp.en;
    host.innerHTML =
      '<div class="wrap getapp__inner">' +
        '<div class="getapp__copy">' +
          '<h2>' + esc(s.title) + '</h2>' +
          '<p class="lead">' + esc(s.deck) + '</p>' +
        '</div>' +
        '<div class="getapp__options">' +
          '<div class="getapp__item">' +
            '<a class="btn getapp__btn" href="' + esc(N.getApp.androidUrl) + '" download>' + esc(s.androidBtn) + '</a>' +
            '<p class="getapp__note">' + esc(s.androidNote) + '</p>' +
          '</div>' +
          '<div class="getapp__item">' +
            '<a class="getapp__link" href="' + esc(N.getApp.iosUrl) + '" download>' + esc(s.iosBtn) + '</a>' +
            '<p class="getapp__note">' + esc(s.iosNote) + '</p>' +
          '</div>' +
        '</div>' +
      '</div>';
  }

  function renderFooter() {
    var s = text().footer;
    var nav = text().nav;
    var links = [
      ['#lacquer', nav.bar], ['#services', nav.services], ['#team', nav.team],
      ['#gallery', nav.gallery], ['#studio', nav.studio], ['#book', nav.book]
    ];
    el('siteFooter').innerHTML =
      '<div class="wrap"><div class="ftr__grid">' +
        '<div class="ftr__brand">' +
          '<p class="ftr__name"><span class="mark" aria-hidden="true"></span>' + esc(N.brand.name) + '</p>' +
          '<p>' + esc(text().hero.meta) + '</p>' +
          '<p class="ftr__demo">' + esc(s.demo) + '</p>' +
        '</div>' +
        '<div>' +
          '<h2>' + esc(nav.label) + '</h2>' +
          '<ul>' + links.map(function (l) { return '<li><a href="' + l[0] + '">' + esc(l[1]) + '</a></li>'; }).join('') + '</ul>' +
        '</div>' +
        '<div>' +
          '<h2>' + esc(s.contact) + '</h2>' +
          '<address>' +
            '<a href="mailto:' + esc(N.brand.email) + '">' + esc(N.brand.email) + '</a>' +
            '<p>' + esc(N.brand.address) + '</p>' +
          '</address>' +
        '</div>' +
      '</div></div>';
  }

  /* ---------- the bar ---------- */

  function carryLook(state) {
    if (!state.touched) return;
    try {
      window.localStorage.setItem('nacar.look', JSON.stringify({ nails: state.nails, touched: true }));
    } catch (e) { /* the bar still works, the look just will not travel */ }
    window.location.href = 'app/index.html';
  }

  function buildLacquer() {
    el('lacquer').innerHTML =
      '<div class="wrap"><div id="lacquerHead"></div><div id="barMount"></div></div>';
    lacquerHead = el('lacquerHead');
    updateLacquerHead();
    bar = LQ.create(el('barMount'), {
      src: N.barPhoto.src,
      actions: [{
        id: 'carry',
        label: function () { return I.ui('bar.carriedReady'); },
        disabled: function (st) { return !st.touched; },
        onClick: carryLook
      }]
    });
  }

  /* ---------- wiring ---------- */

  function renderAll() {
    var th = text();
    document.title = N.brand.name + ' — ' + th.hero.meta;
    var desc = document.querySelector('meta[name="description"]');
    if (desc) desc.setAttribute('content', th.hero.tagline + ' ' + th.barSection.deck);
    el('skipLink').textContent = th.nav.skip;
    renderHeader();
    renderHero();
    renderStatement();
    updateLacquerHead();
    renderServices();
    renderTeam();
    renderGallery();
    renderStudio();
    renderPearls();
    renderBooking();
    renderGetApp();
    renderFooter();
    if (bar) bar.refresh();
  }

  function init() {
    buildLacquer();
    renderAll();
    document.addEventListener('click', function (ev) {
      var btn = ev.target.closest ? ev.target.closest('#langBtn') : null;
      if (!btn) return;
      I.toggle();
      var again = el('langBtn');
      if (again) again.focus();
    });
    I.onChange(renderAll);
    if ('serviceWorker' in navigator && location.protocol !== 'file:') {
      window.addEventListener('load', function () {
        navigator.serviceWorker.register('sw.js').catch(function () { /* offline extras only */ });
      });
    }
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
