#!/usr/bin/env python3
"""Collecte structuree pour Eventario (3 sources).

Sources lues sans cle ni compte :
1. eventsmontreal.ca  : sitemap des dates -> pages du jour (ItemList) -> pages
   d'evenement (dl.facts : <time datetime>, lieu, prix, categorie).
2. Ville de Montreal  : API donnees ouvertes (CKAN datastore_search), jeu
   « Evenements publics », puis la page montreal.ca de chaque nouvel
   evenement (JSON-LD Event : heures, lieu, adresse, prix, image).
   Retenus pour l'integration : evenements d'une journee hors expositions.
3. eventcalendarmtl.com : API /api/v1/shows. Spectacles, dates de debut et de
   fin, sans heures (source non retenue).

Par defaut le script n'ecrit rien dans data.json : il compare et affiche un
bilan. --integrer ajoute a data.json les evenements de la Ville de Montreal
qui manquent ; tools/apres-refresh.py leur donne ensuite un id stable.

    python3 tools/collecte-structuree.py                 # bilan seulement
    python3 tools/collecte-structuree.py --integrer      # ajoute la Ville a data.json
    python3 tools/collecte-structuree.py --sortie /tmp/essai.json
    python3 tools/collecte-structuree.py --rapport audit/essai-collecte.md
    python3 tools/collecte-structuree.py --limite 40     # essai rapide
"""
import argparse
import collections
import concurrent.futures
import datetime
import hashlib
import html
import json
import pathlib
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.request
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data.json"
FUSEAU = ZoneInfo("America/Toronto")
AGENT = "Eventario/1.0 (essai collecte structuree; contact: eventario)"

EM_SITEMAP_DATES = "https://eventsmontreal.ca/sitemap-dates.xml"
VILLE_API = ("https://donnees.montreal.ca/api/3/action/datastore_search"
             "?resource_id=6decf611-6f11-4f34-bb36-324d804c9bad&limit=32000")
SHOWS_API = "https://eventcalendarmtl.com/api/v1/shows?limit=500"

# Categories eventsmontreal.ca -> etiquettes Eventario.
TAGS_EM = {
    "music": ["musique"],
    "bars & clubs": ["party", "social"],
    "theatre & dance": ["arts"],
    "comedy": ["arts"],
    "film": ["arts"],
    "arts & exhibitions": ["arts"],
    "workshops & talks": ["etudes"],
    "festivals & seasonal": ["party"],
    "food & drink": ["bouffe"],
    "markets & fairs": ["bouffe", "social"],
    "games & trivia": ["jeux"],
    "sports & fitness": ["sport"],
    "outdoors & activities": ["plein-air"],
    "community & cultural": ["social"],
}
# Type d'evenement Ville de Montreal -> etiquettes Eventario.
# Cles normalisees par norm() (sans accents ni tirets).
TAGS_VILLE = {
    "exposition": ["arts"],
    "jeux": ["jeux"],
    "art et artisanat": ["arts"],
    "sport et plein air": ["sport", "plein-air"],
    "heure du conte": ["etudes"],
    "club de lecture et litterature": ["etudes"],
    "bien etre": ["social"],
    "soutien et echange": ["social"],
    "musique": ["musique"],
    "danse": ["danse"],
    "conference": ["etudes"],
    "science et techno": ["etudes"],
    "informatique": ["etudes"],
    "cinema": ["arts"],
    "theatre": ["arts"],
    "cirque": ["arts"],
    "art de la parole": ["arts"],
    "humour": ["arts"],
    "initiation a la musique": ["musique"],
    "societe et histoire": ["etudes"],
    "langues": ["etudes"],
    "fete et marche": ["party", "bouffe"],
    "cuisine": ["bouffe"],
    "consultation publique": ["social"],
    "assemblee publique": ["social"],
    "conseil et comite": ["social"],
}


def norm(s):
    s = unicodedata.normalize("NFD", str(s or "").lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9 ]+", " ", s).strip()


def norm_espaces(s):
    return re.sub(r"\s+", " ", str(s or "")).strip()


class AccesRefuse(Exception):
    """Le site refuse la lecture automatique (403/429) ; on ne reessaie pas."""


def _cache_path(url):
    jour = datetime.date.today().strftime("%Y%m%d")
    dossier = pathlib.Path("/tmp/eventario-collecte") / jour
    dossier.mkdir(parents=True, exist_ok=True)
    h = hashlib.sha1(url.encode("utf-8")).hexdigest()
    return dossier / (h + ".html")


def lire(url, essais=2, attente=2.0):
    cache = _cache_path(url)
    if cache.exists():
        try:
            return cache.read_text(encoding="utf-8")
        except Exception:
            pass
    derniere = None
    for n in range(essais):
        req = urllib.request.Request(url, headers={"User-Agent": AGENT})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                texte = r.read().decode("utf-8", "replace")
                cache.write_text(texte, encoding="utf-8")
                return texte
        except urllib.error.HTTPError as err:
            if err.code in (403, 429):
                attente_sec = err.headers.get("Retry-After", "?")
                raise AccesRefuse("HTTP %d (Retry-After %s s)" % (err.code, attente_sec))
            derniere = err
            if n + 1 < essais:
                time.sleep(attente * (n + 1))
        except Exception as err:  # reseau
            derniere = err
            if n + 1 < essais:
                time.sleep(attente * (n + 1))
    raise derniere


def lire_plusieurs(urls, ouvriers=5, pause=0.05, arret_sur_refus=True):
    """Lit des pages ; s'arrete au premier refus d'acces si arret_sur_refus."""
    out = []
    refus = None
    if arret_sur_refus:
        # Lecture polie, une page a la fois, pour pouvoir s'arreter net.
        for u in urls:
            try:
                out.append((u, lire(u), None))
            except AccesRefuse as err:
                refus = str(err)
                break
            except Exception as err:
                out.append((u, None, str(err)))
            if pause:
                time.sleep(pause)
        return out, refus

    def un(u):
        try:
            return u, lire(u), None
        except Exception as err:
            return u, None, str(err)

    with concurrent.futures.ThreadPoolExecutor(ouvriers) as ex:
        for r in ex.map(un, urls):
            out.append(r)
            if pause:
                time.sleep(pause)
    return out, refus


def frise(data):
    dates = [j.get("date") for w in data.get("weeks", []) for j in w.get("days", []) if j.get("date")]
    return min(dates), max(dates)


def evenements_actuels(data):
    out = []
    for w in data.get("weeks", []):
        for j in w.get("days", []):
            for e in j.get("events", []):
                out.append(e)
        out.extend(w.get("allWeek") or [])
    return out


# ---------------------------------------------------------------- eventsmontreal

def parser_em_page(url, h):
    m = re.search(r'<dl class="facts">(.*?)</dl>', h, re.S)
    if not m:
        return None
    blk = m.group(1)
    faits = {}
    for dt, dd in re.findall(r"<dt>(.*?)</dt>\s*<dd>(.*?)</dd>", blk, re.S):
        faits[dt.strip()] = dd

    def iso_de(dd):
        mt = re.search(r'<time datetime="([^"]+)"', dd or "")
        return html.unescape(mt.group(1)) if mt else None

    debut_iso = iso_de(faits.get("When") or faits.get("Starts"))
    fin_iso = iso_de(faits.get("Ends"))
    if not debut_iso:
        return None

    def en_date_heure(iso):
        try:
            d = datetime.datetime.fromisoformat(iso)
        except ValueError:
            return None, False
        heure = "T" in iso and len(iso) >= 16
        if d.tzinfo is not None:
            d = d.astimezone(FUSEAU)
        return d, heure

    d1, h1 = en_date_heure(debut_iso)
    if d1 is None:
        return None
    d2, h2 = (en_date_heure(fin_iso) if fin_iso else (None, False))

    titre = None
    mt = re.search(r"<h1[^>]*>(.*?)</h1>", h, re.S)
    if mt:
        titre = norm_espaces(html.unescape(re.sub(r"<[^>]+>", " ", mt.group(1))))
    if not titre:
        mt = re.search(r"<title>(.*?)</title>", h, re.S)
        titre = norm_espaces(html.unescape(mt.group(1))) if mt else None

    # Lieu : <address> dans les faits (nom du lieu, rue, quartier).
    lieu = None
    ma = re.search(r"<address>(.*?)</address>", faits.get("Where", ""), re.S)
    if ma:
        nom_lieu = None
        mn = re.search(r'<a class="venue"[^>]*>(.*?)</a>', ma.group(1), re.S)
        if mn:
            nom_lieu = norm_espaces(html.unescape(re.sub(r"<[^>]+>", " ", mn.group(1))))
        txt = re.sub(r"<a [^>]*>.*?</a>", "", ma.group(1), flags=re.S)
        txt = re.sub(r"<br\s*/?>", "\n", txt)
        txt = re.sub(r"<[^>]+>", " ", txt)
        lignes = [norm_espaces(html.unescape(l)) for l in txt.split("\n")]
        lignes = [l for l in lignes if l]
        rue = lignes[0] if lignes else ""
        rue = re.sub(r",\s*Montréal,\s*QC.*$", ", Montréal", rue)
        rue = re.sub(r",\s*Montréal.*$", ", Montréal", rue)
        if rue and "Montréal" not in rue and re.match(r"^\d", rue):
            rue += ", Montréal"
        morceaux = [x for x in (nom_lieu, rue) if x]
        lieu = ", ".join(morceaux) if morceaux else None

    # Prix.
    prix_brut = norm_espaces(html.unescape(re.sub(r"<[^>]+>", " ", faits.get("Price", ""))))
    prix = None
    if prix_brut and prix_brut.lower() not in ("not listed", "n/a"):
        if prix_brut.lower() == "free":
            prix = "Gratuit"
        else:
            p = prix_brut.replace("$", "$")
            if p.lower().startswith("from "):
                p = "Dès " + p[5:].strip()
            p = re.sub(r"^\$(\d+(?:\.\d+)?)", lambda m: m.group(1).replace(".", ",") + " $", p)
            p = re.sub(r"^Dès \$(\d+(?:\.\d+)?)", lambda m: "Dès " + m.group(1).replace(".", ",") + " $", p)
            prix = p
            if "·" in prix:
                prix = prix.split("·")[0].strip() + " (autres tarifs sur la page)"

    # Categorie -> etiquettes.
    cat_txt = norm_espaces(html.unescape(re.sub(r"<[^>]+>", " ", faits.get("Category", ""))))
    parties = [p.strip().lower() for p in cat_txt.replace("›", "›").split("›") if p.strip()]
    tags = []
    for p in parties:
        for t in TAGS_EM.get(p, []):
            if t not in tags:
                tags.append(t)
    if "dance" in cat_txt.lower() or "social dancing" in cat_txt.lower():
        if "danse" not in tags:
            tags.append("danse")

    # Description et image.
    note = None
    mnote = re.search(r'<dl class="facts">.*?</dl>\s*<p[^>]*>(.*?)</p>', h, re.S)
    if mnote:
        note = norm_espaces(html.unescape(re.sub(r"<[^>]+>", " ", mnote.group(1))))
    image = None
    mimg = re.search(r'<meta property="og:image" content="([^"]+)"', h)
    if mimg and "share-" not in mimg.group(1):
        image = html.unescape(mimg.group(1))

    # Lien d'origine et hote.
    lien = url
    msrc = re.search(r'<li><a class="button" href="([^"]+)"', h)
    if msrc and msrc.group(1).startswith("http"):
        lien = html.unescape(msrc.group(1))
    hote = None
    mh = re.search(r"Source:\s*(.*?),\s*checked", h)
    if mh:
        hote = norm_espaces(html.unescape(mh.group(1)))

    # Dates : une seule journee, ou serie (debut != fin).
    debut_date = d1.date()
    fin_date = d2.date() if d2 else None
    if fin_date and fin_date < debut_date:
        fin_date = debut_date
    est_serie = bool(fin_date and fin_date != debut_date)

    if est_serie:
        start_time = end_time = None
    else:
        start_time = d1.strftime("%H:%M") if h1 else None
        if h1 and d2 and h2 and d2.date() == debut_date:
            end_time = d2.strftime("%H:%M")
        else:
            end_time = None
        if start_time and end_time and end_time <= start_time and start_time != "00:00":
            end_time = None

    return {
        "title": titre,
        "host": hote,
        "venue": lieu,
        "startTime": start_time,
        "endTime": end_time,
        "price": prix,
        "note": note,
        "sourceUrl": lien,
        "imageUrl": image,
        "category": "asso",
        "tags": tags,
        "dance": "danse" in tags,
        "_serie": est_serie,
        "_debut": debut_date.isoformat(),
        "_fin": (fin_date or debut_date).isoformat(),
        "_url": url,
        "_categorie": cat_txt or None,
    }


def collecter_eventsmontreal(fenetre_debut, fenetre_fin, limite=60, pause=0.8, journal=print):
    """Lecture polite : une page a la fois, cache local, arret si le site refuse."""
    try:
        sm = lire(EM_SITEMAP_DATES)
    except Exception as err:
        return [], {"pages_lues": 0, "erreurs": [str(err)], "refus": str(err)}
    dates_urls = []
    for loc in re.findall(r"<loc>(.*?)</loc>", sm):
        d = loc[-10:]
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d) and fenetre_debut <= d <= fenetre_fin:
            dates_urls.append(loc)
    journal("  eventsmontreal : %d pages de date a lire" % len(dates_urls))

    par_jour = {}
    url_dates = collections.defaultdict(set)
    erreurs = []
    pages_date, refus = lire_plusieurs(dates_urls, pause=pause)
    for url, page, err in pages_date:
        if err:
            erreurs.append("date %s : %s" % (url, err))
            continue
        items = []
        for bloc in re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', page, re.S):
            try:
                j = json.loads(bloc)
            except Exception:
                continue
            if isinstance(j, dict) and j.get("@type") == "ItemList":
                items = j.get("itemListElement") or []
        jour = url[-10:]
        par_jour[jour] = len(items)
        for it in items:
            u = it.get("url")
            if u:
                url_dates[u].add(jour)

    pages = sorted(url_dates)
    if limite and len(pages) > limite:
        pages = pages[:limite]
    journal("  eventsmontreal : %d pages d'evenement a lire" % len(pages))
    candidats = []
    lues = 0
    pages_evt = [] if refus else lire_plusieurs(pages, pause=pause)[0]
    if refus:
        erreurs.append("lecture arretee : " + refus)
    for url, page, err in pages_evt:
        if err:
            erreurs.append("evenement %s : %s" % (url, err))
            continue
        lues += 1
        c = parser_em_page(url, page)
        if not c:
            continue
        if c["_serie"]:
            dates = sorted(d for d in url_dates.get(url, set()) if fenetre_debut <= d <= fenetre_fin)
            if not dates:
                dates = [c["_debut"]]
        else:
            dates = [c["_debut"]] if fenetre_debut <= c["_debut"] <= fenetre_fin else []
        if not dates:
            continue
        c["dates"] = dates
        c["date"] = dates[0]
        candidats.append(c)

    info = {
        "pages_lues": len(pages_date) + lues,
        "pages_date": len(dates_urls),
        "pages_evenement": lues,
        "urls_uniques": len(url_dates),
        "par_jour": par_jour,
        "refus": refus,
        "erreurs": erreurs,
    }
    return candidats, info


# ------------------------------------------------------------- Ville de Montreal

def collecter_ville(fenetre_debut, fenetre_fin, journal=print):
    journal("  Ville de Montreal : lecture de l'API donnees ouvertes")
    try:
        brut = json.loads(lire(VILLE_API))
        recs = brut["result"]["records"]
    except Exception as err:
        return [], {"pages_lues": 1, "erreurs": [str(err)], "total_source": 0}
    debut = datetime.date.fromisoformat(fenetre_debut)
    fin = datetime.date.fromisoformat(fenetre_fin)
    candidats = []
    for r in recs:
        d1, d2 = r.get("date_debut"), r.get("date_fin")
        if not d1 or not d2 or d1 > fenetre_fin or d2 < fenetre_debut:
            continue
        try:
            a = max(datetime.date.fromisoformat(d1), debut)
            b = min(datetime.date.fromisoformat(d2), fin)
        except ValueError:
            continue
        dates = []
        x = a
        while x <= b:
            dates.append(x.isoformat())
            x += datetime.timedelta(days=1)
        adresse = r.get("titre_adresse") or r.get("adresse_principale") or ""
        if str(adresse).lower() == "nan":
            adresse = ""
        morceaux = [str(x).strip() for x in (r.get("titre") or adresse, r.get("titre_adresse")) if x and str(x).strip() and str(x).lower() != "nan"]
        # Lieu : titre du lieu (titre_adresse) + adresse principale, sinon arrondissement.
        lieu = None
        ta = r.get("titre_adresse") or ""
        ap = r.get("adresse_principale") or ""
        ta = "" if str(ta).lower() == "nan" else str(ta).strip()
        ap = "" if str(ap).lower() == "nan" else str(ap).strip()
        if ta or ap:
            lieu = ", ".join(x for x in (ta, ap) if x)
            if "Montréal" not in lieu:
                lieu += ", Montréal"
        elif r.get("arrondissement"):
            lieu = "%s, Montréal" % r["arrondissement"]
        cout = (r.get("cout") or "").strip().lower()
        prix = "Gratuit" if cout == "gratuit" else ("" if cout == "payant" else None)
        type_ev = (r.get("type_evenement") or "").strip()
        tags = list(TAGS_VILLE.get(norm(type_ev), []))
        cand = {
            "title": norm_espaces(r.get("titre")),
            "host": "Ville de Montréal",
            "venue": lieu,
            "startTime": None,
            "endTime": None,
            "price": prix,
            "note": norm_espaces(r.get("description")) or None,
            "sourceUrl": r.get("url_fiche") or "",
            "imageUrl": None,
            "category": "asso",
            "tags": tags,
            "dance": "danse" in tags,
            "dates": dates,
            "date": dates[0],
            "_serie": len(dates) > 1,
            "_debut": d1,
            "_fin": d2,
            "_url": r.get("url_fiche") or "",
            "_categorie": type_ev or None,
            "_lat": r.get("lat"),
            "_long": r.get("long"),
            "_arrondissement": r.get("arrondissement"),
        }
        candidats.append(cand)
    return candidats, {"pages_lues": 1, "total_source": len(recs), "erreurs": []}


# ------------------------------------------------------------- eventcalendarmtl

def collecter_shows(fenetre_debut, fenetre_fin, journal=print):
    journal("  eventcalendarmtl : lecture de l'API")
    try:
        brut = json.loads(lire(SHOWS_API))
        shows = brut.get("shows") or []
    except Exception as err:
        return [], {"pages_lues": 1, "erreurs": [str(err)], "total_source": 0}
    debut = datetime.date.fromisoformat(fenetre_debut)
    fin = datetime.date.fromisoformat(fenetre_fin)
    candidats = []
    for s in shows:
        dates_src = s.get("dates") or {}
        d1, d2 = dates_src.get("start"), dates_src.get("end")
        if not d1 or not d2 or d1 > fenetre_fin or d2 < fenetre_debut:
            continue
        try:
            a = max(datetime.date.fromisoformat(d1), debut)
            b = min(datetime.date.fromisoformat(d2), fin)
        except ValueError:
            continue
        dates = []
        x = a
        while x <= b:
            dates.append(x.isoformat())
            x += datetime.timedelta(days=1)
        cand = {
            "title": norm_espaces(s.get("title")),
            "host": norm_espaces(s.get("venue")) or None,
            "venue": (norm_espaces(s.get("venue")) + ", Montréal") if s.get("venue") else None,
            "startTime": None,
            "endTime": None,
            "price": None,
            "note": None,
            "sourceUrl": s.get("url") or "",
            "imageUrl": None,
            "category": "asso",
            "tags": ["arts"],
            "dance": False,
            "dates": dates,
            "date": dates[0],
            "_serie": len(dates) > 1,
            "_debut": d1,
            "_fin": d2,
            "_url": s.get("url") or "",
            "_categorie": "Spectacle",
        }
        candidats.append(cand)
    return candidats, {"pages_lues": 1, "total_source": len(shows), "erreurs": []}


# ------------------------------------------------------- Integration Ville

def etiquette_heure(debut, fin):
    if not debut:
        return "Horaire à confirmer"

    def h(t):
        return "%d h" % int(t[:2]) if t[3:] == "00" else "%d h %s" % (int(t[:2]), t[3:])

    return h(debut) + (" – " + h(fin) if fin else "")


def heure_locale(iso):
    """Date et heure 'HH:MM' d'une valeur ISO ; minuit ou date seule -> None."""
    if not iso:
        return None, None
    brut = str(iso)
    try:
        d = datetime.datetime.fromisoformat(brut.replace("Z", "+00:00"))
    except ValueError:
        return None, None
    if d.tzinfo is not None:
        d = d.astimezone(FUSEAU)
    h = d.strftime("%H:%M") if "T" in brut and len(brut) >= 16 else None
    if h == "00:00":
        h = None
    return d.date(), h


def texte_html(s):
    s = re.sub(r"<br\s*/?>|</p>", " ", str(s or ""))
    s = re.sub(r"<[^>]+>", " ", s)
    return norm_espaces(html.unescape(s))


def court(s, n=300):
    s = texte_html(s)
    if len(s) <= n:
        return s
    return s[:n].rsplit(" ", 1)[0].rstrip(",;:.") + "…"


def parser_ville_page(h):
    """Objet Event du JSON-LD d'une page montreal.ca (ou None)."""
    blocs = re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', h or "", re.S)
    for bloc in blocs:
        try:
            j = json.loads(bloc)
        except Exception:
            continue
        for x in (j if isinstance(j, list) else [j]):
            if isinstance(x, dict) and x.get("@type") == "Event":
                return x
    return None


def evenement_ville(cand, page):
    """Evenement Eventario a partir du candidat Ville et du JSON-LD de sa page."""
    if not page:
        return None
    j = page
    if str(j.get("eventStatus") or "").endswith("EventCancelled"):
        return None
    loc = j.get("location") or {}
    if isinstance(loc, list):
        loc = loc[0] if loc else {}
    adr = loc.get("address") or {}
    if not isinstance(adr, dict):
        adr = {"streetAddress": str(adr)}
    d1, h1 = heure_locale(j.get("startDate"))
    d2, h2 = heure_locale(j.get("endDate"))
    if d1 and d1.isoformat() != cand["date"]:
        return None
    if not h1:
        h2 = None
    elif not (d2 and d2 == d1 and h2 and h2 > h1):
        h2 = None
    nom_lieu = norm_espaces(texte_html(loc.get("name")))
    rue = norm_espaces(str(adr.get("streetAddress") or ""))
    morceaux = [x for x in (nom_lieu, rue) if x]
    venue = cand.get("venue")
    if morceaux:
        venue = ", ".join(morceaux)
        if not re.search(r"Montr[eé]al", rue):
            venue += ", Montréal"
    prix = cand.get("price")
    offre = j.get("offers")
    if isinstance(offre, list):
        offre = offre[0] if offre else {}
    if isinstance(offre, dict) and offre.get("price") not in (None, ""):
        try:
            p = float(offre["price"])
            prix = "Gratuit" if p == 0 else ("%g $" % p).replace(".", ",")
        except (TypeError, ValueError):
            pass
    image = j.get("image")
    if isinstance(image, list):
        image = image[0] if image else ""
    if isinstance(image, dict):
        image = image.get("url") or ""
    tags = cand.get("tags") or []
    return {
        "id": "",
        "date": cand["date"],
        "title": norm_espaces(j.get("name")) or cand["title"],
        "host": "Ville de Montréal",
        "venue": venue,
        "startTime": h1,
        "endTime": h2,
        "timeLabel": etiquette_heure(h1, h2),
        "price": prix,
        "note": court(j.get("description") or cand.get("note")) or None,
        "sourceUrl": j.get("url") or cand["sourceUrl"],
        "category": "asso",
        "tags": tags,
        "dance": "danse" in tags,
        "imageUrl": str(image or ""),
    }


def integrer(journal=print):
    """Ajoute a data.json les evenements du jour de la Ville qui manquent."""
    data = json.loads(DATA.read_text(encoding="utf-8"))
    fenetre = frise(data)
    journal("Fenetre Eventario : %s → %s" % fenetre)
    candidats, info = collecter_ville(fenetre[0], fenetre[1], journal)
    index_titre, index_url = index_actuel(data)
    jours = {}
    for w in data.get("weeks", []):
        for j in w.get("days", []):
            jours[j.get("date")] = j

    ignores = collections.Counter()
    retenus = []
    vus = set()
    for c in candidats:
        if c.get("_serie") or norm(c.get("_categorie")) == "exposition":
            ignores["exposition ou plusieurs jours"] += 1
            continue
        d = c.get("date")
        if d not in jours:
            ignores["hors fenetre"] += 1
            continue
        cle = (norm(c.get("title")), d)
        if cle in vus:
            ignores["doublon dans la source"] += 1
            continue
        vus.add(cle)
        u = (c.get("sourceUrl") or "").rstrip("/")
        if cle in index_titre or (u and (u, d) in index_url):
            ignores["deja dans data.json"] += 1
            continue
        retenus.append(c)

    journal("  Ville de Montreal : %d pages montreal.ca a lire (%d retenus, %d ignores)"
            % (len(retenus), len(retenus), sum(ignores.values())))

    def lire_page(c):
        url = c.get("_url") or c.get("sourceUrl")
        try:
            return url, lire(url), None
        except Exception as err:
            return url, None, err

    pages = {}
    refus = 0
    erreurs = []
    if retenus:
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
            for url, h, err in ex.map(lire_page, retenus):
                if err:
                    if isinstance(err, AccesRefuse):
                        refus += 1
                    erreurs.append("%s : %s" % (url, err))
                else:
                    pages[url] = h

    ajoutes = 0
    touches = set()
    for c in retenus:
        url = c.get("_url") or c.get("sourceUrl")
        if url not in pages:
            continue
        ev = evenement_ville(c, parser_ville_page(pages[url]))
        if not ev:
            ignores["page sans donnees utilisables"] += 1
            continue
        jours[c["date"]]["events"].append(ev)
        touches.add(c["date"])
        ajoutes += 1
    for d in touches:
        jours[d]["events"].sort(key=lambda e: (e.get("startTime") is None, e.get("startTime") or ""))
    if ajoutes:
        DATA.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    journal("Ville de Montreal : %d ajoutes, %d deja presents, %d ignores ; erreurs de lecture %d%s"
            % (ajoutes, ignores["deja dans data.json"], sum(ignores.values()) - ignores["deja dans data.json"],
               len(erreurs), " (dont %d refus)" % refus if refus else ""))
    for k, n in sorted(ignores.items()):
        journal("  - %s : %d" % (k, n))
    if erreurs:
        journal("  - erreur : %s" % erreurs[0][:140])
    return {"ajoutes": ajoutes, "ignores": dict(ignores), "erreurs": erreurs, "refus": refus}


# ------------------------------------------------------------------- Comparaison

def index_actuel(data):
    par_titre_date = {}
    par_url_date = {}
    for e in evenements_actuels(data):
        d = e.get("date")
        if not d:
            continue
        k = (norm(e.get("title")), d)
        if k not in par_titre_date:
            par_titre_date[k] = e
        u = (e.get("sourceUrl") or "").rstrip("/")
        if u:
            par_url_date[(u, d)] = e
    return par_titre_date, par_url_date


def comparer(source, candidats, index_titre, index_url):
    jours_total = 0
    jours_couverts = 0
    nouveaux_complets = 0
    partiels = 0
    stats = collections.Counter()
    enrichir = collections.Counter()
    exemples_new = []
    jours_par_date = collections.Counter()
    types_nouveaux = collections.Counter()
    nouveaux_une_journee = 0
    vus_exemples = set()
    for c in candidats:
        dates = c.get("dates") or []
        jours_total += len(dates)
        u = (c.get("sourceUrl") or "").rstrip("/")
        couverts = 0
        for d in dates:
            existant = index_url.get((u, d)) if u else None
            if existant is None:
                existant = index_titre.get((norm(c.get("title")), d))
            if existant is not None:
                couverts += 1
                # Correction possible d'un evenement deja present.
                if not existant.get("endTime") and c.get("endTime"):
                    enrichir["fin manquante dans data.json"] += 1
                if not existant.get("startTime") and c.get("startTime"):
                    enrichir["debut manquant dans data.json"] += 1
                prix = (existant.get("price") or "").strip().lower()
                if (not prix or "confirmer" in prix or "billetterie" in prix) and c.get("price"):
                    enrichir["prix a completer dans data.json"] += 1
                if not existant.get("venue") and c.get("venue"):
                    enrichir["lieu manquant dans data.json"] += 1
            else:
                jours_par_date[d] += 1
                types_nouveaux[c.get("_categorie") or "(sans type)"] += 1
                if len(dates) == 1:
                    nouveaux_une_journee += 1
                cle_ex = (norm(c.get("title")), c.get("sourceUrl"))
                if len(exemples_new) < 8 and cle_ex not in vus_exemples:
                    vus_exemples.add(cle_ex)
                    exemples_new.append({"date": d, "date_fin": dates[-1], "jours": len(dates),
                                         "title": c.get("title"),
                                         "startTime": c.get("startTime"),
                                         "endTime": c.get("endTime"),
                                         "venue": c.get("venue"),
                                         "price": c.get("price"),
                                         "sourceUrl": c.get("sourceUrl")})
        jours_couverts += couverts
        if couverts == 0:
            nouveaux_complets += 1
        elif couverts < len(dates):
            partiels += 1
        stats["evenements"] += 1
        stats["avec_debut"] += 1 if c.get("startTime") else 0
        stats["avec_fin"] += 1 if c.get("endTime") else 0
        stats["avec_lieu"] += 1 if c.get("venue") else 0
        stats["avec_prix"] += 1 if c.get("price") else 0
        stats["avec_note"] += 1 if c.get("note") else 0
        stats["avec_image"] += 1 if c.get("imageUrl") else 0
        stats["series"] += 1 if c.get("_serie") else 0
        stats["avec_tags"] += 1 if c.get("tags") else 0
    return {
        "source": source,
        "evenements": stats["evenements"],
        "jours_evenement": jours_total,
        "jours_couverts": jours_couverts,
        "jours_nouveaux": jours_total - jours_couverts,
        "evenements_nouveaux": nouveaux_complets,
        "evenements_partiels": partiels,
        "avec_debut": stats["avec_debut"],
        "avec_fin": stats["avec_fin"],
        "avec_lieu": stats["avec_lieu"],
        "avec_prix": stats["avec_prix"],
        "avec_note": stats["avec_note"],
        "avec_image": stats["avec_image"],
        "series": stats["series"],
        "avec_tags": stats["avec_tags"],
        "enrichir": dict(enrichir),
        "exemples_nouveaux": exemples_new,
        "nouveaux_par_date": dict(sorted(jours_par_date.items())),
        "types_nouveaux": types_nouveaux.most_common(8),
        "nouveaux_une_journee": nouveaux_une_journee,
    }


def nombre(n):
    return format(n, ",d").replace(",", " ")


def rapport_md(resultats, infos, data, fenetre, duree):
    actuels = evenements_actuels(data)
    l = []
    l.append("# Essai collecte structuree — %s" % datetime.date.today().isoformat())
    l.append("")
    l.append("Fenetre : %s → %s. data.json actuel : %s evenements. Duree de l'essai : %.1f s."
             % (fenetre[0], fenetre[1], nombre(len(actuels)), duree))
    l.append("")
    l.append("| Source | Pages lues | Evenements | Jours-evenement | Jours deja couverts | Jours nouveaux | Evenements entierement nouveaux | Debut | Fin | Lieu | Prix | Note | Image |")
    l.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for r in resultats:
        inf = infos[r["source"]]
        l.append("| %s | %s | %s | %s | %s | %s | %s | %d %% | %d %% | %d %% | %d %% | %d %% | %d %% |" % (
            r["source"], nombre(inf.get("pages_lues", 0)), nombre(r["evenements"]),
            nombre(r["jours_evenement"]), nombre(r["jours_couverts"]), nombre(r["jours_nouveaux"]),
            nombre(r["evenements_nouveaux"]),
            round(100 * r["avec_debut"] / max(1, r["evenements"])),
            round(100 * r["avec_fin"] / max(1, r["evenements"])),
            round(100 * r["avec_lieu"] / max(1, r["evenements"])),
            round(100 * r["avec_prix"] / max(1, r["evenements"])),
            round(100 * r["avec_note"] / max(1, r["evenements"])),
            round(100 * r["avec_image"] / max(1, r["evenements"])),
        ))
    l.append("")
    l.append("## Corrections possibles d'evenements deja presents")
    l.append("")
    for r in resultats:
        if r["enrichir"]:
            l.append("- **%s** : %s." % (r["source"], ", ".join("%s (%s)" % (k, nombre(v)) for k, v in sorted(r["enrichir"].items()))))
    if not any(r["enrichir"] for r in resultats):
        l.append("- Aucune.")
    l.append("")
    l.append("## Nouveaux evenements par jour (moyenne)")
    l.append("")
    for r in resultats:
        vals = list(r["nouveaux_par_date"].values())
        if vals:
            l.append("- **%s** : %.1f nouveaux par jour en moyenne (%d → %d)." % (r["source"], sum(vals) / len(vals), min(vals), max(vals)))
    l.append("")
    l.append("## Profil des nouveaux evenements")
    l.append("")
    for r in resultats:
        if r["types_nouveaux"]:
            l.append("- **%s** : %s ; %d nouveaux evenements sur une seule journee, %d sur plusieurs jours." % (
                r["source"], ", ".join("%s (%d)" % (t, n) for t, n in r["types_nouveaux"]),
                r["nouveaux_une_journee"], r["evenements_nouveaux"] - r["nouveaux_une_journee"]))
    l.append("")
    l.append("## Exemples de nouveaux evenements")
    l.append("")
    for r in resultats:
        if not r["exemples_nouveaux"]:
            continue
        l.append("### %s" % r["source"])
        l.append("")
        for e in r["exemples_nouveaux"]:
            h = "heure non listee"
            if e["startTime"]:
                h = e["startTime"] + ("–" + e["endTime"] if e["endTime"] else "")
            quand = e["date"] if e.get("jours", 1) <= 1 else "%s → %s (%d jours)" % (e["date"], e.get("date_fin") or e["date"], e["jours"])
            l.append("- %s — %s (%s) — %s" % (quand, e["title"], h, e["venue"] or "lieu non liste"))
        l.append("")
    l.append("## Limites observees")
    l.append("")
    for r in resultats:
        inf = infos[r["source"]]
        if inf.get("erreurs"):
            l.append("- **%s** : %d erreurs de lecture (ex. %s)." % (r["source"], len(inf["erreurs"]), inf["erreurs"][0][:120]))
    l.append("- **eventsmontreal.ca** : source non lue par defaut. Le site refuse la lecture automatique au-dela de quelques centaines de pages (HTTP 403, acces suspendu environ une heure). Ses pages donnent pourtant l'heure de debut et de fin, le lieu, le prix et la categorie. Essai du 2026-12-21 avant le blocage : 33 pages de date ont liste 1 541 evenements uniques (142 par jour en moyenne) ; sur un echantillon de 40 pages d'evenement, 28 donnaient l'heure de debut, 9 l'heure de fin, 36 le lieu et 10 le prix. Les series n'ont pas d'heure par journee.")
    l.append("- **Ville de Montreal** : le jeu de donnees ne contient aucune heure (dates de debut et de fin seulement), beaucoup d'expositions et d'activites de bibliotheque recurrentes, et la plupart des evenements n'ont pas d'adresse (arrondissement seulement, avec latitude et longitude).")
    l.append("- **eventcalendarmtl.com** : spectacles de theatre seulement, sans heure, sans prix ni description, avec des series de plusieurs jours.")
    l.append("")
    return "\n".join(l)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sortie", default="", help="fichier JSON des candidats (optionnel)")
    ap.add_argument("--rapport", default="", help="fichier Markdown du bilan (optionnel)")
    ap.add_argument("--limite", type=int, default=60, help="pages eventsmontreal au plus (defaut 60)")
    ap.add_argument("--eventsmontreal", action="store_true",
                    help="lire aussi eventsmontreal.ca (optionnel : le site bloque la lecture automatique)")
    ap.add_argument("--sans-ville", action="store_true")
    ap.add_argument("--sans-shows", action="store_true")
    ap.add_argument("--integrer", action="store_true",
                    help="ajoute a data.json les evenements du jour de la Ville de Montreal qui manquent")
    args = ap.parse_args()

    if args.integrer:
        res = integrer()
        return 1 if res.get("refus") else 0

    data = json.loads(DATA.read_text(encoding="utf-8"))
    fenetre = frise(data)
    print("Fenetre Eventario : %s → %s" % fenetre)
    t0 = time.time()
    sources = collections.OrderedDict()
    infos = {}

    if not args.sans_ville:
        c, i = collecter_ville(fenetre[0], fenetre[1])
        sources["Ville de Montreal"] = c
        infos["Ville de Montreal"] = i
    if not args.sans_shows:
        c, i = collecter_shows(fenetre[0], fenetre[1])
        sources["eventcalendarmtl.com"] = c
        infos["eventcalendarmtl.com"] = i
    if args.eventsmontreal:
        c, i = collecter_eventsmontreal(fenetre[0], fenetre[1], args.limite)
        sources["eventsmontreal.ca"] = c
        infos["eventsmontreal.ca"] = i

    index_titre, index_url = index_actuel(data)
    resultats = []
    for nom, cands in sources.items():
        r = comparer(nom, cands, index_titre, index_url)
        resultats.append(r)

    duree = time.time() - t0
    print()
    print("%-22s %7s %7s %8s %8s %8s" % ("Source", "Pages", "Events", "Jours", "Nouveaux", "Jours new"))
    for r in resultats:
        inf = infos[r["source"]]
        print("%-22s %7s %7s %8s %8s %8s" % (
            r["source"], inf.get("pages_lues", 0), r["evenements"],
            r["jours_evenement"], r["evenements_nouveaux"], r["jours_nouveaux"]))
    print()
    for r in resultats:
        print("%s : debut %d/%d, fin %d/%d, lieu %d/%d, prix %d/%d, note %d/%d" % (
            r["source"], r["avec_debut"], r["evenements"], r["avec_fin"], r["evenements"],
            r["avec_lieu"], r["evenements"], r["avec_prix"], r["evenements"],
            r["avec_note"], r["evenements"]))
        if r["enrichir"]:
            print("  corrections possibles :", r["enrichir"])
        if infos[r["source"]].get("erreurs"):
            print("  erreurs :", len(infos[r["source"]]["erreurs"]), "-", infos[r["source"]]["erreurs"][0][:120])
    print("\nDuree : %.1f s" % duree)

    if args.sortie:
        pathlib.Path(args.sortie).write_text(json.dumps({
            "genere": datetime.datetime.now(FUSEAU).isoformat(timespec="seconds"),
            "fenetre": {"debut": fenetre[0], "fin": fenetre[1]},
            "resultats": resultats,
            "sources": {k: [dict(c) for c in v] for k, v in sources.items()},
        }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print("Candidats ecrits : %s" % args.sortie)
    if args.rapport:
        md = rapport_md(resultats, infos, data, fenetre, duree)
        pathlib.Path(args.rapport).write_text(md + "\n", encoding="utf-8")
        print("Bilan ecrit : %s" % args.rapport)
    return 0


if __name__ == "__main__":
    sys.exit(main())
