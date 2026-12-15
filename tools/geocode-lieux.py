#!/usr/bin/env python3
"""Ajoute dans lieux.json les coordonnees des lieux qui manquent.

Source : Nominatim (OpenStreetMap), 1 requete par seconde comme demande
par leur politique d'usage. Un lieu non trouve est simplement ignore :
il reste affiche sans distance.

    python3 tools/geocode-lieux.py
    python3 tools/geocode-lieux.py --max 20
"""
import argparse
import json
import pathlib
import re
import sys
import time
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
UA = "Eventario/1.0 (https://patricknzudom.github.io/eventario/)"
VAGUE = re.compile(r"à confirmer|a confirmer|en ligne|online|zoom|internet|\?$", re.I)


def lieux_evenements(data):
    out = set()
    for w in data.get("weeks") or []:
        for jour in w.get("days") or []:
            for e in jour.get("events") or []:
                v = str(e.get("venue") or "").strip()
                if v:
                    out.add(v)
        for e in w.get("allWeek") or []:
            v = str(e.get("venue") or "").strip()
            if v:
                out.add(v)
    return out


def chercher(venue):
    requete = venue if "montréal" in venue.lower() or "montreal" in venue.lower() else venue + ", Montréal, Québec, Canada"
    params = urllib.parse.urlencode({"q": requete, "format": "json", "limit": 1, "countrycodes": "ca"})
    url = "https://nominatim.openstreetmap.org/search?" + params
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as rep:
        liste = json.loads(rep.read().decode("utf-8", "ignore"))
    if not liste:
        return None
    r = liste[0]
    try:
        return [round(float(r["lat"]), 6), round(float(r["lon"]), 6)]
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max", type=int, default=500)
    args = ap.parse_args()

    chemin_lieux = ROOT / "lieux.json"
    lieux = json.loads(chemin_lieux.read_text(encoding="utf-8")) if chemin_lieux.exists() else {}
    data = json.loads((ROOT / "data.json").read_text(encoding="utf-8"))
    manquants = sorted(v for v in lieux_evenements(data) if v not in lieux and not VAGUE.search(v))
    manquants = manquants[: args.max]
    print("%d lieux sans coordonnees" % len(manquants))
    ajoutes = 0
    for i, venue in enumerate(manquants, 1):
        try:
            coord = chercher(venue)
        except Exception as err:
            print("  ! %s : %s" % (venue[:50], err))
            coord = None
        if coord:
            lieux[venue] = coord
            ajoutes += 1
            chemin_lieux.write_text(json.dumps(lieux, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
            print("  + %s -> %s" % (venue[:60], coord))
        time.sleep(1.1)
    print("%d lieux ajoutes (total %d)" % (ajoutes, len(lieux)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
