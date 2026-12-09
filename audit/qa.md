# Audit QA — Eventario

Date : 8 décembre 2026 (heure de Montréal). Testé sur le serveur local (`http://127.0.0.1:3000`) et sur le site en ligne (`https://patricknzudom.github.io/eventario/`), à 390 × 844 et 1024 × 900, avec un navigateur automatisé (Playwright) et par lecture du code.

Aucun problème bloquant : l'app se charge, toutes les vues s'affichent, aucune erreur console dans le parcours normal.

---

## Important

### 1. L'état « exporté au calendrier » est perdu à chaque rechargement
- **Symptôme** : cocher un événement, ouvrir le Récap, exporter le `.ics` → le badge rouge disparaît et le texte passe à « ✓ Tout est au calendrier ». Recharger la page : le badge « 1 » revient et le texte repasse à « 1 événement à ajouter ».
- **Reproduire** : cocher un événement non « ajouté », Récap, « Ajouter au Calendrier (.ics) », recharger.
- **Cause** : `normalize()` (index.html, ligne 552, objet retourné lignes 592-601) reconstruit l'état sans la clé `exported`. `state.exported` est écrit par `syncBlock()` et lu par `isEventSynced()`, mais il est supprimé au chargement.
- **Correctif** : dans l'objet retourné par `normalize()`, ajouter `exported: s.exported || {},`.

### 2. Le service worker n'est jamais enregistré
- **Symptôme** : `sw.js` existe mais `navigator.serviceWorker.getRegistrations()` renvoie 0. Aucun cache hors ligne, aucun mode avion.
- **Cause** : aucun `navigator.serviceWorker.register(...)` dans `index.html` (0 occurrence de `serviceWorker`).
- **Correctif** : en fin de script, après le premier rendu :
  `if("serviceWorker" in navigator){ window.addEventListener("load", function(){ navigator.serviceWorker.register("sw.js"); }); }`
  Sinon, supprimer `sw.js` pour ne pas laisser croire que le hors ligne fonctionne.

### 3. L'icône d'écran d'accueil est un WebP, pas un PNG
- **Symptôme** : sur iPhone, « Sur l'écran d'accueil » peut afficher une icône vide ou une capture de page.
- **Cause** : `apple-touch-icon.png.webp` est un vrai fichier WebP (signature `RIFF…WEBP`), référencé par `<link rel="apple-touch-icon">`. iOS attend un PNG.
- **Correctif** : fournir `apple-touch-icon.png` en 180 × 180 PNG et pointer les deux `<link>` dessus.

### 4. Les étiquettes de la vue mensuelle sont illisibles
- **Symptôme** : sur décembre, les étiquettes font 9,5 px, sont larges de ~49 px et se coupent à 5 caractères (« Candy L… », « Commu… », « live@Cl… »). Le contraste bleu sur fond bleu clair est inférieur à 4,5:1.
- **Cause** : `.mois-etiq{font-size:9.5px}` + `evts.slice(0, 3)` dans `mensuelView()`.
- **Correctif** : passer à 11 px minimum, afficher 2 étiquettes + « +n », et assombrir la couleur du texte (par ex. `#0A5FCC` sur `#DCEBFF`). Alternative Apple : une pastille de couleur par événement, sans texte.

### 5. La vue mensuelle paraît vide : elle n'affiche que les événements cochés
- **Symptôme** : décembre a des événements presque tous les jours, mais seuls les jours cochés montrent des étiquettes. L'utilisateur voit un mois vide.
- **Cause** : `acceptesParJour()` filtre avec `accepte()`, qui exige `isPicked(e) || e.alreadyInCalendar`.
- **Correctif (décision produit)** : afficher une pastille pour tout événement visible, et garder les étiquettes pour les événements cochés. Sinon, ajouter une ligne d'explication sous le titre du mois.

### 6. La vue annuelle s'ouvre avec le mois courant en bas de l'écran
- **Symptôme** : à 390 × 844, décembre (le mois courant) apparaît à 528 px du haut, sous septembre-octobre-novembre. La page est déjà au défilement maximal (1818 px).
- **Cause** : `ouvrirAnnee()` défile jusqu'au haut du mois cible, mais le document est trop court pour aller plus loin.
- **Correctif** : ajouter de l'espace sous la grille, par ex. `.annee-wrap{padding-bottom:60vh}`, pour que le dernier mois puisse remonter en haut.

### 7. Les cases du mois ont un `aria-label` technique
- **Symptôme** : un lecteur d'écran annonce « 2026-12-08 » au lieu de « mardi 8 décembre ».
- **Cause** : `mensuelView()`, `aria-label="' + esc(c.date) + '"`.
- **Correctif** : construire le libellé avec `nomJour(c.date)` + jour + `MOIS_FR[mois]`, comme `fullDayLabel()`.

### 8. La case à cocher n'expose pas son état
- **Symptôme** : VoiceOver lit « Cocher cet événement » sans dire si c'est déjà coché.
- **Cause** : `.case-zone` n'a ni `aria-pressed` ni `role="checkbox"` (vérifié : `pressed: null`).
- **Correctif** : ajouter `aria-pressed="true|false"` sur le bouton et le mettre à jour dans le gestionnaire de clic.

### 9. Zones tactiles trop petites
- **Symptôme** : `.btn-x` mesure 44 × 36 px (hauteur < 44) ; `.cal-chip` a `min-height:24px` ; les liens `.c-source` et `.c-lieu-lien` font 20-21 px de haut.
- **Cause** : CSS `.btn-x{height:36px}`, `.cal-chip{min-height:24px}`.
- **Correctif** : `.btn-x{height:44px}`, `.cal-chip{min-height:32px;padding:5px 6px}`, et ajouter `padding:6px 0` aux liens de carte.

### 10. Un `data.json` invalide affiche l'erreur JavaScript brute
- **Symptôme** : « Erreur · Expected property name or '}' in JSON at position 1 (line 1 column 2) ».
- **Cause** : `catch` du démarrage affiche `err.message`.
- **Correctif** : message fixe « Données illisibles. Rechargez la page. » et garder `err.message` dans `console.error`.

### 11. La vue annuelle ne montre pas où sont les événements
- **Symptôme** : 12 mois de chiffres, aucune indication des jours qui ont des événements. L'utilisateur doit ouvrir chaque mois.
- **Cause** : `anneeView()` n'ajoute que les classes `aujourdhui` et `focus`.
- **Correctif** : ajouter une pastille de 3 px sous le numéro pour les jours qui ont un événement accepté (réutiliser `acceptesParJour()`), ou au minimum pour le mois courant.

---

## Mineur

12. **Chevron trompeur** : dans la vue mensuelle, l'en-tête « ‹ Décembre » ouvre l'annuelle, mais le chevron suggère un retour. Utiliser un chevron vers le bas, ou retirer le chevron quand on est déjà en mensuel.
13. **Code mort** : `scrollAvantMensuel` (déclaré, plus utilisé) ; `localComments`, `syncSentAt`, `syncFingerprint` sont conservés par `normalize()` mais jamais lus.
14. **README périmé** : il décrit un bouton « Synchroniser mon calendrier » (issue GitHub) qui n'existe plus ; le Récap n'a que « Ajouter au Calendrier (.ics) ».
15. **Fourchette de 35 jours** : `JOURS` va jusqu'au 11 janvier 2027 alors que `data.json` s'arrête au 3 janvier. Le commentaire dit « jamais au-delà du dernier jour couvert par les données » : le code et le commentaire ne sont pas d'accord.
16. **État vide peu clair** : dans le calendrier, quand les filtres masquent tout, le message est « Filtres actifs ». Préférer « Aucun événement avec ces filtres ».
17. **Casse incohérente** : « toute la journée » (minuscule) vs « Toute la semaine » (majuscule) ; « Rien de coché » vs « Aucun événement ».
18. **Animations** : aucune prise en charge de `prefers-reduced-motion` (flash des cartes, feuilles qui glissent).
19. **Titres** : pas de `<h1>` ; la page commence à `<h2>`. Les feuilles (filtres, détail) n'ont pas `role="dialog"` ni `aria-modal`, et le focus n'est pas piégé.
20. **`.ics`** : `DTSTART;TZID=America/Toronto` sans composant `VTIMEZONE`. Outlook peut décaler l'heure. Ajouter le bloc `VTIMEZONE` ou utiliser UTC.
21. **Poids** : `data.json` fait 315 Ko (420 événements) et est rechargé sans cache à chaque visite (`cache:"no-store"`). Acceptable, mais un `ETag`/`If-None-Match` éviterait 315 Ko par ouverture.
22. **Pas de `manifest.json`** : installation Android sans nom, icône ni couleur.
23. **Lettres de jours répétées 12 fois** dans la vue annuelle : bruit visuel (à trancher avec la DA).

---

## Vérifié et conforme (ne pas casser)

- Les 5 vues s'affichent sans erreur console : jour, calendrier 2 jours, mensuel, annuel, Récap.
- Navigation : mois → année → mois → jour ; année → retour (liste, calendrier ou Récap) ; « Aujourd'hui » depuis chaque vue ; bascule liste/calendrier depuis l'année.
- Balayages tactiles : jour, calendrier, mois, année (2026 ↔ 2027, borné). Le clic après balayage est bien neutralisé.
- Filtres indépendants liste/calendrier, « Tout afficher », badge de synchronisation.
- Feuille de détail (ouverture, fermeture par le voile, « Retirer »), carte du jour, export `.ics` (téléchargement `evenements.ics`).
- `localStorage` vide, corrompu ou avec des champs invalides : aucun plantage, état normalisé.
- `data.json` absent (404) : « Erreur · HTTP 404 » ; JSON invalide : message affiché.
- Mois sans données : « Aucun événement ce mois-ci », cases désactivées.
- Dernier jour de la fourchette : « Aucun événement », calendrier borné à 2 colonnes.
- Événement sans heure : chip « toute la journée » dans le calendrier.
- Événement « Toute la semaine » injecté : section et carte correctes.
- `aria-label` de l'en-tête (« Vue annuelle » / « Fermer la vue annuelle ») et des 12 mois (« Janvier 2027 »…).

---

## Résumé

1. Aucun bloquant ; l'app est stable et le parcours complet fonctionne.
2. Le bug le plus visible : l'état d'export `.ics` n'est pas persisté, le badge revient après rechargement (correctif d'une ligne dans `normalize()`).
3. Le service worker n'est jamais enregistré et l'icône iOS est un WebP : deux promesses non tenues côté PWA.
4. Les vues mensuelle et annuelle sont trop pauvres en information (étiquettes de 9,5 px, mois vides, aucune pastille d'événement).
5. Reste de l'accessibilité : libellés de dates techniques, état des cases non exposé, cibles tactiles sous 44 px.
