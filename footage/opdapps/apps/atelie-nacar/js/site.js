/* Website rendering. Everything it prints comes from data.js. */
(function () {
  const DATA = window.NACAR;
  const $ = function (sel) { return document.querySelector(sel); };

  /* ---------- services ---------- */
  function renderServices() {
    ["hair", "nails"].forEach(function (group) {
      const list = document.getElementById("svc-" + group);
      if (!list) return;
      list.innerHTML = DATA.services.filter(function (s) { return s.group === group; }).map(function (s) {
        const name = N.L(s.name);
        return '' +
        '<li class="svc">' +
          '<h4 class="svc-name">' + N.esc(name) + '</h4>' +
          '<p class="svc-desc">' + N.esc(N.L(s.desc)) + '</p>' +
          '<p class="svc-side">' +
            '<span class="svc-price tnum">' + N.price(s.price) + '</span>' +
            '<span class="svc-min tnum">' + N.esc(N.t("services.min", { n: s.minutes })) + '</span>' +
          '</p>' +
          '<a class="svc-book" href="app/index.html?service=' + encodeURIComponent(s.id) + '" ' +
            'aria-label="' + N.esc(N.t("services.book", { name: name })) + '">' +
            '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">' +
            '<path d="M5 12h13"/><path d="M13 7l5 5-5 5"/></svg></a>' +
        '</li>';
      }).join("");
    });
  }

  /* ---------- team ---------- */
  function renderTeam() {
    const list = document.getElementById("team-list");
    if (!list) return;
    list.innerHTML = DATA.team.map(function (p, i) {
      const takes = DATA.services.filter(function (s) { return s.people.indexOf(p.id) >= 0; })
        .map(function (s) { return N.L(s.name); });
      return '' +
      '<li class="member">' +
        '<div class="member-top">' +
          '<span class="member-no tnum">' + (i < 9 ? "0" + (i + 1) : i + 1) + '</span>' +
          '<span class="member-mark" aria-hidden="true">' + N.esc(p.initials) + '</span>' +
        '</div>' +
        '<h3 class="member-name">' + N.esc(p.name) + '</h3>' +
        '<p class="member-role">' + N.esc(N.L(p.role)) + '</p>' +
        '<p class="member-bio">' + N.esc(N.L(p.bio)) + '</p>' +
        '<p class="member-does"><span class="kicker">' + N.esc(N.t("team.does")) + '</span> ' +
          N.esc(takes.join(" · ")) + '</p>' +
      '</li>';
    }).join("");
  }

  /* ---------- gallery ---------- */
  function renderGallery() {
    const grid = document.getElementById("gallery-grid");
    if (!grid) return;
    grid.innerHTML = DATA.gallery.map(function (g, i) {
      const span = g.span ? " g-item--" + g.span : "";
      return '' +
      '<figure class="g-item' + span + '">' +
        '<img src="' + N.esc(g.img) + '" width="900" height="1200" loading="lazy" alt="' + N.esc(N.L(g.caption)) + '">' +
        '<figcaption>' + N.esc(N.L(g.caption)) + '</figcaption>' +
      '</figure>';
    }).join("");
  }

  /* ---------- hero, studio ---------- */
  function renderHero() {
    const img = $("#hero-img"), cap = $("#hero-cap");
    if (!img) return;
    img.src = DATA.hero.img;
    img.alt = N.L(DATA.hero.alt);
    cap.textContent = N.L(DATA.hero.caption);
  }

  function renderStudio() {
    const img = $("#studio-img");
    if (!img) return;
    img.alt = N.L(DATA.studio.imgAlt);
    $("#studio-body").textContent = N.L(DATA.studio.body);
    const hours = $("#studio-hours");
    hours.innerHTML = DATA.studio.hoursLines.map(function (l) {
      return '<span class="line">' + N.esc(N.L(l)) + '</span>';
    }).join("");
    const addr = $("#studio-addr");
    addr.innerHTML = '<span class="line">' + N.esc(N.L(DATA.studio.address)) + '</span>' +
      '<span class="line muted">' + N.esc(N.L(DATA.studio.city)) + '</span>';
    $("#studio-details").innerHTML = DATA.studio.details.map(function (d) {
      return '<li>' + N.esc(N.L(d)) + '</li>';
    }).join("");
  }

  /* ---------- how to book + pearls ---------- */
  function renderHow() {
    const steps = $("#how-steps");
    if (!steps) return;
    const lines = N.t("how.steps");
    if (!Array.isArray(lines)) return;
    steps.innerHTML = lines.map(function (line, i) {
      return '<li class="step"><span class="step-no tnum" aria-hidden="true">' + (i + 1) + '</span>' +
        '<span class="step-text">' + N.esc(line) + '</span></li>';
    }).join("");
  }

  function renderPearls() {
    const strip = $("#pearl-string"), count = $("#pearls-count");
    if (!strip) return;
    const p = Booking.pearls();
    let html = "";
    for (let i = 0; i < p.size; i++) {
      html += '<span class="pearl' + (i < p.filled ? " pearl--on" : "") + '"></span>';
    }
    strip.innerHTML = html;
    strip.setAttribute("aria-label", N.t("pearls.aria", { n: p.filled }));
    if (p.gift) count.textContent = N.t("pearls.gift");
    else if (p.total === 0) count.textContent = N.t("pearls.none");
    else count.textContent = N.t("pearls.count", { n: p.filled });
  }

  /* ---------- Lacquer Bar ---------- */
  let bar = null;
  function mountBar() {
    const root = $("#lacquer-mount");
    if (!root) return;
    bar = LacquerBar.mount(root, {
      showUse: true,
      onUse: function () {
        /* the look is already saved; carry it into the app */
        window.location.href = "app/index.html";
      }
    });
  }

  /* ---------- paint everything ---------- */
  function renderAll() {
    N.applyI18n(document);
    renderHero();
    renderServices();
    renderTeam();
    renderGallery();
    renderStudio();
    renderHow();
    renderPearls();
  }

  N.langButton($("#lang-head"));
  N.langButton($("#lang-foot"));

  renderAll();
  mountBar();

  N.onLang(function () {
    renderAll();
    if (bar) bar.redraw();
  });

  /* a booking made in the app should be visible here if the person comes back */
  window.addEventListener("pageshow", renderPearls);
})();
