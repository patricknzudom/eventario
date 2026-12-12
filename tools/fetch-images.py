#!/usr/bin/env python3
"""Cherche l'affiche des evenements qui n'ont pas encore d'image.

Lit la page source de chaque evenement (balise og:image), telecharge
l'image dans img/insta/<id>.<ext> et l'ecrit dans data.json.

    python3 tools/fetch-images.py            # tous les evenements sans image
    python3 tools/fetch-images.py --max 40   # limite
"""
import argparse
import concurrent.futures
import json
import pathlib
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOSSIER = ROOT / "img" / "insta"
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 "
      "(KHTML, like Gecko) Version/17.0 Safari/605.1.15")
MAX_OCTETS = 4 * 1024 * 1024

MOTIFS = [
    r'<meta[^>]+property=["\']og:image(?::secure_url)?["\'][^>]+content=["\']([^"\']+)',
    r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image',
    r'<meta[^>]+name=["\']twitter:image["\'][^>]+content=["\']([^"\']+)',
]


def telecharger(url, timeout=8, maxi=MAX_OCTETS):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,image/*"})
    with urllib.request.urlopen(req, timeout=timeout) as rep:
        return rep.read(maxi + 1), rep.headers.get("Content-Type", "")


def image_de(page, base):
    for motif in MOTIFS:
        m = re.search(motif, page, re.I)
        if m:
            return urllib.parse.urljoin(base, m.group(1).replace("&amp;", "&"))
    return None


def traiter(e):
    sid = e.get("id")
    src = e.get("sourceUrl")
    if not sid or not src:
        return None
    try:
        page, _ = telecharger(src)
        url = image_de(page.decode("utf-8", "ignore"), src)
        if not url:
            return None
        donnees, typ = telecharger(url)
        if len(donnees) < 4096 or len(donnees) > MAX_OCTETS:
            return None
        if typ and not typ.startswith("image/"):
            return None
        ext = "png" if "png" in (typ or "") else ("webp" if "webp" in (typ or "") else "jpg")
        DOSSIER.mkdir(parents=True, exist_ok=True)
        chemin = DOSSIER / ("%s.%s" % (sid, ext))
        chemin.write_bytes(donnees)
        return sid, "img/insta/%s.%s" % (sid, ext)
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max", type=int, default=400)
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()

    chemin = ROOT / "data.json"
    data = json.loads(chemin.read_text(encoding="utf-8"))
    cibles, vus = [], set()
    for semaine in data.get("weeks") or []:
        for jour in semaine.get("days") or []:
            for e in jour.get("events") or []:
                if e.get("imageUrl") or not e.get("sourceUrl") or e.get("id") in vus:
                    continue
                vus.add(e.get("id"))
                cibles.append(e)
    cibles = cibles[: args.max]
    print("%d evenements sans image a essayer" % len(cibles))

    trouves = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        for res in pool.map(traiter, cibles):
            if res:
                trouves[res[0]] = res[1]
    print("%d images trouvees" % len(trouves))
    if not trouves:
        return

    for semaine in data.get("weeks") or []:
        for jour in semaine.get("days") or []:
            for e in jour.get("events") or []:
                if e.get("id") in trouves and not e.get("imageUrl"):
                    e["imageUrl"] = trouves[e["id"]]
    chemin.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("data.json mis a jour")


if __name__ == "__main__":
    sys.exit(main())
