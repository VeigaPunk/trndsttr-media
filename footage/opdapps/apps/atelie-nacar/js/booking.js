/* Availability and the booking ledger. Everything is local to this device. */
window.Booking = (function () {
  const KEY = "nacar.bookings.v1";
  const DATA = window.NACAR;
  const STEP = 30;          /* appointment grid, in minutes */
  const BUFFER = 30;        /* no slot starting sooner than this from now */

  function hoursFor(dateObj) {
    const h = DATA.hours[dateObj.getDay()];
    return h ? { open: h[0], close: h[1] } : null;
  }

  function eligible(serviceId) {
    const s = N.service(serviceId);
    return s ? s.people.slice() : [];
  }

  function worksDay(personId, dateObj) {
    const p = N.person(personId);
    if (!p) return false;
    if (!hoursFor(dateObj)) return false;
    if ((p.offDays || []).indexOf(dateObj.getDay()) >= 0) return false;
    return true;
  }

  function list() {
    const all = N.store.get(KEY, []);
    if (!Array.isArray(all)) return [];
    return all.slice().sort(function (a, b) {
      if (a.date !== b.date) return a.date < b.date ? -1 : 1;
      return a.time < b.time ? -1 : a.time > b.time ? 1 : 0;
    });
  }

  function save(all) { return N.store.set(KEY, all); }

  function overlaps(aStart, aEnd, bStart, bEnd) {
    return aStart < bEnd && bStart < aEnd;
  }

  function startMinutes(iso, time) {
    return N.timeToMinutes(time);
  }

  function endMinutes(iso, time, minutes) {
    return N.timeToMinutes(time) + minutes;
  }

  function busyFor(personId, iso, excludeId) {
    return list().filter(function (b) {
      return b.personId === personId && b.date === iso && b.id !== excludeId;
    });
  }

  function nowMinutes() {
    const d = new Date();
    return d.getHours() * 60 + d.getMinutes();
  }

  function isPast(iso, startMin) {
    const today = N.todayISO();
    if (iso < today) return true;
    if (iso === today && startMin <= nowMinutes() + BUFFER) return true;
    return false;
  }

  /* Which people can take this service at this exact slot? */
  function freePeople(iso, time, serviceId, wanted, excludeId) {
    const svc = N.service(serviceId);
    if (!svc) return [];
    const dateObj = N.fromISO(iso);
    const h = hoursFor(dateObj);
    if (!h) return [];
    const start = N.timeToMinutes(time);
    const end = start + svc.minutes;
    if (start < h.open || end > h.close) return [];
    if (isPast(iso, start)) return [];
    let pool = eligible(serviceId);
    if (wanted && wanted !== "any") pool = pool.filter(function (id) { return id === wanted; });
    return pool.filter(function (personId) {
      if (!worksDay(personId, dateObj)) return false;
      const busy = busyFor(personId, iso, excludeId);
      for (let i = 0; i < busy.length; i++) {
        const bs = N.timeToMinutes(busy[i].time);
        if (overlaps(start, end, bs, bs + busy[i].minutes)) return false;
      }
      return true;
    });
  }

  /* Every slot of the day, taken ones included so the grid stays honest. */
  function slotsForDay(iso, serviceId, wanted, excludeId) {
    const svc = N.service(serviceId);
    if (!svc) return [];
    const dateObj = N.fromISO(iso);
    const h = hoursFor(dateObj);
    if (!h) return [];
    const out = [];
    for (let m = h.open; m + svc.minutes <= h.close; m += STEP) {
      const time = N.minutesToTime(m);
      if (isPast(iso, m)) continue;
      out.push({ time: time, minutes: m, people: freePeople(iso, time, serviceId, wanted, excludeId) });
    }
    return out;
  }

  function dayHasSlots(iso, serviceId, wanted) {
    return slotsForDay(iso, serviceId, wanted).some(function (s) { return s.people.length > 0; });
  }

  /* The next N calendar days, starting today. */
  function days(count) {
    const out = [];
    const base = new Date();
    base.setHours(0, 0, 0, 0);
    for (let i = 0; i < count; i++) {
      const d = new Date(base.getFullYear(), base.getMonth(), base.getDate() + i);
      out.push(N.toISO(d));
    }
    return out;
  }

  function makeRef() {
    return "N" + Math.random().toString(36).slice(2, 6).toUpperCase() + N.toISO(new Date()).slice(5).replace("-", "");
  }

  /* Create a booking. Returns {ok, booking} or {ok:false, reason}. */
  function add(input) {
    const svc = N.service(input.serviceId);
    if (!svc) return { ok: false, reason: "generic" };
    let personId = input.personId;
    const free = freePeople(input.date, input.time, input.serviceId, personId, null);
    if (!free.length) return { ok: false, reason: isPast(input.date, N.timeToMinutes(input.time)) ? "past" : "conflict" };
    if (personId === "any") personId = free[0];

    const all = list();
    const booking = {
      id: "b" + Date.now().toString(36) + Math.random().toString(36).slice(2, 6),
      ref: makeRef(),
      serviceId: svc.id,
      personId: personId,
      date: input.date,
      time: input.time,
      minutes: svc.minutes,
      price: svc.price,
      look: svc.look ? (input.look || null) : null,
      name: input.name || "",
      phone: input.phone || "",
      createdAt: new Date().toISOString()
    };
    all.push(booking);
    if (!save(all)) return { ok: false, reason: "generic" };
    return { ok: true, booking: booking };
  }

  function find(id) {
    return list().filter(function (b) { return b.id === id; })[0] || null;
  }

  /* Move an existing appointment. */
  function move(id, patch) {
    const all = list();
    const b = all.filter(function (x) { return x.id === id; })[0];
    if (!b) return { ok: false, reason: "generic" };
    const date = patch.date || b.date;
    const time = patch.time || b.time;
    const wanted = patch.personId || b.personId;
    const free = freePeople(date, time, b.serviceId, wanted, id);
    if (!free.length) {
      return { ok: false, reason: isPast(date, N.timeToMinutes(time)) ? "past" : "conflict" };
    }
    b.date = date;
    b.time = time;
    if (wanted !== "any") b.personId = wanted; else b.personId = free[0];
    if (!save(all)) return { ok: false, reason: "generic" };
    return { ok: true, booking: b };
  }

  function cancel(id) {
    const all = list().filter(function (b) { return b.id !== id; });
    return save(all);
  }

  /* Pearls: one per appointment kept on this device, tenth is a gift. */
  function pearls() {
    const size = DATA.pearls.size;
    const total = list().length;
    let filled = total % size;
    const gift = total > 0 && filled === 0;
    if (gift) filled = size;
    return { total: total, size: size, filled: filled, gift: gift };
  }

  return {
    list: list, add: add, move: move, cancel: cancel, find: find,
    slotsForDay: slotsForDay, dayHasSlots: dayHasSlots, freePeople: freePeople,
    days: days, pearls: pearls, worksDay: worksDay, hoursFor: hoursFor, eligible: eligible
  };
})();
