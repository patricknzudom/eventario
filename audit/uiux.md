# Audit UI/UX — Eventario

Date : 9 décembre 2026. Périmètre : parcours, navigation, découvrabilité, états, microcopie, accessibilité.
Méthode : parcours réels dans un navigateur automatisé, largeur 390 px, sur `index.html` (serveur local), plus lecture du code.
Aucun fichier de l'app n'a été modifié.

Captures : `audit/uiux-mois.png`, `audit/uiux-mois-vide.png`, `audit/uiux-detail.png`, `audit/uiux-recap.png`.

---

## Bloquant

### 1. L'erreur de chargement est technique, en anglais, sans reprise
- **Écran** : liste, au chargement. `data.json` indisponible → `#main .vide` affiche `Erreur · Failed to fetch`.
- **Problème** : message technique, en anglais, aucun moyen de réessayer. L'utilisateur reste bloqué.
- **Correction** : extraire la chaîne `Promise.all([...])` du démarrage dans une fonction `chargerDonnees()`. Dans `.catch`, afficher :
  `Impossible de charger les événements.` puis `Vérifie ta connexion, puis réessaie.` et un bouton `Réessayer` (classe `.btn-sync`, libellé `Réessayer`) qui appelle `chargerDonnees()`.

### 2. Impossible de changer d'année sans balayage
- **Écran** : vue annuelle. `goAnnee(delta)` n'est appelé que par le geste tactile (`zone === "annee"`).
- **Problème** : à la souris ou au clavier, l'utilisateur reste sur 2026. 2027 est inatteignable. Aucun indice qu'on peut balayer.
- **Correction** : ajouter sous le titre de l'année une rangée `.annee-nav` avec deux boutons `‹ 2025` et `2027 ›` (libellés `Année précédente` / `Année suivante`, `aria-label` explicite), qui appellent `goAnnee(-1)` / `goAnnee(1)`. Désactiver le bouton quand `goAnnee` ne changerait rien (bornes `JOURS[0]` / dernier jour). Ajouter aussi les flèches gauche/droite au clavier quand `vue === "annee"`.

### 3. Suppression d'un événement sans confirmation ni annulation
- **Écran** : liste et Récap, bouton `×` (`.btn-x`, 44 × 36 px).
- **Problème** : un tap mal placé retire l'événement définitivement (`state.dismissed`). Aucun retour, aucune annulation.
- **Correction** : après `state.dismissed.push(k)`, afficher un bandeau bas `.toast` pendant 5 s : `Événement retiré` + bouton `Annuler`. `Annuler` retire la clé de `state.dismissed`, remet `state.picks[k]` si l'événement était coché, puis `rerenderKeepScroll()`.

### 4. Taper une carte de la liste n'ouvre rien
- **Écran** : liste du jour. Un tap sur `.c-main` ne fait rien ; dans la vue calendrier, un tap sur un bloc ouvre `ouvrirDetail`.
- **Problème** : deux comportements pour le même objet. L'utilisateur ne peut pas lire le détail (note, prix, source) depuis la liste.
- **Correction** : dans `card(e)`, ajouter sur `.c-main` un écouteur `click` qui appelle `ouvrirDetail(e, {jour: day})`. Garder `.case-zone` et `.btn-x` avec `stopPropagation`. Ajouter `cursor:pointer` sur `.c-main`.

---

## Important

### 5. Le chevron du mois ment sur son action
- **Écran** : liste et calendrier, bouton `#hMois` : chevron `‹` (retour) + nom du mois.
- **Problème** : le chevron annonce « retour », mais le tap ouvre la vue annuelle. Dans la vue annuelle, le même chevron ferme bien la vue.
- **Correction** : garder `‹` seulement quand `vue === "annee"`. Dans les autres vues, remplacer par un chevron vers le bas (`⌄`, même SVG tourné de 90°) : il annonce « ouvrir ». Modifier `renderHeader()` pour changer le SVG selon `vue`.

### 6. Un mois hors données est une impasse
- **Écran** : vue mensuelle, par exemple juillet 2026 ou mars 2027. Message `Aucun événement ce mois-ci`, 0 case active, balayage inopérant (`goMois` borné à décembre 2026 – janvier 2027).
- **Problème** : rien à taper, rien à balayer. Seules sorties : l'en-tête (peu évident) ou `Aujourd'hui`.
- **Correction** : quand `nbDispo === 0`, ajouter sous le message un bouton `Aller à décembre 2026` (premier mois avec données) qui appelle `ouvrirMoisDepuisAnnee` avec les bonnes valeurs. Autoriser aussi `goMois` à revenir vers le mois avec données le plus proche au lieu de ne rien faire.

### 7. Un tap juste après un balayage est ignoré sans explication
- **Écran** : vues mois et année. Constaté : après un balayage, un tap sur un mois ne fait rien.
- **Problème** : le garde-fou `Date.now() - swipePageAt < 400` avale le tap pendant 400 ms. L'utilisateur croit que le mois n'est pas cliquable.
- **Correction** : réduire la fenêtre à 150 ms, et ne bloquer que si le tap tombe sur la même case que le balayage. Garder `preventDefault` mais pas de blocage silencieux au-delà.

### 8. La barre du bas arrive en dernier au clavier
- **Écran** : toutes les vues. Ordre observé : `#hMois`, `#btnVue`, 7 jours, puis les liens des cartes, puis `Aujourd'hui`, `Filtres`, `Récap`.
- **Problème** : la navigation principale est après tout le contenu. Un utilisateur au clavier traverse 4 cartes avant d'atteindre `Récap`.
- **Correction** : déplacer `<nav class="barre-bas">` avant `<main>` dans le HTML. La barre est `position:fixed`, donc aucun changement visuel.

### 9. Aucun anneau de focus visible
- **Écran** : toutes les vues. `outline: none` sur `#hMois` au focus.
- **Problème** : au clavier, on ne voit pas où l'on est.
- **Correction** : ajouter dans le CSS
  `:focus-visible{outline:2px solid var(--bleu);outline-offset:2px;border-radius:8px}`.

### 10. Contraste insuffisant du gris
- **Écran** : heures, hôte, lieu, en-tête de date, lettres des mini-mois.
- **Problème** : `--gris:#8E8E93` sur blanc = 3,26:1, sous le minimum de 4,5:1 pour du petit texte (mesuré).
- **Correction** : passer `--gris` à `#6C6C70` (5,23:1, mesuré). Garder `#8E8E93` seulement pour les traits et les jours voisins.

### 11. Les cases du mois annoncent une date ISO
- **Écran** : vue mensuelle. `aria-label="2026-12-08"`.
- **Problème** : illisible pour un lecteur d'écran.
- **Correction** : utiliser `fullDayLabel({date: c.date, dayName: nomJour(c.date)})` → `Mardi 8 décembre`.

### 12. Les feuilles ne sont pas des dialogues et Échap ne les ferme pas
- **Écran** : Filtres, Détail, Carte du jour. Aucun `role`, aucun `aria-modal` ; `Escape` laisse la feuille ouverte (vérifié).
- **Correction** : ajouter `role="dialog" aria-modal="true"` et `aria-labelledby` sur les trois `.feuille`. Ajouter un écouteur `keydown` global : `Escape` ferme la feuille ouverte (`fermerFeuille`, `fermerDetail`, `fermerCarteJour`).

### 13. Le titre de la feuille Détail est vide
- **Écran** : Détail d'un événement. `<h2></h2>`.
- **Problème** : titre vide annoncé par les lecteurs d'écran.
- **Correction** : dans `ouvrirDetail`, écrire `document.querySelector("#feuilleDetail .feuille-top h2").textContent = e.title;` et garder le titre dans le corps.

### 14. La case à cocher garde le même libellé une fois cochée
- **Écran** : cartes. `aria-label="Cocher cet événement"` dans les deux états.
- **Correction** : `aria-label` = `Décocher cet événement` quand `picked`, et `aria-pressed="true|false"` sur `.case-zone`.

### 15. La vue mensuelle ne montre que les événements cochés, sans le dire
- **Écran** : vue mensuelle. Les étiquettes viennent de `acceptesParJour()` (cochés ou déjà au calendrier).
- **Problème** : un mois peut paraître vide alors que des événements existent. Aucune légende.
- **Correction** : sous le nom du mois, une ligne `.mois-legende` en 12 px gris : `Seuls tes événements cochés apparaissent.` Et afficher un petit point sous les jours qui ont des événements non cochés.

### 16. « Aucun événement » ne distingue pas les deux causes
- **Écran** : liste du jour, quand les filtres masquent tout.
- **Problème** : même message si le jour est vide ou si les filtres cachent les événements.
- **Correction** : si `visibleEvents(day.events).length > 0` mais que la liste filtrée est vide, afficher `Aucun événement avec ces filtres` + bouton `Tout afficher` (réutiliser le comportement de `#btnToutAfficher`).

### 17. La vue annuelle ne montre aucun événement
- **Écran** : vue annuelle.
- **Problème** : impossible de repérer les jours chargés. L'utilisateur tape au hasard.
- **Correction** : dans `anneeView`, marquer les jours qui ont au moins un événement coché (`acceptesParJour()[c.date]`) avec la classe `.annee-case.point` et un point de 3 px sous le chiffre.

---

## Confort

### 18. L'année s'ouvre au milieu d'un mois
- **Écran** : vue annuelle, à l'ouverture. Le mois cible est coupé en haut.
- **Correction** : `scroll-margin-top: calc(var(--entete-h) + 8px)` sur `.annee-mois`, puis `bloc.scrollIntoView({block:"start"})` dans `ouvrirAnnee`.

### 19. Le bouton `×` est plus petit que 44 px de haut
- **Écran** : cartes et Récap. Mesuré 44 × 36.
- **Correction** : `.btn-x{height:44px}`.

### 20. Étiquettes du mois trop petites
- **Écran** : vue mensuelle. `.mois-etiq` à 9,5 px.
- **Correction** : 10,5 px minimum, et limiter à 2 étiquettes + `+N` pour garder de la place.

### 21. Aucun respect de `prefers-reduced-motion`
- **Correction** : `@media (prefers-reduced-motion: reduce){*{animation:none!important;transition:none!important}}`.

### 22. Les gestes ne sont pas annoncés
- **Problème** : balayer pour changer de jour, de mois, d'année n'est écrit nulle part.
- **Correction** : une seule ligne d'aide au premier lancement, sous le bandeau : `Balaye pour changer de jour.` (drapeau `state.hintSwipe` dans le localStorage, masquée après le premier balayage).

### 23. Le badge du Récap n'a pas de libellé
- **Écran** : barre du bas. Le badge affiche `1` sans texte accessible.
- **Correction** : `#btnRecap` `aria-label` = `Récap, 1 événement à synchroniser` quand le badge est présent.

### 24. Le bouton Filtres agit sur une autre vue que celle affichée
- **Écran** : vue annuelle. `filtresCourants()` renvoie `state.filtres` (liste), sans effet visible sur l'année.
- **Correction** : masquer `#btnTypes` quand `vue === "annee"`, ou appliquer les filtres du calendrier.

### 25. Le nom de l'app n'apparaît jamais
- **Correction** : `aria-label="Eventario"` sur `<header>` et un `title` sur la page suffisent ; ne pas ajouter de titre visuel, l'en-tête Apple est volontairement minimal.

---

## Parcours idéal en 6 étapes

1. **Ouvrir** : la liste du jour s'affiche avec « Mardi 8 décembre ». Le mois en haut à gauche porte un chevron vers le bas : il annonce une ouverture.
2. **Choisir un jour** : tap sur un jour du bandeau, ou balayage horizontal. La liste suit, sans rechargement.
3. **Décider** : tap sur une carte → détail complet (hôte, lieu, prix, note, source) avec `Retirer` si l'événement est coché. La case à cocher reste un geste séparé, avec un retour immédiat (« Tu y vas » apparaît en haut).
4. **Voir large** : tap sur le mois → année entière, mois courant aligné en haut, points sous les jours chargés, flèches `‹ 2025` / `2027 ›` pour changer d'année.
5. **Descendre d'un niveau** : tap sur un mois → grille du mois avec la légende « Seuls tes événements cochés apparaissent ». Tap sur un jour → retour à la liste de ce jour.
6. **Finaliser** : `Récap` → vérifier les choix, `Ajouter au Calendrier (.ics)`, badge à zéro. Chaque suppression peut être annulée pendant 5 s.
