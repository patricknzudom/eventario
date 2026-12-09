# Audit front-end — Eventario (`index.html`)

Audit du 9 décembre 2026. Fichier : 2 122 lignes, 104 Ko (CSS 19,7 Ko, 182 règles, 9 variables).
Données : `data.json` 322 Ko, 4 semaines, 398 événements chargés.
Mesures faites dans Chromium, 320 px et 390 px, sur le serveur de test.
Captures : `audit/shot-320-jour.png`, `audit/shot-320-calendrier.png`, `audit/shot-320-annee.png`, `audit/shot-320-recap.png`.

Mesures de rendu (`render()` complet, moyenne sur 5 appels) :
liste 3 ms · calendrier 3 ms · mensuel 6 ms · annuel 11 ms · 176 nœuds en vue liste.
Aucune erreur console. Aucun débordement horizontal à 320 px (scrollWidth 305).

---

## A. Risque — à corriger

### A1. `state.exported` est perdu à chaque rechargement (bug d'état)
- **Problème** : `saveState()` écrit bien `exported` dans le localStorage, mais `normalize()` ne le renvoie pas. Après un rechargement, `state.exported` vaut `undefined` : les événements exportés en `.ics` perdent le tag « ✓ Au calendrier » et le compteur de synchro les recompte.
- **Vérifié** : clés du localStorage avant rechargement = `[…, syncFingerprint, exported]` ; après rechargement = `[…, syncFingerprint]`.
- **Emplacement** : `normalize()`, ligne 552, objet retourné ligne ~590.
- **Correctif** : ajouter `exported: s.exported || {},` dans l'objet retourné.
- **Coût** : 1 ligne. **Sûr.**

### A2. Le service worker n'est jamais enregistré
- **Problème** : `sw.js` existe (cache network-first, `eventario-v2`) mais aucun `navigator.serviceWorker.register` dans `index.html` (0 occurrence). Le fichier ne sert donc à rien : pas de hors-ligne, pas de cache.
- **Emplacement** : fin du `<script>`, après le bloc `Promise.all([fetch…])` (ligne 2070).
- **Correctif** : enregistrer après le premier rendu :
  `if ("serviceWorker" in navigator) window.addEventListener("load", function(){ navigator.serviceWorker.register("sw.js"); });`
  Sinon, supprimer `sw.js` pour ne pas laisser croire à un mode hors-ligne.
- **Coût** : 3 lignes. **Sûr** (le cache est network-first, donc pas de version figée). Penser à incrémenter `CACHE_NAME` à chaque changement de stratégie.

### A3. Icône d'écran d'accueil en WebP
- **Problème** : `apple-touch-icon.png.webp` est un fichier WebP (`file` : « RIFF … Web/P »), déclaré `type="image/png"`. iOS n'accepte pas WebP pour `apple-touch-icon` : l'icône de l'écran d'accueil reste vide ou générique.
- **Emplacement** : lignes 11-12.
- **Correctif** : fournir `apple-touch-icon.png` (180×180, PNG) et pointer les deux balises dessus.
- **Coût** : 1 fichier + 2 lignes. **Sûr.**

### A4. Le focus clavier est perdu après chaque action
- **Problème** : `render()` fait `main.innerHTML = ""` puis reconstruit tout. Après un clic sur une case à cocher, `document.activeElement` est `BODY` (mesuré). Un utilisateur au clavier ou avec un lecteur d'écran repart du début de la page.
- **Emplacement** : `render()` ligne 877, appelé par `rerenderKeepScroll()`.
- **Correctif** : avant le rendu, mémoriser la clé de l'élément actif (`data-key` sur les cartes et les cases), puis après le rendu, refaire `.focus()` sur l'élément correspondant. Alternative plus propre : mettre à jour la carte concernée au lieu de tout reconstruire.
- **Coût** : moyen (30-40 lignes). **Sûr**, à tester au clavier.

### A5. `nowToronto()` est appelé environ 400 fois par passe complète
- **Problème** : `isPast()` appelle `eventEnd()` puis `nowToronto()`, qui fait un `toLocaleString("en-US")` + `new Date(...)` à chaque appel. Une passe sur les 398 événements coûte **19,4 ms**, dont ~16 ms pour `nowToronto()` (0,04 ms × 398). La vue mensuelle (`acceptesParJour`) et le démarrage font une passe complète.
- **Emplacement** : `nowToronto()` ligne 611, `isPast()` ligne 637.
- **Correctif** : mémoïser l'heure courante (`var cacheNow = null, cacheNowAt = 0;` et rafraîchir si `Date.now() - cacheNowAt > 1000`), ou passer `now` en paramètre à `isPast`.
- **Coût** : 6 lignes. **Sûr.** Gain mesuré attendu : passe complète de 19 ms à ~3 ms.

### A6. Aucun délai maximum sur le chargement des données
- **Problème** : si `data.json` ne répond pas (réseau lent, coupure), la page reste sur « Chargement… » sans fin et sans message.
- **Emplacement** : `Promise.all([fetch…])` ligne 2070.
- **Correctif** : `AbortController` avec `setTimeout(10000)`, et dans `.catch`, afficher « Connexion lente · Réessayer » avec un bouton qui relance le chargement.
- **Coût** : ~15 lignes. **Sûr.**

### A7. Échec d'écriture du localStorage invisible
- **Problème** : `saveState()` avale l'exception (`catch(err){}`). Si le quota est plein (Safari privé, stockage saturé), la coche s'affiche mais n'est jamais enregistrée.
- **Emplacement** : `saveState()` ligne 606.
- **Correctif** : renvoyer `true`/`false` et afficher un bandeau discret « Enregistrement impossible sur cet appareil » quand c'est `false`.
- **Coût** : ~10 lignes. **Sûr.**

---

## B. Dette — à planifier

### B1. Code minifié sur une seule ligne
- `icsEsc`, `icsNextDay`, `exportIcs`, `syncBlock` : ligne 1153, **3 907 caractères**. `appleMapsQuery` : ligne 915, ~2 000 caractères avec 20 expressions régulières enchaînées.
- **Correctif** : reformater avec des retours à la ligne et des variables nommées. Aucun changement de comportement.
- **Coût** : 1 h. **Risque faible**, mais gros diff : à faire seul, sans autre changement dans le même commit.

### B2. Code mort
- `totalPicks`, `fingerprintOf`, `syncIssue`, `issueUrl`, `ISSUES_NEW`, `fmtDateTime`, `localComments` (stocké dans `normalize`, jamais affiché).
- **Correctif** : supprimer. Vérifier `localComments` avec le pipeline avant de le retirer (migration de données).
- **Coût** : petit. **Sûr** sauf `localComments`.

### B3. Duplication des noms de mois et reflow forcé
- Trois listes de mois : `MOIS_FR` (l.745), `MOIS_COURT` (l.794), plus deux tableaux locaux identiques dans `fmtDateTime` (l.733) et `fmtScan` (l.766).
- `--entete-h` est mesuré en JS à chaque rendu (`document.querySelector("header").offsetHeight`), après des écritures DOM : reflow synchrone forcé.
- **Correctif** : un seul tableau `MOIS` + `MOIS_COURT` dérivé ; `ResizeObserver` sur `header` pour `--entete-h`.
- **Coût** : petit. **Sûr.**

### B4. Aucune requête `@media`
- 182 règles, 0 `@media`. Le responsive repose uniquement sur des largeurs fluides. À 320 px, la carte de la vue liste est serrée : colonne d'heure 72 px + contrôles 44 px laissent ~150 px au texte, le lieu passe sur 5 lignes (voir `shot-320-jour.png`).
- **Correctif** : 2 points de rupture.
  `@media (max-width:360px){ .c-heure{flex-basis:56px;font-size:12px} .c-titre{font-size:16px} .tyv-heure{min-width:70px} }`
  `@media (min-width:700px){ .annee-wrap{display:grid;grid-template-columns:1fr 1fr;gap:0 24px} }`
- **Coût** : petit. **Risque visuel** : à valider avec la DA.

### B5. `data.json` (322 Ko) rechargé sans cache à chaque visite
- `fetch("data.json", {cache: "no-store"})` ligne 2070 : aucun cache HTTP, aucun cache applicatif (le SW n'est pas enregistré, cf. A2).
- **Correctif** : enregistrer le SW (A2) et laisser son cache network-first servir la copie hors-ligne ; garder `no-store` seulement si les données changent plusieurs fois par jour.
- **Coût** : petit une fois A2 fait. **Risque** : données périmées si le cache passe en cache-first.

### B6. Reconstruction complète du DOM à chaque changement
- `render()` vide `#main` et recrée tout : 176 nœuds en liste, ~700 en vue annuelle (12 mois × 49 cases).
- Mesures actuelles : 3 à 11 ms. **Ce n'est pas un problème de performance aujourd'hui.**
- **Correctif** : ne rien faire pour l'instant. Si la liste grandit, mettre à jour la carte touchée seulement.
- **Coût** : élevé. **Risqué** : ne pas toucher sans besoin mesuré.

### B7. Accessibilité technique incomplète
- Pas de `h1` (le titre de page est un bouton). Pas de `<noscript>`. Pas de `meta name="description"`.
- `#btnTypes` a `aria-haspopup="true"` mais pas `aria-expanded`.
- `.mois-case` a un `aria-label` égal à la date ISO brute (`2026-12-10`), pas une date lisible.
- Les trois `.feuille` n'ont ni `role="dialog"` ni `aria-modal` ; aucun `keydown` dans le fichier : `Escape` ne ferme rien (vérifié, 0 occurrence).
- Aucun `:focus-visible`, aucun `aria-live` pour les mises à jour (compteur de synchro, « Aucun événement »).
- **Correctif** : un `h1` en `.sr-only`, `aria-expanded` piloté par `ouvrirFeuille`/`fermerFeuille`, `aria-label` lisible (`fullDayLabel`), `role="dialog" aria-modal="true"`, un écouteur `keydown` global pour `Escape`, une règle `:focus-visible{outline:2px solid var(--bleu);outline-offset:2px}`.
- **Coût** : petit par point, ~1 h au total. **Sûr.**

### B8. Pas de `prefers-reduced-motion`
- 3 transitions CSS (feuilles, voile) + `scrollIntoView({behavior:"smooth"})` + `flash`. Aucune media query de mouvement réduit.
- **Correctif** : `@media (prefers-reduced-motion:reduce){ *{transition:none!important;animation:none!important} }` et `behavior: auto` si la préférence est active.
- **Coût** : petit. **Sûr.**

### B9. Pas de mode sombre
- `--fond:#FFFFFF` en dur, `theme-color` unique, aucune règle `prefers-color-scheme`. En mode sombre iOS, l'app reste blanche.
- **Correctif** : jeu de variables sombres + `theme-color` avec `media="(prefers-color-scheme: dark)"`.
- **Coût** : moyen (revoir les 9 variables et les couleurs en dur `#fff`, `#F2F2F7`, `#1C1C1E`, `#E9E9EB`).
- **Risque** : visuel, à valider avec la DA avant de coder.

### B10. Pas d'outillage
- Aucun `package.json`, aucun lint, aucun test. La vérification de syntaxe se fait à la main (`node --check` sur le script extrait).
- **Correctif** : optionnel. Un script `tools/check.sh` qui extrait le `<script>` et lance `node --check` suffit pour ce projet sans dépendances.
- **Coût** : petit. **Sûr.**

---

## C. Confort — bon état, à conserver

- `esc()` est appliqué partout dans les gabarits HTML : aucun cas d'injection trouvé.
- `el()` passe par `<template>` : pas de `innerHTML` exécuté sur du contenu utilisateur.
- `loadState()` et `normalize()` protègent le localStorage corrompu (try/catch + valeurs par défaut + migration douce).
- Tous les `getElementById` du JS existent dans le HTML (vérifié : ensemble vide).
- `setInterval(majLigneMaintenant, 30000)` sort tôt si la vue n'est pas le calendrier : pas de travail inutile.
- Commentaires en français, nommage cohérent, une fonction = une intention.
- `pruneExpiredState()` supprime les picks hors fenêtre de 35 jours : c'est voulu, mais à documenter dans le README.
- 5 sélecteurs CSS dupliqués seulement (`.cal-entetes`, `.cal-toute-journee`, `.cal-grille`, deux `::before`) : négligeable.

---

## D. Sûr ou risqué

| # | Point | Risque de régression | À faire seul dans un commit |
|---|-------|----------------------|-----------------------------|
| A1 | `exported` dans `normalize` | très faible | non |
| A2 | Enregistrer le SW | faible | oui |
| A3 | Icône PNG | nul | non |
| A4 | Focus après rendu | moyen | oui |
| A5 | Mémoïser `nowToronto` | faible | non |
| A6 | Timeout du fetch | faible | non |
| A7 | Quota localStorage | faible | non |
| B1 | Reformater le code minifié | faible mais gros diff | oui |
| B4 | Points de rupture CSS | visuel | oui |
| B6 | Rendu incrémental | élevé | oui, et seulement si mesuré |
| B9 | Mode sombre | visuel | oui |

---

## E. Les 3 corrections à faire en premier

1. **A1 — `exported` dans `normalize()`** : 1 ligne, corrige une perte de données réelle et vérifiée.
2. **A2 + A3 — service worker et icône PNG** : rendent le mode hors-ligne et l'icône iPhone réellement fonctionnels. Aujourd'hui les deux sont inertes.
3. **A4 + B7 — focus après rendu et `Escape` pour fermer les feuilles** : sans cela, l'app est inutilisable au clavier et pénible au lecteur d'écran.

Ensuite, deux gains rapides et sans risque : **A5** (passe complète de 19 ms à ~3 ms) et **A6** (plus de « Chargement… » sans fin).
