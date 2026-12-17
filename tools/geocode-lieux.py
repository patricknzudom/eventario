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


def requetes(venue):
    """Requetes essayees dans l'ordre : nom + adresse, nom seul, adresse
    seule, puis la chaine telle quelle. Nominatim echoue souvent sur
    « nom, adresse, Montreal » mais trouve « nom, Montreal »."""
    v = venue.strip()
    ville = "montréal" in v.lower() or "montreal" in v.lower()
    out = []

    def ajouter(q):
        q = " ".join(q.split()).strip(" ,")
        if q and q not in out:
            out.append(q)

    ajouter(v if ville else v + ", Montréal, Québec, Canada")
    morceaux = [m.strip() for m in v.split(",") if m.strip()]
    if len(morceaux) >= 2:
        nom = morceaux[0]
        if not re.match(r"^\d", nom):
            ajouter(nom + ", Montréal, Québec, Canada")
            ajouter(", ".join(morceaux[1:]) + ("" if ville else ", Montréal, Québec, Canada"))
    ajouter(v)
    return out


def chercher(venue):
    for requete in requetes(venue):
        params = urllib.parse.urlencode({"q": requete, "format": "json", "limit": 1, "countrycodes": "ca"})
        url = "https://nominatim.openstreetmap.org/search?" + params
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
        time.sleep(1.1)
        try:
            with urllib.request.urlopen(req, timeout=15) as rep:
                liste = json.loads(rep.read().decode("utf-8", "ignore"))
        except Exception:
            continue
        if not liste:
            continue
        try:
            return [round(float(liste[0]["lat"]), 6), round(float(liste[0]["lon"]), 6)]
        except Exception:
            continue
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
    for venue in manquants:
        try:
            coord = chercher(venue)
        except Exception as err:
            print("  ! %s : %s" % (venue[:50], err), flush=True)
            coord = None
        if coord:
            lieux[venue] = coord
            ajoutes += 1
            chemin_lieux.write_text(json.dumps(lieux, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
            print("  + %s -> %s" % (venue[:60], coord), flush=True)
    print("%d lieux ajoutes (total %d)" % (ajoutes, len(lieux)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
