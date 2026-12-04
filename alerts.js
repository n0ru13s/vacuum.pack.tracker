// Alert wording, shared by the page and the offline worker (sw.js). The alerts service only knows dates;
// the notification's words are put together here, on the phone, from what the phone has stored.
(function (root) {
  "use strict";
  function pad(n) { return n < 10 ? "0" + n : "" + n; }
  function today(d) { d = d || new Date(); return d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate()); }
  function parse(s) { var p = String(s || "").slice(0, 10).split("-"); return new Date(+p[0] || 2000, (+p[1] || 1) - 1, +p[2] || 1); }
  function diff(a, b) { return Math.round((parse(a) - parse(b)) / 86400000); }
  function weekday(s) { return parse(s).toLocaleDateString("en-CA", { weekday: "long" }); }
  // How a day reads in a title: today, tomorrow, the weekday within the week, otherwise the date.
  function when(n, date) { return n === 0 ? "today" : n === 1 ? "tomorrow" : n < 7 ? weekday(date) : parse(date).toLocaleDateString("en-CA", { month: "short", day: "numeric" }); }
  function count(n) { return n === 1 ? "1 thing" : n + " things"; }
  // Names go one per line, never in the title, so a long name only wraps. At most five; the rest is counted.
  var MAX = 5;
  function lines(list, extra) {
    var out = list.slice(0, MAX).map(function (e) { return e.name || "Untitled"; });
    if (list.length > MAX) out.push((list.length - MAX) + " more");
    return out.concat(extra || []).join("\n");
  }
  // What the phone sends the service: nothing but the dates of what is still sealed.
  function dates(entries) {
    var seen = {}, out = [];
    (entries || []).forEach(function (e) { if (e.status === "active" && /^\d{4}-\d{2}-\d{2}$/.test(e.useBy || "") && !seen[e.useBy]) { seen[e.useBy] = 1; out.push(e.useBy); } });
    return out.sort();
  }
  // The notifications to show now. day is the ISO date; dow is the weekday number, 0 for Sunday.
  function compose(entries, prefs, day, dow) {
    prefs = prefs || {};
    var lead = prefs.lead == null ? 3 : prefs.lead, out = [], up = [], past = [];
    (entries || []).forEach(function (e) {
      if (e.status !== "active" || !e.useBy) return;
      var n = diff(e.useBy, day);
      if (n < 0) past.push(e); else if (n <= lead) up.push(e);
    });
    var by = function (a, b) { return a.useBy < b.useBy ? -1 : a.useBy > b.useBy ? 1 : (a.name || "").localeCompare(b.name || ""); };
    up.sort(by); past.sort(by);
    // The title counts what is due on the soonest day. Anything due later is one line at the end.
    if (prefs.upcoming !== false && up.length) {
      var first = up[0].useBy, fn = diff(first, day);
      var soon = up.filter(function (e) { return e.useBy === first; }), later = up.slice(soon.length);
      var last = later.length ? later[later.length - 1].useBy : null;
      out.push({ tag: "vpt-coming", title: count(soon.length) + " to use " + (fn === 0 ? "today" : "by " + when(fn, first)),
        body: lines(soon, later.length ? [later.length + " more by " + when(diff(last, day), last)] : null) });
    }
    if (prefs.past !== false && past.length && dow === 1)
      out.push({ tag: "vpt-past", title: count(past.length) + (past.length === 1 ? " is" : " are") + " past date", body: lines(past) });
    // A nudge always has to show something. This covers the rare case where the phone and the service disagree.
    if (!out.length) out.push({ tag: "vpt-check", title: "Check your vacuum packed items", body: "Something may be due. Open the app to see." });
    return out;
  }
  var TEST = { tag: "vpt-test", title: "Test alert", body: "Alerts are working on this phone." };
  root.VPTAlerts = { compose: compose, dates: dates, today: today, TEST: TEST, DATA: "vpt-data", FILE: "alerts-data" };
})(typeof self !== "undefined" ? self : this);
