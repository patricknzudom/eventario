#!/usr/bin/env python3
"""Ajoute dans lieux.json les coordonnees des lieux qui manquent.

Source : Nominatim (OpenStreetMap), 1 requete par seconde comme demande
par leur politique d'usage. Un lieu non trouve est simplement ignore :
il reste affiche sans distance.

Plusieurs formulations sont essayees pour chaque lieu (nom + adresse,
nom seul, adresse seule, sans suffixe). Un resultat n'est garde que si
son type est un vrai lieu (pas une rue, un quartier ou une ville) et si
ses mots se retrouvent dans le nom trouve.

    python3 tools/geocode-lieux.py
    python3 tools/geocode-lieux.py --max 20
"""
import argparse
import json
import pathlib
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
UA = "Eventario/1.0 (https://patricknzudom.github.io/eventario/)"
VAGUE = re.compile(r"à confirmer|a confirmer|en ligne|online|zoom|internet|\?$", re.I)
VILLES = {"montreal", "quebec", "canada"}
# Villes du Grand Montréal : la ville du lieu sert de suffixe de recherche.
VILLES_GM = {
    "montreal": "Montréal", "montreal-est": "Montréal-Est", "montreal-nord": "Montréal-Nord",
    "laval": "Laval", "longueuil": "Longueuil", "brossard": "Brossard",
    "saint-lambert": "Saint-Lambert", "pointe-claire": "Pointe-Claire",
    "kirkland": "Kirkland", "beaconsfield": "Beaconsfield",
    "dollard-des-ormeaux": "Dollard-des-Ormeaux", "dorval": "Dorval",
    "westmount": "Westmount", "mont-royal": "Mont-Royal", "hampstead": "Hampstead",
    "cote-saint-luc": "Côte-Saint-Luc", "sainte-anne-de-bellevue": "Sainte-Anne-de-Bellevue",
    "saint-laurent": "Saint-Laurent", "lasalle": "LaSalle", "lachine": "Lachine",
    "verdun": "Verdun", "outremont": "Outremont",
}
MOTS_VIDES = {
    "rue", "boul", "boulevard", "avenue", "av", "local", "etage", "salle",
    "montreal", "quebec", "canada", "de", "du", "des", "la", "le", "les",
    "et", "en", "au", "aux", "sur", "sous", "d", "the", "of",
}
DETAILS = re.compile(r"\b(local|bureau|étage|etage|salle|pavillon|porte|case|app)\b", re.I)
TYPES_FAUX = {
    "residential", "administrative", "city", "town", "village", "hamlet",
    "suburb", "neighbourhood", "quarter", "road", "street", "locality",
    "municipality", "county", "state", "region", "postcode", "path",
    "footway", "pedestrian", "city_block", "plot", "allotments",
}
# Grand Montréal : un resultat hors de cette zone est refuse.
BBOX = (45.30, -74.10, 45.80, -73.30)


def sans_accent(s):
    s = unicodedata.normalize("NFD", str(s or ""))
    return "".join(c for c in s if unicodedata.category(c) != "Mn").lower()


def mots_cles(s):
    out = []
    for m in re.findall(r"[a-z0-9]+", sans_accent(s)):
        if len(m) >= 3 and m not in MOTS_VIDES and not m.isdigit():
            out.append(m)
    return out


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


def ville_lieu(venue):
    """Ville du Grand Montréal ecrite a la fin du lieu, sinon None."""
    morceaux = [m.strip() for m in venue.split(",") if m.strip()]
    for m in reversed(morceaux):
        cle = re.sub(r"[^a-z-]", "", sans_accent(re.sub(r"\(.*?\)", "", m)))
        if cle in VILLES_GM:
            return VILLES_GM[cle]
    return None


ABREVIATIONS = [
    (r"\bboul\.(?=\s)", "boulevard"), (r"\bboul\b", "boulevard"),
    (r"\bav\.(?=\s)", "avenue"), (r"\bav\b", "avenue"),
    (r"\bch\.(?=\s)", "chemin"), (r"\bch\b", "chemin"),
    (r"\bpl\.(?=\s)", "place"), (r"\bpl\b", "place"),
]
DETAILS_ADRESSE = re.compile(
    r"\b(\d+e|[0-9]+e)\s+étage|\betage\b|\bsuite\b|\blocal\b|\bbureau\b|\bporte\b|\bcase\b", re.I)


def adresse_propre(venue):
    """Adresse seule, sans etage, local ni bureau, avec les abreviations en clair."""
    morceaux = [m.strip() for m in venue.split(",") if m.strip()]
    adr = None
    for i, m in enumerate(morceaux):
        if not re.search(r"(rue|boul|boulevard|av\.?|avenue|chemin|place|rang|mont[eé]e|all[eé]e|quai)", sans_accent(m)):
            continue
        if re.search(r"\d", m):
            adr = m
            break
        if i > 0 and re.match(r"^\d+[A-Za-z]?(?:-\d+)?$", morceaux[i - 1]):
            adr = morceaux[i - 1] + " " + m
            break
    if not adr:
        return None
    adr = DETAILS_ADRESSE.sub("", adr).strip(" ,")
    for motif, remp in ABREVIATIONS:
        adr = re.sub(motif, remp, adr, flags=re.I)
    return " ".join(adr.split()) or None


def requetes(venue):
    """Formulations essayees dans l'ordre, avec les mots a retrouver."""
    v = venue.strip()
    morceaux = [m.strip() for m in v.split(",") if m.strip()]
    ville = ville_lieu(v)
    exclues = VILLES | ({sans_accent(ville)} if ville else set())
    sans_ville = [m for m in morceaux if sans_accent(m).strip() not in exclues]
    suffixe = (ville or "Montréal") + ", Québec, Canada"
    out = []

    def ajouter(q, mots):
        q = " ".join(q.split()).strip(" ,")
        cle = sans_accent(q)
        if not q or cle in VILLES or cle in {"montreal quebec canada", "montreal quebec"}:
            return
        for deja, _ in out:
            if sans_accent(deja) == cle:
                return
        out.append((q, mots))

    connue = ville is not None or "montreal" in sans_accent(v)
    if re.search(r"qu[eé]bec|canada", v, re.I):
        ajouter(v, mots_cles(v))
    elif connue:
        ajouter(v + ", Québec, Canada", mots_cles(v))
    else:
        ajouter(v + ", " + suffixe, mots_cles(v))
    if sans_ville and len(sans_ville) != len(morceaux):
        ajouter(", ".join(sans_ville) + ", " + suffixe, mots_cles(", ".join(sans_ville)))
    if len(morceaux) >= 2 and not re.match(r"^\d", morceaux[0]):
        nom = morceaux[0]
        ajouter(nom + ", " + suffixe, mots_cles(nom))
        adresse = [m for m in morceaux[1:] if sans_accent(m).strip() not in exclues]
        if adresse:
            ajouter(", ".join(adresse) + ", " + suffixe, mots_cles(", ".join(adresse)))
    if sans_ville:
        propre = [m for m in sans_ville if not DETAILS.search(m)]
        if propre and len(propre) != len(sans_ville):
            ajouter(", ".join(propre) + ", " + suffixe, mots_cles(", ".join(propre)))
        ajouter(", ".join(sans_ville), mots_cles(", ".join(sans_ville)))
    adr = adresse_propre(v)
    if adr:
        ajouter(adr + ", " + suffixe, mots_cles(adr))
    return out


def resultat_valide(r, mots):
    typ = str(r.get("type") or "").lower()
    if typ in TYPES_FAUX:
        return None
    disp = sans_accent(r.get("display_name") or "")
    if not disp:
        return None
    if mots and not any(m in disp for m in mots):
        return None
    try:
        lat = round(float(r["lat"]), 6)
        lon = round(float(r["lon"]), 6)
    except Exception:
        return None
    if not (BBOX[0] <= lat <= BBOX[2] and BBOX[1] <= lon <= BBOX[3]):
        return None
    return [lat, lon]


def norm_lieu(s):
    """Nom comparable : sans accents, ponctuation ni ville à la fin."""
    s = re.sub(r"[^a-z0-9]+", " ", sans_accent(s))
    mots = s.split()
    while mots and mots[-1] in ("montreal", "quebec", "canada", "qc"):
        mots.pop()
    return " ".join(mots)


def nom_court(s):
    return norm_lieu(str(s).split(",")[0])


def index_lieux(lieux):
    complet, court = {}, {}
    for k, v in lieux.items():
        if not (isinstance(v, list) and len(v) == 2):
            continue
        nk = norm_lieu(k)
        if nk:
            complet.setdefault(nk, []).append(v)
        nc = nom_court(k)
        if len(nc) >= 4:
            court.setdefault(nc, []).append(v)
    return complet, court


def coord_proche(venue, complet, court):
    """Réutilise les coordonnées d'un lieu déjà connu au nom très proche."""
    nv = norm_lieu(venue)
    if nv in complet and len(complet[nv]) == 1:
        return complet[nv][0]
    nc = nom_court(venue)
    if len(nc) >= 4 and nc in court and len(court[nc]) == 1:
        return court[nc][0]
    return None


def chercher(venue):
    for requete, mots in requetes(venue):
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
        coord = resultat_valide(liste[0], mots)
        if coord:
            return coord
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
    complet, court = index_lieux(lieux)
    ajoutes = 0
    for venue in manquants:
        coord = coord_proche(venue, complet, court)
        if coord:
            print("  = %s -> %s (lieu proche)" % (venue[:60], coord), flush=True)
        else:
            try:
                coord = chercher(venue)
            except Exception as err:
                print("  ! %s : %s" % (venue[:50], err), flush=True)
                coord = None
        if coord:
            lieux[venue] = coord
            ajoutes += 1
            nv = norm_lieu(venue)
            if nv:
                complet.setdefault(nv, []).append(coord)
            nc = nom_court(venue)
            if len(nc) >= 4:
                court.setdefault(nc, []).append(coord)
            chemin_lieux.write_text(json.dumps(lieux, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
            print("  + %s -> %s" % (venue[:60], coord), flush=True)
    print("%d lieux ajoutes (total %d)" % (ajoutes, len(lieux)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
