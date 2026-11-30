# Événements de la semaine — site statique

Version GitHub Pages du wizard « Événements de la semaine » : les événements étudiants et de groupes/personnes à Montréal, semaine par semaine, avec sélection (« Tu y vas »), filtre Assos étudiantes / Groupes et personnes, et commentaires par événement.

## Fichiers

- `index.html` — l'app monopage (HTML/CSS/JS vanilla, aucun asset externe). Elle charge `data.json` en relatif.
- `data.json` — les données : 2 semaines, événements par jour, picks initiaux et commentaires existants. **Ne pas éditer à la main** ; il est régénéré par le refresh (commit).
- `dismissed.json` — réservé au pipeline de refresh (suppressions côté serveur) ; l'app n'en dépend pas (les suppressions faites dans l'interface vivent dans le localStorage de l'appareil).
- `sync-state.json` — l'état de la synchronisation calendrier côté Muse : la liste des picks déjà appliqués au calendrier « Domicile » (`appliedPicks`, avec leur `calendarEventId` quand il est connu). Amorcé depuis l'ancien espace (les 13 événements déjà ajoutés portent `"origin": "espace"` et un `calendarEventId` à `null` : la première sync les adopte sans les recréer). Mis à jour par le pipeline à chaque sync traitée ; l'app ne le lit pas.

## État local (sur l'appareil)

Picks, suppressions (×) et commentaires écrits sont gardés dans le `localStorage` du navigateur (namespace `evenements-site-v1`). Au premier chargement, les picks sont initialisés depuis `data.json` (`pickStatus` « ajoute » / « choisi » = coché) ; ensuite, le localStorage fait foi. Le localStorage garde aussi l'horodatage et l'empreinte de la dernière demande de sync envoyée, pour afficher « Dernière demande envoyée » et signaler les « Modifications non synchronisées » dans le Récap.

## Canal commentaires — issues GitHub

Sous chaque carte, la boîte de commentaire + le bouton « Envoyer à Muse » ouvrent une issue GitHub **préremplie** sur le dépôt `patricknzudom/evenements` (nouvel onglet, connexion GitHub requise) :

- titre : `Commentaire — <titre de l'événement>`
- corps : première ligne `type: commentaire`, puis les références de l'événement (clé `date|titre|hôte`, date, titre, hôte, lieu, heure, lien source), puis `Commentaire de Patrick :` et le texte tapé.

Le commentaire est aussi enregistré localement et affiché dans la liste de la carte. Les issues `Commentaire — …` ouvertes sont lues et traitées par Muse lors de ses passages réguliers ; une fois le correctif appliqué, la résolution apparaît dans `data.json` au refresh suivant (« Réglé ✓ » sous la carte).

## Canal sync calendrier — issue « Sync calendrier » (route B, différée)

En haut du Récap, le bouton « Synchroniser mon calendrier » ouvre une seule issue GitHub préremplie sur `patricknzudom/evenements` :

- titre : `Sync calendrier`
- corps : première ligne `type: sync-calendrier`, puis un bloc JSON (```json) contenant la liste **complète** des picks actuels (état désiré, pas un différentiel) : pour chaque pick, `key`, `date`, `title`, `host`, `venue`, `startTime`, `endTime`, `timeLabel`, `sourceUrl`.

Un passage régulier (environ toutes les 30 minutes) lit la dernière issue `Sync calendrier`, compare la liste à `sync-state.json` et applique les ajouts et les retraits au calendrier « Domicile » de l'iPhone — **en différé, pas instantanément**. Les 13 picks déjà ajoutés via l'ancien espace sont adoptés tels quels (ils figurent dans `appliedPicks`), pas recréés.

## Refresh quotidien

Un scan quotidien (commit automatique) régénère `data.json` avec les nouvelles données : mêmes semaines glissantes (lundi → dimanche, 2 semaines chargées), mêmes filtres permanents appliqués à la collecte. Le site se met donc à jour tout seul ; un simple rechargement de la page affiche les données fraîches. Aucun bouton « Rafraîchir » dans l'interface : ce n'est pas un faux bouton, c'est le commit qui rafraîchit.
