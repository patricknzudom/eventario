#!/usr/bin/env python3
"""Copie les images distantes des evenements dans img/affiches/.

Une image hebergee sur un autre site peut disparaitre ou bloquer le
hotlink. On la copie une fois sur GitHub Pages et on reecrit imageUrl.
Une image deja locale (img/...) n'est pas touchee. En cas d'echec,
l'adresse distante reste en place.

    python3 tools/mirror-images.py
    python3 tools/mirror-images.py --max 40
"""
import argparse
import concurrent.futures
import hashlib
import json
import pathlib
import sys
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOSSIER = ROOT / "img" / "affiches"
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 "
      "(KHTML, like Gecko) Version/17.0 Safari/605.1.15")
MAX_OCTETS = 4 * 1024 * 1024
EXT = {"image/jpeg": "jpg", "image/jpg": "jpg", "image/png": "png",
       "image/webp": "webp", "image/gif": "gif"}


def evenements(data):
    out = []
    for w in data.get("weeks") or []:
        for jour in w.get("days") or []:
            out.extend(jour.get("events") or [])
        out.extend(w.get("allWeek") or [])
    return out


def nom_fichier(url, e):
    base = str(e.get("id")) if e.get("id") is not None else hashlib.sha1(url.encode("utf-8")).hexdigest()[:12]
    return base


def telecharger(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "image/*,*/*;q=0.8"})
    with urllib.request.urlopen(req, timeout=12) as rep:
        typ = (rep.headers.get("Content-Type", "") or "").split(";")[0].strip().lower()
        donnees = rep.read(MAX_OCTETS + 1)
        return donnees, typ


def traiter(tache):
    url, base = tache
    if not url.startswith("http"):
        url = "https:" + url
    # Deja telechargee par un autre evenement ?
    for ext in ("jpg", "png", "webp", "gif"):
        chemin = DOSSIER / ("%s.%s" % (base, ext))
        if chemin.exists() and chemin.stat().st_size > 1024:
            return base, url, "img/affiches/%s.%s" % (base, ext)
    try:
        donnees, typ = telecharger(url)
    except Exception:
        return None
    if len(donnees) < 1024 or len(donnees) > MAX_OCTETS:
        return None
    ext = EXT.get(typ)
    if not ext:
        # Certains serveurs ne disent pas le type : on regarde les octets.
        if donnees[:8] == b"\x89PNG\r\n\x1a\n":
            ext = "png"
        elif donnees[:3] == b"\xff\xd8\xff":
            ext = "jpg"
        elif donnees[:4] == b"RIFF" and donnees[8:12] == b"WEBP":
            ext = "webp"
        else:
            return None
    DOSSIER.mkdir(parents=True, exist_ok=True)
    chemin = DOSSIER / ("%s.%s" % (base, ext))
    chemin.write_bytes(donnees)
    return base, url, "img/affiches/%s.%s" % (base, ext)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max", type=int, default=1000)
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()

    chemin = ROOT / "data.json"
    data = json.loads(chemin.read_text(encoding="utf-8"))
    taches, vues, par_url = [], set(), {}
    for e in evenements(data):
        url = str(e.get("imageUrl") or "")
        if not url.startswith(("http://", "https://", "//")):
            continue
        if url in par_url:
            continue
        base = nom_fichier(url, e)
        if base in vues:
            base = hashlib.sha1(url.encode("utf-8")).hexdigest()[:12]
        vues.add(base)
        par_url[url] = base
        taches.append((url, base))
    taches = taches[: args.max]
    print("%d images distantes a copier" % len(taches))
    if not taches:
        return 0

    trouvees = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        for res in pool.map(traiter, taches):
            if res:
                base, url, local = res
                trouvees[url] = local
    print("%d images copiees" % len(trouvees))
    if not trouvees:
        return 0

    for e in evenements(data):
        url = str(e.get("imageUrl") or "")
        if url in trouvees:
            e["imageUrl"] = trouvees[url]
    chemin.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("data.json mis a jour")
    return 0


if __name__ == "__main__":
    sys.exit(main())
