/* Availability for the booking app: who works when, what is already taken,
   and which start times are free for a given service. No booking can overlap
   another for the same person, because every slot and every confirmation is
   checked against the same occupied() list. */
(function (root) {
  'use strict';

  var STEP = 30;              /* start times land on the hour and the half hour */
  var LEAD = 60;              /* no booking less than an hour from now, today */
  var DURATIONS = [30, 45, 60, 90, 120];

  function hash(str) {
    var h = 2166136261;
    for (var i = 0; i < str.length; i++) {
      h ^= str.charCodeAt(i);
      h = Math.imul(h, 16777619);
    }
    return h >>> 0;
  }
  function rng(seed) {
    var a = seed >>> 0;
    return function () {
      a = (a + 0x6D2B79F5) >>> 0;
      var t = a;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function toMin(hhmm) {
    var p = String(hhmm).split(':');
    return (+p[0]) * 60 + (+p[1]);
  }
  function toTime(min) {
    return String(Math.floor(min / 60)).padStart(2, '0') + ':' + String(min % 60).padStart(2, '0');
  }
  function iso(date) {
    return date.getFullYear() + '-' + String(date.getMonth() + 1).padStart(2, '0') + '-' + String(date.getDate()).padStart(2, '0');
  }
  function parseISO(s) {
    var p = String(s).split('-');
    return new Date(+p[0], +p[1] - 1, +p[2]);
  }
  function startOfDay(date) { return new Date(date.getFullYear(), date.getMonth(), date.getDate()); }
  function addDays(date, n) { return new Date(date.getFullYear(), date.getMonth(), date.getDate() + n); }
  function sameDay(a, b) { return iso(a) === iso(b); }

  function hoursFor(person, date) {
    if (person.days.indexOf(date.getDay()) === -1) return null;
    var start = toMin(person.hours.start), end = toMin(person.hours.end);
    return { start: start, end: end };
  }

  function subtract(range, cut) {
    if (!cut || cut[1] <= range[0] || cut[0] >= range[1]) return [range];
    var out = [];
    if (cut[0] > range[0]) out.push([range[0], Math.min(cut[0], range[1])]);
    if (cut[1] < range[1]) out.push([Math.max(cut[1], range[0]), range[1]]);
    return out;
  }

  /* Other clients already in the book, plus the person's break.
     Deterministic per person and day, so the same day always looks the same. */
  function studioBusy(person, date) {
    var h = hoursFor(person, date);
    if (!h) return [];
    var r = rng(hash(person.id + '|' + iso(date)));
    var brk = person.break ? [toMin(person.break.start), toMin(person.break.end)] : null;
    var ranges = subtract([h.start, h.end], brk);
    var blocks = [];
    var count = 1 + Math.floor(r() * 3);
    for (var i = 0; i < count; i++) {
      var placed = false;
      for (var attempt = 0; attempt < 12 && !placed; attempt++) {
        var total = 0, j;
        for (j = 0; j < ranges.length; j++) total += ranges[j][1] - ranges[j][0];
        if (total < 45) break;
        var pick = r() * total, idx = 0;
        for (; idx < ranges.length; idx++) {
          var len = ranges[idx][1] - ranges[idx][0];
          if (pick <= len) break;
          pick -= len;
        }
        if (idx >= ranges.length) idx = ranges.length - 1;
        var range = ranges[idx];
        var dur = DURATIONS[Math.floor(r() * DURATIONS.length)];
        var span = range[1] - range[0] - dur;
        if (span < 0) continue;
        var start = range[0] + Math.round(r() * Math.floor(span / 15)) * 15;
        blocks.push([start, start + dur]);
        ranges = ranges.slice(0, idx).concat(subtract(range, [start, start + dur]), ranges.slice(idx + 1));
        placed = true;
      }
    }
    var all = blocks.slice();
    if (brk) all.push(brk);
    return all;
  }

  /* Everything that stops `personId` from taking a new booking that day. */
  function occupied(person, date, bookings, excludeId) {
    var out = studioBusy(person, date);
    var day = iso(date);
    for (var i = 0; i < bookings.length; i++) {
      var b = bookings[i];
      if (b.id === excludeId) continue;
      if (b.personId !== person.id || b.date !== day) continue;
      var s = toMin(b.time);
      out.push([s, s + b.minutes]);
    }
    return out;
  }

  function overlaps(a, b) { return a[0] < b[1] && a[1] > b[0]; }

  /* All start times for a service, split into free and taken. */
  function freeSlots(person, date, minutes, bookings, opts) {
    opts = opts || {};
    var h = hoursFor(person, date);
    if (!h) return { closed: true, free: [], taken: [], all: [] };
    var occ = occupied(person, date, bookings || [], opts.excludeId);
    var now = opts.now || new Date();
    var step = opts.step || STEP;
    /* a day before today can never have free times */
    if (startOfDay(date).getTime() < startOfDay(now).getTime()) return { closed: false, free: [], taken: [], all: [] };
    var earliest = -Infinity;
    if (sameDay(date, now)) earliest = now.getHours() * 60 + now.getMinutes() + LEAD;
    var free = [], taken = [], all = [];
    var first = Math.ceil(h.start / step) * step;
    for (var t = first; t + minutes <= h.end; t += step) {
      if (t < earliest) continue;
      var slot = [t, t + minutes];
      var clash = false;
      for (var i = 0; i < occ.length; i++) {
        if (overlaps(slot, occ[i])) { clash = true; break; }
      }
      var label = toTime(t);
      all.push(label);
      if (clash) taken.push(label); else free.push(label);
    }
    return { closed: false, free: free, taken: taken, all: all };
  }

  /* The single gate used before a booking is written. */
  function isFree(person, date, time, minutes, bookings, opts) {
    var res = freeSlots(person, date, minutes, bookings, opts);
    return res.free.indexOf(time) !== -1;
  }

  /* Does any booking overlap another one for the same person? Used by the tests. */
  function findClash(person, date, time, minutes, bookings, excludeId) {
    var start = toMin(time), slot = [start, start + minutes];
    var occ = occupied(person, date, bookings, excludeId);
    for (var i = 0; i < occ.length; i++) if (overlaps(slot, occ[i])) return occ[i];
    return null;
  }

  root.NacarSchedule = {
    STEP: STEP, LEAD: LEAD,
    hash: hash, rng: rng, toMin: toMin, toTime: toTime,
    iso: iso, parseISO: parseISO, startOfDay: startOfDay, addDays: addDays, sameDay: sameDay,
    hoursFor: hoursFor, studioBusy: studioBusy, occupied: occupied,
    freeSlots: freeSlots, isFree: isFree, findClash: findClash
  };
})(typeof window !== 'undefined' ? window : globalThis);
