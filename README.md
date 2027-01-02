# Eventario — événements de la semaine à Montréal

Site statique (GitHub Pages) : les événements étudiants et de groupes à Montréal, semaine par semaine, avec sélection (« Tu y vas »), filtres, recherche, partage et export vers le calendrier.

## Fichiers

- `index.html` — l'app monopage (HTML/CSS/JS vanilla, aucun asset externe). Elle charge `data.json` en relatif.
- `data.json` — les données : semaines, événements par jour, picks initiaux. **Ne pas éditer à la main** ; il est régénéré par le refresh (commit).
- `lieux.json` — coordonnées des lieux (`"nom du lieu": [latitude, longitude]`), pour « Près de moi ». Un lieu absent de ce fichier n'a pas de distance : il reste affiché, à la fin du tri. Il est rempli à partir des lieux de `data.json` (Nominatim / OpenStreetMap) quand de nouveaux lieux apparaissent. Un lieu dont le nom ressemble à un lieu déjà connu réutilise ses coordonnées.
- `dismissed.json` — réservé au pipeline de refresh (suppressions côté serveur) ; l'app n'en dépend pas.
- `sync-state.json` — ancien état de synchronisation calendrier. L'app ne s'en sert plus.
- `worker/` — petit service (Cloudflare Worker + KV) qui rend le flux `.ics` des événements confirmés, un flux par code d'appareil.
- `sw.js` — service worker (cache réseau d'abord). Enregistré par `index.html` : l'app démarre hors ligne.
- `manifest.json` — manifeste PWA (nom, icône, mode standalone).
- `apple-touch-icon.png` — icône 180 × 180 pour l'écran d'accueil iOS.
- `audit/` — rapports d'audit QA, direction artistique, UI/UX et front-end (référence, non chargé par l'app).

## Vues

- **Jour** (liste) : événements du jour, « Tu y vas », plan du jour (horaires, trajets, temps libre, carte indicative, itinéraire complet dans Google Maps), détail au tap sur un arrêt. Un appui long sur une carte la coche ou la décoche sans ouvrir la feuille. Le plan propose « Tout retirer du plan ». Sur l'aperçu du trajet, un lieu sans coordonnées n'est pas placé : jamais de point au hasard. Tous les lieux de `data.json` ont leurs vraies coordonnées dans `lieux.json`.
- **Calendrier 2 jours** : grille horaire façon Calendrier iOS.
- **Mois** : taper le mois de l'en-tête ouvre l'année ; taper un mois ouvre sa grille. Seuls les événements cochés y apparaissent (légende affichée).
- **Année** : 12 mini-mois, aujourd'hui en rouge, point sous les jours qui ont un événement, flèches `‹ année` / `année ›` et balayage horizontal.
- **Récap** : liste des picks et calendrier des événements confirmés (`.ics`).
- **Détail d'un événement** : actions groupées comme dans Calendrier iOS — « Partager », « Suivre ce groupe », « Suivre ce lieu », « Retirer ». Le lieu reste un lien vers Plans.

En-tête : mois/année à gauche, filtres et recherche à droite. Barre du bas : « Aujourd'hui », bascule liste/calendrier et Récap.

À l'ouverture, le focus est sur aujourd'hui. La veille reste accessible : balayer vers la droite, taper la veille dans le bandeau ou reculer d'un jour en vue calendrier montre tous les événements de la journée d'avant, même terminés. Les jours plus anciens sont retirés.

## Apparence

Thème éditorial : fond papier, encre, filets fins, titres en serif, heures et libellés en monospace, étiquettes en petites capitales, accent terre cuite. Inspiré de trois designs du dépôt [ui-catalogue](https://github.com/Danil0v3s/ui-catalogue) : « Deimos Designer Archive » (Evil Rabbit), « Friends of the New » (friendsofthenew.com) et « Newspaper Broadside » (shorya). Le CSS du thème est en fin de bloc `<style>` dans `index.html`.

## Filtres et recherche

- Feuille des filtres : raccourcis (**Non vu**, **Gratuit**, **Ce soir**, **Bientôt**, **Ce week-end**, **Mes suivis**…), types, activités, quartier, puis deux sections fixes en bas — **Prix max** et **Près de moi**.
- **Non vu** : garde les événements dont la carte n'est jamais apparue à l'écran. Une carte visible (même sans être ouverte) marque son événement comme vu sur cet appareil. Une marque reste tant que l'événement est dans l'app ; elle n'expire pas après un délai fixe.
- **Près de moi** n'est pas un raccourci : c'est une section fixe, comme le prix. Elle trie la liste du jour par distance, affiche la distance sur chaque carte et propose un rayon (Tout, 2, 5, 10 ou 25 km). La position est demandée à l'autorisation iOS et reste sur l'appareil : elle n'est ni enregistrée ni envoyée.
- La recherche couvre toute la fenêtre affichée (36 jours, de la veille aux jours suivants) : titre, groupe, lieu, note, prix, activités.

## Partage

Le plan du jour part de ta position. Le bouton **Changer**, sur la ligne du départ, laisse entrer une adresse ou un lieu. Des suggestions apparaissent pendant la frappe (lieux de l'agenda, puis adresses de Montréal). Le choix ne vaut que pour ce jour : le lendemain repart de ta position. Il reste sur l'appareil.

Le plan du jour se partage en lien : le lien contient les événements du plan (`#plan=…`). Ouvert sur un autre appareil, il montre le plan en lecture seule, sans toucher aux choix de cet appareil.

Un événement se partage avec sa propre page, `e/<id>.html` : elle porte les balises Open Graph (titre, description, image), donc la conversation affiche un aperçu. La page redirige aussitôt vers l'app (`#e=…`), qui ouvre la fiche.

## Calendrier

Deux coches : la première met un événement dans « Tu y vas » ; la seconde, dans « Tu y vas », le confirme.

Le Récap donne un bouton **S'abonner** : le calendrier ne contient que les événements confirmés depuis cet appareil. Il se relit tout seul, sans téléchargement.

Le flux vient du petit service `worker/` (Cloudflare Worker + KV), en ligne sur `eventario-calendrier.eventario-calendrier.workers.dev`. Chaque appareil y reçoit un code privé, créé tout seul et gardé dans son état local. Son lien est `https://…/<code>/calendrier.ics`. L'app envoie chaque confirmation et chaque retrait au service. Safari et l'app de l'écran d'accueil ont des états séparés sur iPhone : chacun a donc son code et son calendrier.

Un événement confirmé reste dans le calendrier iPhone pour toujours. Il ne sort du service que s'il est encore à venir et qu'il disparaît de `data.json` (annulé par Muse) ou qu'il a `statut: annule` : l'app le retire à l'ouverture et affiche un bandeau « 1 événement confirmé a été annulé ». Un événement déjà passé reste en place, sans message.

Le poids reste faible : environ 0,5 Ko par événement dans le service et dans le flux `.ics`. Mille confirmations font environ 500 Ko.

Après chaque refresh de `data.json` (Muse), une seule commande fait toute la chaîne :

```sh
python3 tools/apres-refresh.py           # tout
python3 tools/apres-refresh.py --rapide  # sans réseau (partage seulement)
```

Elle enchaîne : `prune.py` (jours passés), contrôle de `data.json` (structure, champs requis, aucune date passée ; en cas d'échec rien n'est écrit), retrait des champs morts (`comments`, `alreadyInCalendar`, `pickStatus`), dédoublonnage (même source, date, heure et titre), identifiants stables (`tools/ids.json`), `fetch-images.py` (affiches manquantes, copiées dans `img/insta/`), `make-share.py` (`e/<id>.html`) et `geocode-lieux.py` (coordonnées des lieux nouveaux).

Pour Muse :

- **`id`** — un entier stable par événement. L'app s'en sert pour retrouver un événement ; une correction de titre ou de date ne fait plus perdre la coche ni la confirmation. Le pipeline en donne un à tout événement qui n'en a pas (registre `tools/ids.json`).
- **`statut`** — optionnel : `annule` (l'app le masque et le retire du calendrier), `reporte` (étiquette « Reporté »), `complet` (étiquette « Complet »).
- **`sourceUrl`** — la page de l'événement, pas une page liste.
- Ne pas écrire `comments`, `alreadyInCalendar` ni `pickStatus` : ils sont retirés.
- **Ville de Montréal** — `tools/collecte-structuree.py --integrer` ajoute les événements d'une journée du jeu « Événements publics » (montreal.ca) qui manquent. Leur `sourceUrl` commence par `https://montreal.ca/evenements/`, avec `category: "asso"`, `price: "Gratuit"` (sauf `Payant`), et `startTime: null` avec `timeLabel: "Horaire à confirmer"` si la page donne minuit. Au refresh : garder ces événements, ne pas les supprimer. Un seul événement par titre et date : si Muse trouve le même événement, il garde sa version (avec son `id` et son `statut`) et retire l'autre. Ne pas reprendre les expositions ni les événements de plusieurs jours de la Ville.

Pour republier le service :

```sh
cd worker && npx wrangler deploy
```

## Suivis et suggestions

On suit un groupe ou un lieu depuis la fiche d'un événement. Le filtre **Mes suivis** garde ces événements, et la section **Pour toi** montre jusqu'à trois événements suivis **du jour affiché seulement**. Tout reste sur l'appareil.

## Position actuelle

Elle s'affiche sur toutes les cartes (plan du jour, grande carte, mini-carte du détail) et devient le premier élément de l'itinéraire du plan : heure de départ, distance et durée jusqu'au premier arrêt. Elle n'est jamais envoyée.

## Navigation

Pincer avec deux doigts zoome le contenu affiché (0,8× à 1,8×), comme Calendrier iOS. La page ne change pas. Le niveau est gardé sur l'appareil. Sur ordinateur : Ctrl + molette, ou pincement du trackpad. Taper le mois ouvre l'année, retaper le referme ; « Aujourd'hui » revient au jour présent ; Échap ferme les feuilles ; les flèches changent d'année dans la vue annuelle. Balayer change de jour, de mois ou d'année selon la vue.

## État local (sur l'appareil)

Picks, suppressions (×), filtres et préférences sont gardés dans le `localStorage` (namespace `evenements-site-v1`), **sur cet appareil uniquement**. L'app ne prend plus ses picks de départ dans `data.json` ni dans `sync-state.json` : chaque personne qui ouvre le site part d'un calendrier vide et fait ses propres choix. Les clés hors de la fenêtre de 36 jours sont purgées à chaque chargement.

## Refresh quotidien

Un scan quotidien (commit automatique) régénère `data.json` avec les nouvelles données : mêmes semaines glissantes (lundi → dimanche), mêmes filtres permanents. Le site se met à jour tout seul ; un simple rechargement affiche les données fraîches. Quand un lieu nouveau apparaît, ajouter son entrée dans `lieux.json` (Nominatim, 1 requête par seconde).

Après le refresh de Muse, `python3 tools/collecte-structuree.py --integrer` ajoute les événements de la Ville de Montréal qui manquent, puis `python3 tools/apres-refresh.py` finit la chaîne.

Si `data.json` arrive sans passer par `tools/apres-refresh.py`, l'app retire elle-même les champs morts (`comments`, `alreadyInCalendar`, `pickStatus`) et les doublons exacts (même source, date, heure et titre) au chargement.

## Collecte structurée (Ville de Montréal)

`tools/collecte-structuree.py` lit trois sources publiques, sans clé. Seule la Ville de Montréal est intégrée à `data.json` :

- `donnees.montreal.ca` — jeu « Événements publics » (API CKAN). Le script garde les événements d'une journée hors expositions, dans la fenêtre de `data.json`, puis lit la page montreal.ca de chaque nouvel événement (JSON-LD Event : heure de début et de fin, lieu, adresse, prix, image) ;
- `eventsmontreal.ca` — en option seulement (`--eventsmontreal`) : sitemap des dates, pages du jour, pages d'événement (heure de début et de fin en ISO, lieu, prix, catégorie). Le site refuse la lecture automatique au-delà de quelques centaines de pages (HTTP 403, accès suspendu environ une heure) ; le script s'arrête alors proprement et garde un cache local par jour dans `/tmp/eventario-collecte/`. Source non retenue ;
- `eventcalendarmtl.com` — API `/api/v1/shows`, spectacles à l'affiche, sans heure. Source non retenue.

Sans option, le script n'écrit rien : il compare les candidats aux événements actuels (titre et date, ou lien et date) et affiche un bilan. `--integrer` ajoute à `data.json` les événements d'une journée de la Ville qui manquent, puis `tools/apres-refresh.py` leur donne un id stable :

```sh
python3 tools/collecte-structuree.py --integrer
python3 tools/apres-refresh.py
python3 tools/collecte-structuree.py --rapport audit/essai-collecte.md
python3 tools/collecte-structuree.py --eventsmontreal --limite 40   # essai rapide
```

## Vérification locale

```sh
python3 -m http.server 3000   # puis ouvrir http://127.0.0.1:3000/
```

Contrôle de syntaxe du script :

```sh
python3 -c "import re;h=open('index.html',encoding='utf-8').read();open('/tmp/app.js','w',encoding='utf-8').write(re.findall(r'<script>(.*?)</script>',h,re.S)[-1])"
node --check /tmp/app.js
```
