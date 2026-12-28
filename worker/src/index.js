// Cloudflare Worker : calendrier d'un appareil, avec ses seuls événements confirmés.
// GET  /<code>/calendrier.ics -> flux .ics de cet appareil.
// POST /confirmes             -> {code, action:"add", key, event} ou {code, action:"remove", key}.
// L'app vit sur GitHub Pages ; les tests tournent sur une autre origine.
// On renvoie l'origine appelante : rien de secret ne sort sans le code.
function avecCors(res, req) {
  const origine = (req && req.headers.get("origin")) || "https://patricknzudom.github.io";
  const headers = new Headers(res.headers);
  headers.set("access-control-allow-origin", origine);
  headers.set("vary", "origin");
  headers.set("access-control-allow-methods", "GET, POST, OPTIONS");
  headers.set("access-control-allow-headers", "content-type");
  return new Response(res.body, { status: res.status, headers });
}

function codeValide(code) {
  return typeof code === "string" && /^[a-z0-9]{12,64}$/.test(code);
}

// Clé de confirmation : KV limite une clé à 512 octets. Une clé longue
// est remplacée par une empreinte courte, pour ne pas la couper au milieu
// (deux clés coupées au même endroit se confondraient).
function cleCourte(k) {
  const s = String(k == null ? "" : k);
  if (s.length <= 400) return s;
  let h1 = 0x811c9dc5, h2 = 0x01000193;
  for (let i = 0; i < s.length; i++) {
    const c = s.charCodeAt(i);
    h1 = (h1 ^ c) >>> 0;
    h1 = Math.imul(h1, 0x01000193) >>> 0;
    h2 = (h2 + Math.imul(c, i + 1)) >>> 0;
    h2 = Math.imul(h2, 0x85ebca6b) >>> 0;
  }
  return "h:" + s.length.toString(36) + ":" + h1.toString(16) + h2.toString(16);
}

function esc(v) {
  return String(v == null ? "" : v)
    .replace(/\\/g, "\\\\")
    .replace(/;/g, "\\;")
    .replace(/,/g, "\\,")
    .replace(/\r\n/g, "\\n")
    .replace(/\n/g, "\\n");
}

function p(n) {
  return String(n).padStart(2, "0");
}

function jourSuivant(ymd) {
  const d = new Date(ymd + "T00:00:00Z");
  d.setUTCDate(d.getUTCDate() + 1);
  return d.toISOString().slice(0, 10).replace(/-/g, "");
}

function heures(e) {
  const d0 = String(e.date || "").replace(/-/g, "");
  const debut = String(e.startTime || "").split(":").map(Number);
  if (!d0 || debut.length < 2 || isNaN(debut[0])) return null;
  const h1 = debut[0], m1 = debut[1];
  let h2 = h1 + 2, m2 = m1, d1 = d0;
  const fin = String(e.endTime || "").split(":").map(Number);
  if (fin.length === 2 && !isNaN(fin[0])) {
    h2 = fin[0];
    m2 = fin[1];
    if (h2 < h1 || (h2 === h1 && m2 <= m1)) d1 = jourSuivant(e.date);
  } else if (h2 >= 24) {
    h2 -= 24;
    d1 = jourSuivant(e.date);
  }
  return {
    debut: "DTSTART;TZID=America/Toronto:" + d0 + "T" + p(h1) + p(m1) + "00",
    fin: "DTEND;TZID=America/Toronto:" + d1 + "T" + p(h2) + p(m2) + "00"
  };
}

const FUSEAU = [
  "BEGIN:VTIMEZONE",
  "TZID:America/Toronto",
  "X-LIC-LOCATION:America/Toronto",
  "BEGIN:DAYLIGHT",
  "TZOFFSETFROM:-0500",
  "TZOFFSETTO:-0400",
  "TZNAME:EDT",
  "DTSTART:19700308T020000",
  "RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=2SU",
  "END:DAYLIGHT",
  "BEGIN:STANDARD",
  "TZOFFSETFROM:-0400",
  "TZOFFSETTO:-0500",
  "TZNAME:EST",
  "DTSTART:19701101T020000",
  "RRULE:FREQ=YEARLY;BYMONTH=11;BYDAY=1SU",
  "END:STANDARD",
  "END:VTIMEZONE"
];

function flux(events) {
  const crlf = "\r\n";
  const stamp = new Date().toISOString().replace(/[-:]/g, "").replace(/\.\d{3}/, "");
  const lignes = [
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    "PRODID:-//Eventario//FR",
    "CALSCALE:GREGORIAN",
    "METHOD:PUBLISH",
    "X-WR-CALNAME:Eventario - confirmés",
    "X-WR-TIMEZONE:America/Toronto",
    "REFRESH-INTERVAL;VALUE=DURATION:PT1H",
    "X-PUBLISHED-TTL:PT1H"
  ].concat(FUSEAU);
  events
    .slice()
    .sort((a, b) => String(a.date + " " + (a.startTime || "")).localeCompare(String(b.date + " " + (b.startTime || ""))))
    .forEach((e) => {
      const h = heures(e);
      const d0 = String(e.date || "").replace(/-/g, "");
      lignes.push("BEGIN:VEVENT");
      lignes.push("UID:" + String(e.uid || e.key || d0).replace(/[^a-zA-Z0-9._@-]/g, "_") + "@eventario");
      lignes.push("DTSTAMP:" + stamp);
      if (h) {
        lignes.push(h.debut);
        lignes.push(h.fin);
      } else {
        lignes.push("DTSTART;VALUE=DATE:" + d0);
        lignes.push("DTEND;VALUE=DATE:" + jourSuivant(e.date));
      }
      lignes.push("SUMMARY:" + esc(e.title));
      if (e.venue) lignes.push("LOCATION:" + esc(e.venue));
      const desc = [e.note, e.sourceUrl].filter(Boolean).join(" ");
      if (desc) lignes.push("DESCRIPTION:" + esc(desc));
      if (e.sourceUrl) lignes.push("URL:" + String(e.sourceUrl));
      if (e.startTime) {
        lignes.push("BEGIN:VALARM");
        lignes.push("ACTION:DISPLAY");
        lignes.push("DESCRIPTION:" + esc(e.title));
        lignes.push("TRIGGER:-PT30M");
        lignes.push("END:VALARM");
      }
      lignes.push("END:VEVENT");
    });
  lignes.push("END:VCALENDAR");
  return lignes.join(crlf) + crlf;
}

export default {
  async fetch(req, env) {
    const url = new URL(req.url);

    if (req.method === "OPTIONS") return avecCors(new Response(null, { status: 204 }), req);

    if (url.pathname === "/confirmes" && req.method === "POST") {
      let corps;
      try {
        corps = await req.json();
      } catch (err) {
        return avecCors(new Response("json invalide", { status: 400 }), req);
      }
      const code = String((corps && corps.code) || "");
      if (!codeValide(code)) return avecCors(new Response("code invalide", { status: 400 }), req);
      const cle = code + "|" + cleCourte(corps && corps.key);
      if (corps.action === "remove") {
        await env.CONFIRMES.delete(cle);
      } else if (corps.event && corps.event.title) {
        await env.CONFIRMES.put(cle, JSON.stringify(corps.event));
      } else {
        return avecCors(new Response("événement manquant", { status: 400 }), req);
      }
      return avecCors(Response.json({ ok: true }), req);
    }

    const m = url.pathname.match(/^\/([a-z0-9]{12,64})\/calendrier\.ics$/);
    if (m) {
      // Toutes les confirmations de cet appareil, sans limite : le
      // calendrier garde les événements passés pour toujours, la liste
      // dépasse donc 1000 clés avec le temps.
      const cles = [];
      let curseur;
      do {
        const lot = await env.CONFIRMES.list({ prefix: m[1] + "|", limit: 1000, cursor: curseur });
        cles.push(...lot.keys);
        curseur = lot.list_complete ? null : lot.cursor;
      } while (curseur);
      const bruts = await Promise.all(cles.map((k) => env.CONFIRMES.get(k.name)));
      const events = bruts.map((t) => {
        try {
          return JSON.parse(t);
        } catch (err) {
          return null;
        }
      }).filter(Boolean);
      return avecCors(new Response(flux(events), {
        headers: {
          "content-type": "text/calendar; charset=utf-8",
          "cache-control": "max-age=300"
        }
      }), req);
    }

    return avecCors(new Response("introuvable", { status: 404 }), req);
  }
};
