#!/usr/bin/env python3
"""Genere abonnement.ics depuis data.json.

Le fichier sert d'abonnement calendrier (webcal) : iPhone, Android, Google
Calendar et Outlook le relisent tout seuls. A relancer apres chaque refresh
de data.json.

    python3 tools/make-ics.py
"""
import json
import datetime
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
SORTIE = ROOT / "abonnement.ics"
NOM = "Eventario - Montreal"

FUSEAU = [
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
    "END:VTIMEZONE",
]


def esc(valeur):
    txt = str(valeur or "")
    return (txt.replace("\\", "\\\\").replace(";", "\\;")
            .replace(",", "\\,").replace("\r\n", "\\n")
            .replace("\n", "\\n"))


def horodatage():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def jour_suivant(ymd):
    d = datetime.date.fromisoformat(ymd) + datetime.timedelta(days=1)
    return d.strftime("%Y%m%d")


def heures(e):
    """DTSTART / DTEND en heure murale de Montreal."""
    d0 = str(e["date"]).replace("-", "")
    h1, m1 = [int(x) for x in str(e.get("startTime") or "0:0").split(":")[:2]]
    fin = e.get("endTime")
    if fin:
        h2, m2 = [int(x) for x in str(fin).split(":")[:2]]
        d1 = jour_suivant(e["date"]) if (h2 < h1 or (h2 == h1 and m2 <= m1)) else d0
    else:
        h2, m2 = h1 + 2, m1
        d1 = d0
        if h2 >= 24:
            h2 -= 24
            d1 = jour_suivant(e["date"])
    return (
        "DTSTART;TZID=America/Toronto:%sT%02d%02d00" % (d0, h1, m1),
        "DTEND;TZID=America/Toronto:%sT%02d%02d00" % (d1, h2, m2),
    )


def evenements(data):
    """Tous les evenements de la fenetre, sans doublon."""
    vus, out = set(), []
    for semaine in data.get("weeks") or []:
        for jour in semaine.get("days") or []:
            for e in jour.get("events") or []:
                cle = (e.get("date"), e.get("title"), e.get("host"))
                if cle in vus:
                    continue
                vus.add(cle)
                out.append(e)
        for e in semaine.get("allWeek") or []:
            cle = (e.get("date"), e.get("title"), e.get("host"))
            if cle in vus:
                continue
            vus.add(cle)
            out.append(e)
    out.sort(key=lambda e: (str(e.get("date") or ""), str(e.get("startTime") or "99"), str(e.get("title") or "")))
    return out


def construire(data):
    lignes = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Eventario//FR",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "X-WR-CALNAME:" + esc(NOM),
        "X-WR-TIMEZONE:America/Toronto",
        "REFRESH-INTERVAL;VALUE=DURATION:PT6H",
        "X-PUBLISHED-TTL:PT6H",
    ] + FUSEAU
    stamp = horodatage()
    for e in evenements(data):
        uid = "%s@eventario" % e.get("id") or "eventario"
        lignes.append("BEGIN:VEVENT")
        lignes.append("UID:%s" % uid)
        lignes.append("DTSTAMP:%s" % stamp)
        if e.get("startTime"):
            debut, fin = heures(e)
            lignes.append(debut)
            lignes.append(fin)
        else:
            lignes.append("DTSTART;VALUE=DATE:%s" % str(e["date"]).replace("-", ""))
            lignes.append("DTEND;VALUE=DATE:%s" % jour_suivant(e["date"]))
        lignes.append("SUMMARY:%s" % esc(e.get("title")))
        if e.get("venue"):
            lignes.append("LOCATION:%s" % esc(e.get("venue")))
        desc = [x for x in (e.get("note"), e.get("sourceUrl")) if x]
        if desc:
            lignes.append("DESCRIPTION:%s" % esc(" ".join(desc)))
        if e.get("sourceUrl"):
            lignes.append("URL:%s" % e["sourceUrl"])
        if e.get("imageUrl"):
            lignes.append("ATTACH;FMTTYPE=image/jpeg:https://patricknzudom.github.io/eventario/%s" % e["imageUrl"])
        if e.get("startTime"):
            lignes.append("BEGIN:VALARM")
            lignes.append("ACTION:DISPLAY")
            lignes.append("DESCRIPTION:%s" % esc(e.get("title")))
            lignes.append("TRIGGER:-PT30M")
            lignes.append("END:VALARM")
        lignes.append("END:VEVENT")
    lignes.append("END:VCALENDAR")
    return "\r\n".join(lignes) + "\r\n"


def main():
    data = json.loads((ROOT / "data.json").read_text(encoding="utf-8"))
    texte = construire(data)
    SORTIE.write_text(texte, encoding="utf-8", newline="")
    n = texte.count("BEGIN:VEVENT")
    print("abonnement.ics : %d evenements" % n)


if __name__ == "__main__":
    main()
