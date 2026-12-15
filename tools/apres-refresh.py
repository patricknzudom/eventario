#!/usr/bin/env python3
"""Chaine complete apres chaque refresh de data.json (Muse).

Etapes :
1. prune.py : retire les jours passes.
2. Valide data.json (structure, champs requis, dates, JSON).
3. Retire les champs morts : comments, alreadyInCalendar, pickStatus.
4. Dédoublonne (même source, date, heure et titre).
5. Donne un id stable a chaque evenement (registre tools/ids.json).
6. fetch-images.py     : affiches manquantes (og:image).
7. mirror-images.py    : copie les images distantes dans img/affiches/.
8. make-share.py       : e/<id>.html.
9. geocode-lieux.py    : coordonnees des lieux nouveaux dans lieux.json.

Si un controle echoue, le script s'arrete sans ecrire data.json.

    python3 tools/apres-refresh.py              # tout
    python3 tools/apres-refresh.py --rapide     # sans reseau (ni images ni lieux)
"""
import argparse
import datetime
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data.json"
REGISTRE = ROOT / "tools" / "ids.json"
CHAMPS_MORTS = ("comments", "alreadyInCalendar", "pickStatus")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def evenements(data):
    out = []
    for w in data.get("weeks") or []:
        for jour in w.get("days") or []:
            out.extend(jour.get("events") or [])
        out.extend(w.get("allWeek") or [])
    return out


def norm_titre(t):
    return re.sub(r"\s+", " ", str(t or "").strip().lower())


def base_cle(e):
    return "%s|%s|%s" % (e.get("sourceUrl") or "", e.get("date") or "", e.get("startTime") or "")


def cle_evenement(e):
    return base_cle(e) + "|" + norm_titre(e.get("title"))


def valider(data):
    erreurs = []
    if not isinstance(data, dict):
        return ["data.json n'est pas un objet"]
    if not isinstance(data.get("weeks"), list):
        erreurs.append("weeks absent ou invalide")
        return erreurs
    limite = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
    for w in data["weeks"]:
        if not isinstance(w, dict) or not isinstance(w.get("days"), list):
            erreurs.append("semaine invalide")
            continue
        for jour in w["days"]:
            if not isinstance(jour, dict) or not isinstance(jour.get("events"), list):
                erreurs.append("jour invalide")
                continue
            for e in jour["events"]:
                if not isinstance(e, dict):
                    erreurs.append("evenement invalide")
                    continue
                if not e.get("title"):
                    erreurs.append("titre manquant : %r" % (e,))
                if not DATE_RE.match(str(e.get("date") or "")):
                    erreurs.append("date invalide : %r" % (e.get("date"),))
                elif e["date"] < limite:
                    erreurs.append("date passee : %s %s" % (e["date"], e.get("title")))
                if not str(e.get("sourceUrl") or "").startswith(("http://", "https://")):
                    erreurs.append("sourceUrl invalide : %s" % e.get("title"))
    return erreurs[:20]


def dedoublonner(data):
    vus = set()
    retires = 0
    for w in data["weeks"]:
        for jour in w.get("days") or []:
            gardes = []
            for e in jour.get("events") or []:
                cle = cle_evenement(e)
                if cle in vus:
                    retires += 1
                    continue
                vus.add(cle)
                gardes.append(e)
            jour["events"] = gardes
        if "allWeek" in w:
            gardes = []
            for e in w["allWeek"] or []:
                cle = cle_evenement(e)
                if cle in vus:
                    retires += 1
                    continue
                vus.add(cle)
                gardes.append(e)
            w["allWeek"] = gardes
    return retires


def charger_registre():
    if REGISTRE.exists():
        try:
            r = json.loads(REGISTRE.read_text(encoding="utf-8"))
            if isinstance(r, dict) and isinstance(r.get("parCle"), dict):
                return r
        except Exception:
            pass
    return {"nextId": 1, "parCle": {}}


def attribuer_ids(data):
    reg = charger_registre()
    par_cle = reg["parCle"]
    ids = [int(e["id"]) for e in evenements(data) if isinstance(e.get("id"), int)]
    ids += [int(v) for v in par_cle.values() if isinstance(v, int)]
    prochain = max([int(reg.get("nextId") or 1)] + [i + 1 for i in ids])

    index_base = {}
    for cle, ident in par_cle.items():
        b = cle.rsplit("|", 1)[0]
        index_base.setdefault(b, set()).add(ident)

    # Les ids deja ecrits par Muse sont reserves : un id du registre ne
    # peut jamais voler l'id d'un autre evenement.
    reserves = set()
    for e in evenements(data):
        if isinstance(e.get("id"), int):
            reserves.add(e["id"])
    vus_ids = set()
    nouveaux = 0
    for e in evenements(data):
        cle = cle_evenement(e)
        ident = e.get("id")
        if isinstance(ident, int) and ident not in vus_ids:
            par_cle[cle] = ident
            index_base.setdefault(base_cle(e), set()).add(ident)
            vus_ids.add(ident)
            continue
        # Pas d'id, ou id deja pris par un autre evenement : on cherche
        # dans le registre, parmi les ids libres (ni reserves par Muse,
        # ni deja utilises dans ce passage).
        if isinstance(ident, int):
            ident = None
        if ident is None:
            candidat = None
            if par_cle.get(cle) is not None and par_cle[cle] not in reserves and par_cle[cle] not in vus_ids:
                candidat = par_cle[cle]
            else:
                libres = [i for i in (index_base.get(base_cle(e)) or set())
                          if i not in reserves and i not in vus_ids]
                if len(libres) == 1:
                    candidat = libres[0]
            if candidat is None:
                candidat = prochain
                prochain += 1
                nouveaux += 1
            ident = candidat
            e["id"] = ident
            par_cle[cle] = ident
            index_base.setdefault(base_cle(e), set()).add(ident)
        vus_ids.add(ident)

    reg["nextId"] = prochain
    reg["parCle"] = par_cle
    REGISTRE.write_text(json.dumps(reg, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return nouveaux, len(par_cle)


def lancer(script, *args):
    cmd = [sys.executable, str(ROOT / "tools" / script)] + list(args)
    print("\n$ python3 tools/%s %s" % (script, " ".join(args)))
    rc = subprocess.call(cmd, cwd=str(ROOT))
    if rc != 0:
        print("! %s a echoue (code %s)" % (script, rc))
    return rc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rapide", action="store_true", help="sans reseau (images et lieux)")
    args = ap.parse_args()

    # 1. Jours passes.
    lancer("prune.py")

    # 2. Lecture + validation de base.
    try:
        data = json.loads(DATA.read_text(encoding="utf-8"))
    except Exception as err:
        print("data.json illisible : %s" % err)
        return 1
    erreurs = valider(data)
    if erreurs:
        print("data.json refuse :")
        for x in erreurs:
            print("  -", x)
        return 1

    # 3. Champs morts.
    morts = 0
    for e in evenements(data):
        for champ in CHAMPS_MORTS:
            if champ in e:
                del e[champ]
                morts += 1

    # 4. Doublons.
    doublons = dedoublonner(data)

    # 5. Ids stables.
    nouveaux_ids, total_cles = attribuer_ids(data)

    # Controle final avant d'ecrire.
    erreurs = valider(data)
    if erreurs:
        print("data.json refuse apres nettoyage :")
        for x in erreurs:
            print("  -", x)
        return 1
    DATA.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("\ndata.json : champs morts retires %d, doublons retires %d, nouveaux ids %d (%d cles au registre)"
          % (morts, doublons, nouveaux_ids, total_cles))

    # 6 a 9. Reseau puis partage.
    if not args.rapide:
        lancer("fetch-images.py")
        lancer("mirror-images.py")
    lancer("make-share.py")
    if not args.rapide:
        lancer("geocode-lieux.py")
    print("\nTermine.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
