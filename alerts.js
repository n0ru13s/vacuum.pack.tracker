// Alert wording, shared by the page and the offline worker (sw.js). The alerts service only knows dates;
// the notification's words are put together here, on the phone, from what the phone has stored.
(function (root) {
  "use strict";
  function pad(n) { return n < 10 ? "0" + n : "" + n; }
  function today(d) { d = d || new Date(); return d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate()); }
  function parse(s) { var p = String(s || "").slice(0, 10).split("-"); return new Date(+p[0] || 2000, (+p[1] || 1) - 1, +p[2] || 1); }
  function diff(a, b) { return Math.round((parse(a) - parse(b)) / 86400000); }
  function weekday(s) { return parse(s).toLocaleDateString("en-CA", { weekday: "long" }); }
  // The same units as the list: days up to 13, weeks up to 8, months up to 23, then years. Rounded down.
  function dur(n) { n = Math.abs(n); if (n < 14) return n + (n === 1 ? " day" : " days"); if (n < 61) return Math.floor(n / 7) + " weeks"; if (n < 730) return Math.floor(n / 30.4375) + " months"; return Math.floor(n / 365) + " years"; }
  function when(n, date) { return n === 0 ? "today" : n === 1 ? "tomorrow" : weekday(date); }
  function where(e) { return (e.location ? e.location + " · " : "") + (e.code ? "code " + e.code : "no code"); }
  function names(list) {
    var n = list.map(function (e) { return e.name || "Untitled"; });
    if (n.length > 3) return n.slice(0, 2).join(", ") + ", and " + (n.length - 2) + " more";
    if (n.length === 3) return n[0] + ", " + n[1] + ", and " + n[2];
    return n.join(" and ");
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
    if (prefs.upcoming !== false && up.length) {
      var f = up[0], fn = diff(f.useBy, day);
      if (up.length === 1) out.push({ tag: "vpt-coming", title: "Use " + (f.name || "Untitled") + (fn === 0 ? " today" : " by " + when(fn, f.useBy)), body: where(f) });
      else out.push({ tag: "vpt-coming", title: up.length + " things to use " + (lead >= 7 ? "this week" : "soon"), body: names(up) + ". The first is due " + when(fn, f.useBy) + "." });
    }
    if (prefs.past !== false && past.length && dow === 1) {
      var p = past[0];
      if (past.length === 1) out.push({ tag: "vpt-past", title: (p.name || "Untitled") + " is " + dur(diff(p.useBy, day)) + " past date", body: where(p) + ". Use it or mark it used." });
      else out.push({ tag: "vpt-past", title: past.length + " things are past date", body: names(past) + ". Use them or mark them used." });
    }
    // A nudge always has to show something. This covers the rare case where the phone and the service disagree.
    if (!out.length) out.push({ tag: "vpt-check", title: "Check your vacuum packed items", body: "Something may be due. Open the app to see." });
    return out;
  }
  var TEST = { tag: "vpt-test", title: "Test alert", body: "Alerts are working on this phone." };
  root.VPTAlerts = { compose: compose, dates: dates, today: today, TEST: TEST, DATA: "vpt-data", FILE: "alerts-data" };
})(typeof self !== "undefined" ? self : this);
