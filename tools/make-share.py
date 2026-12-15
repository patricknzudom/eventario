#!/usr/bin/env python3
"""Genere une page de partage par evenement (e/<id>.html).

La page porte les balises Open Graph (titre, description, image) : dans
WhatsApp, iMessage ou Instagram, le lien affiche un vrai apercu au lieu
d'une adresse nue. Elle redirige aussitot vers la fiche dans l'app.

    python3 tools/make-share.py
"""
import html
import json
import pathlib
import urllib.parse

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = "https://patricknzudom.github.io/eventario/"
SORTIE = ROOT / "e"

MODELE = """<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{titre} · Eventario</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{lien}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="Eventario">
<meta property="og:title" content="{titre}">
<meta property="og:description" content="{desc}">
{image}
<meta name="twitter:card" content="{carte}">
<meta name="twitter:title" content="{titre}">
<meta name="twitter:description" content="{desc}">
<meta http-equiv="refresh" content="0;url={lien}">
<script>location.replace("{lien_js}");</script>
</head>
<body style="font:16px -apple-system,system-ui,sans-serif;padding:24px;line-height:1.4">
<h1 style="font-size:20px">{titre}</h1>
<p>{desc}</p>
<p><a href="{lien}">Ouvrir dans Eventario</a></p>
</body>
</html>
"""


def evenements(data):
    vus, out = set(), []
    for semaine in data.get("weeks") or []:
        for jour in semaine.get("days") or []:
            for e in jour.get("events") or []:
                if e.get("id") and e["id"] not in vus:
                    vus.add(e["id"])
                    out.append(e)
        for e in semaine.get("allWeek") or []:
            if e.get("id") and e["id"] not in vus:
                vus.add(e["id"])
                out.append(e)
    return out


def description(e):
    quand = e.get("date") or ""
    if e.get("timeLabel"):
        quand += " · " + e["timeLabel"]
    morceaux = [quand, e.get("venue") or "", e.get("note") or ""]
    return " — ".join([m for m in morceaux if m]).strip() or "Événement à Montréal"


def main():
    data = json.loads((ROOT / "data.json").read_text(encoding="utf-8"))
    SORTIE.mkdir(exist_ok=True)
    n = 0
    for e in evenements(data):
        # Cle stable id:<id> : un lien de partage reste valable meme si
        # Muse corrige le titre ou deplace l'evenement.
        lien = BASE + "#e=" + urllib.parse.quote("id:%s" % e["id"], safe="")
        img = e.get("imageUrl")
        image = ""
        if img:
            url = BASE + img
            image = ('<meta property="og:image" content="%s">\n'
                     '<meta name="twitter:image" content="%s">' % (html.escape(url), html.escape(url)))
        page = MODELE.format(
            titre=html.escape(e.get("title") or "Événement"),
            desc=html.escape(description(e)),
            lien=html.escape(lien),
            lien_js=lien.replace('"', "%22"),
            image=image,
            carte="summary_large_image" if img else "summary",
        )
        (SORTIE / ("%s.html" % e["id"])).write_text(page, encoding="utf-8")
        n += 1
    print("e/ : %d pages de partage" % n)


if __name__ == "__main__":
    main()
