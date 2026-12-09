# Eventario — événements de la semaine à Montréal

Site statique (GitHub Pages) : les événements étudiants et de groupes à Montréal, semaine par semaine, avec sélection (« Tu y vas »), filtres, recherche, partage et export vers le calendrier.

## Fichiers

- `index.html` — l'app monopage (HTML/CSS/JS vanilla, aucun asset externe). Elle charge `data.json` en relatif.
- `data.json` — les données : semaines, événements par jour, picks initiaux. **Ne pas éditer à la main** ; il est régénéré par le refresh (commit).
- `dismissed.json` — réservé au pipeline de refresh (suppressions côté serveur) ; l'app n'en dépend pas.
- `sync-state.json` — état de la synchronisation calendrier côté Muse : liste des picks déjà appliqués au calendrier « Domicile ». Mis à jour par le pipeline ; l'app le lit pour afficher « ✓ Au calendrier ».
- `sw.js` — service worker (cache réseau d'abord). Enregistré par `index.html` : l'app démarre hors ligne.
- `manifest.json` — manifeste PWA (nom, icône, mode standalone).
- `apple-touch-icon.png` — icône 180 × 180 pour l'écran d'accueil iOS.
- `audit/` — rapports d'audit QA, direction artistique, UI/UX et front-end (référence, non chargé par l'app).

## Vues

- **Jour** (liste) : événements du jour, « Tu y vas », plan du jour (horaires, trajets, temps libre, itinéraire complet dans Google Maps), détail au tap sur un arrêt.
- **Calendrier 2 jours** : grille horaire façon Calendrier iOS.
- **Mois** : taper le mois de l'en-tête ouvre l'année ; taper un mois ouvre sa grille. Seuls les événements cochés y apparaissent (légende affichée).
- **Année** : 12 mini-mois, aujourd'hui en rouge, point sous les jours qui ont un événement, flèches `‹ année` / `année ›` et balayage horizontal.
- **Récap** : liste des picks et export `.ics` (avec `VTIMEZONE` de Montréal).
- **Détail d'un événement** : actions groupées comme dans Calendrier iOS — « Ajouter au calendrier » (fichier `.ics` avec rappel 30 min), « Partager », « Retirer ». Le lieu reste un lien vers Plans.

En-tête : mois/année à gauche, filtres et recherche à droite. Barre du bas : « Aujourd'hui », bascule liste/calendrier et Récap.

Navigation : pincer avec deux doigts change le zoom, comme Calendrier iOS. Doigts écartés = plus de détail (année → mois → 2 jours → jour) ; doigts rapprochés = vue plus large. Sur ordinateur : Ctrl + molette, ou pincement du trackpad. Taper le mois ouvre l'année, retaper le referme ; « Aujourd'hui » revient au jour présent ; Échap ferme les feuilles ; les flèches changent d'année dans la vue annuelle.

## État local (sur l'appareil)

Picks, suppressions (×), filtres et préférences sont gardés dans le `localStorage` (namespace `evenements-site-v1`). Au premier chargement, les picks sont initialisés depuis `data.json` (`pickStatus` « ajoute » / « choisi » = coché) ; ensuite, le localStorage fait foi. Les clés hors de la fenêtre de 35 jours sont purgées à chaque chargement.

## Refresh quotidien

Un scan quotidien (commit automatique) régénère `data.json` avec les nouvelles données : mêmes semaines glissantes (lundi → dimanche), mêmes filtres permanents. Le site se met à jour tout seul ; un simple rechargement affiche les données fraîches.

## Vérification locale

```sh
python3 -m http.server 3000   # puis ouvrir http://127.0.0.1:3000/
```

Contrôle de syntaxe du script :

```sh
python3 -c "import re;h=open('index.html',encoding='utf-8').read();open('/tmp/app.js','w',encoding='utf-8').write(re.findall(r'<script>(.*?)</script>',h,re.S)[-1])"
node --check /tmp/app.js
```
