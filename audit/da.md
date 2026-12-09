# Audit direction artistique — Eventario

Méthode : captures à 390 px et 1024 px (`audit/shots/`), mesures DOM (getBoundingClientRect, getComputedStyle) et calcul des rapports de contraste WCAG sur les couleurs réelles. Aucun fichier de l'app n'a été modifié.

Référence : Calendrier iOS (SF Pro, échelle de styles Apple, rouge système pour « aujourd'hui », gris secondaire, pilules flottantes).

---

## 1. Fort impact (P1)

### 1.1 Étiquettes du mois quasi illisibles
- Actuel : `.mois-etiq` — `font-size:9.5px`, texte `catColor(e)` sur `fondType(e)`.
  Mesures : vert `#34C759` sur `#DCF5E3` = **1,93:1** ; bleu `#007AFF` sur `#DBECFF` = **3,34:1**. Seuil AA = 4,5:1.
- Proposé : `font-size:11px; font-weight:600; padding:1px 4px; border-radius:4px;`
  Texte par type : `#1E7A34` (vert, 4,68:1) et `#0057B8` (bleu, 5,71:1).
  Ajouter une fonction `texteType(e)` à côté de `fondType(e)` et l'utiliser dans `mensuelView()`.
- Sélecteur : `.mois-etiq` + `fondType()` / `catColor()`.

### 1.2 Lignes du mois de hauteurs inégales
- Actuel : `.mois-grille{grid-auto-rows:minmax(54px,auto)}` → mesuré 54 / **76** / 54 / 54 / 54 px. La ligne qui porte des étiquettes grandit, les autres non.
- Proposé : `grid-auto-rows:64px;` + `.mois-case{overflow:hidden}` + `.mois-etiquettes{max-height:44px;overflow:hidden}`.
- Sélecteur : `.mois-grille`, `.mois-case`.

### 1.3 Vue annuelle : le mois d'ouverture est coupé, son nom masqué
- Actuel : à l'ouverture, `scrollY = 1818 = maxScroll` ; le premier mois visible est « Septembre » avec `nomTop = -85 px` (nom sous l'en-tête). On voit une grille de chiffres sans titre.
- Proposé : `.annee-wrap{padding-bottom:50vh}` (zone vide invisible) pour que le mois cible puisse toujours s'aligner sous l'en-tête, et `.annee-mois{scroll-margin-top:calc(var(--entete-h) + 8px)}`.
- Sélecteur : `.annee-wrap`, `.annee-mois` (+ `ouvrirAnnee()`).

### 1.4 Vue annuelle : 12 séparateurs et 12 lignes de lettres
- Actuel : `.annee-mois{border-bottom:1px solid var(--separateur)}` × 12 ; `.annee-lettre` (L M M J V S D) répété dans chaque mois, `9px`, `#8E8E93` = 3,26:1.
- Proposé : retirer le `border-bottom`, espacement `margin-bottom:18px` ; retirer les lettres de chaque mois et les afficher **une seule fois** en tête de la vue annuelle (`11px`, `#6C6C70`, majuscules, `letter-spacing:.6px`), ou les supprimer.
- Sélecteur : `.annee-mois`, `.annee-lettre`, `anneeView()`.

### 1.5 Vue annuelle étirée sur grand écran
- Actuel : à 1024 px, `.annee-wrap` fait 728 px → colonnes de 104 px, chiffres très espacés, rien à voir avec un calendrier.
- Proposé :
  ```css
  @media (min-width:620px){
    .annee-wrap{display:grid;grid-template-columns:1fr 1fr;column-gap:32px;align-items:start}
    .annee-mois{break-inside:avoid}
  }
  ```
  (ou, plus simple : `.annee-wrap{max-width:420px;margin:0 auto}`).
- Sélecteur : `.annee-wrap`.

### 1.6 Noms de mois de l'année : rouge trop clair et trop gros
- Actuel : `.annee-nom` — `17px / 700 / #FF3B30` = **3,55:1** sur blanc (échec AA pour du 17 px).
- Proposé : `font-size:15px; font-weight:600; letter-spacing:0; color:#D70015` (**5,38:1**). Le rouge reste, la hiérarchie se calme.
- Sélecteur : `.annee-nom`.

### 1.7 Récap : le tag « ✓ Au calendrier » passe sur deux lignes
- Actuel : mesuré `height:43px` (2 lignes), `white-space:normal`, largeur 178 px dans une ligne de 86 px.
- Proposé : `.tag{white-space:nowrap}` et `.recap-row .tag{display:inline-block;margin-top:4px}`.
- Sélecteur : `.tag`, `.recap-row`.

### 1.8 Colonne horaire des cartes : plage sur deux lignes, tiret collé
- Actuel : `.c-heure` large de 72 px ; « 8:00 PM–12:30 AM » se casse en « 8:00 PM– » / « 12:30 AM ». `fmtPlage()` produit un tiret sans espaces.
- Proposé : `.c-heure{flex:0 0 84px;font-size:13px;font-variant-numeric:tabular-nums;text-align:right}` et, dans `fmtPlage()`, `" – "` (espaces) entre les deux heures. Si la plage reste trop longue : début sur la ligne 1 (`13px`, `#3A3A3C`), fin sur la ligne 2 (`12px`, `#8E8E93`).
- **Ne pas passer en 24 h** : l'AM/PM est une demande explicite de Patrick (commentaire ligne 1237).
- Sélecteur : `.c-heure` + `fmtPlage()`.

### 1.9 Gris secondaire sous le seuil de lisibilité
- Actuel : `#8E8E93` = **3,26:1** sur blanc, **2,92:1** sur `#F2F2F7`. Utilisé en 13-14 px partout.
- Proposé : nouveau token `--gris-texte:#6C6C70` (**5,23:1** sur blanc, **4,69:1** sur `#F2F2F7`) pour tout texte ≤ 13 px : `.h-date`, `.tyv-heure`, `.recap-row small`, `.cal-tj-label`, `.cal-heure .suffixe`, `.mois-plus`, `.detail-info`, `.sync-note`, `.recap-meta`, `.annee-lettre`. Garder `#8E8E93` pour les textes ≥ 15 px (`.c-lieu`, `.c-heure`).
- Sélecteur : `:root` + liste ci-dessus.

### 1.10 Liens bleus sur carte trop clairs
- Actuel : `.c-lieu-lien` `#007AFF` sur `#F2F2F7` = **3,60:1** (15 px).
- Proposé : `--bleu-texte:#0062CC` (**5,20:1** sur `#F2F2F7`, 5,80:1 sur blanc) pour `.c-lieu-lien`, `.c-source`, `.itin-maps`, `.btn-carte-jour`, `.btn-termine`, `.btn-tout-afficher`. Garder `#007AFF` pour les fonds de bouton (`.btn-sync`) et les icônes.
- Sélecteur : `:root` + liste ci-dessus.

---

## 2. Moyen (P2)

### 2.1 Aucun état pressé sur les éléments tactiles
`.jour`, `.mois-case`, `.annee-mois`, `.recap-row`, `.tyv-row`, `.feuille-row` n'ont pas de `:active` (seuls `.pilule`, `.bb-icone`, `.btn-sync`, `.btn-x` en ont un).
Proposé : `:active{opacity:.55}` et `.annee-mois:active{background:#F2F2F7}`.

### 2.2 Focus clavier incohérent
Aucun `:focus-visible`. Proposé :
```css
button:focus-visible,a:focus-visible{outline:2px solid var(--bleu);outline-offset:2px;border-radius:inherit}
```

### 2.3 Ombre des pilules trop lourde
Actuel : `box-shadow:0 4px 18px rgba(0,0,0,.13)`. Proposé : `0 2px 10px rgba(0,0,0,.10)` + `border:1px solid rgba(0,0,0,.06)`.

### 2.4 Case à cocher et × disproportionnés
Actuel : `.case` 28 px, bordure 2,5 px ; `.btn-x span` 24 px, `#8E8E93` sur `#E9E9EB` = **2,69:1**.
Proposé : `.case` 24 px, bordure 2 px ; `.btn-x span` 24 px, `#6C6C70` sur `#E5E5EA` (4,16:1) ou `#FF3B30` sur `#FFE9E7`.

### 2.5 Barre de couleur des cartes collée aux bords
`.c-barre` (3 px) s'étire sur toute la hauteur de la carte. Proposé : `margin:2px 0;border-radius:2px` pour qu'elle soit en retrait.

### 2.6 Ligne « maintenant » incohérente
Actuel : trait plein sur le 1er jour, pâle/pointillé sur le 2e (`.cal-maintenant.pale{opacity:.18}`). Proposé : un seul trait continu `2px solid var(--rouge)` sur les deux colonnes ; pilule `11:52` à gauche de la première colonne, avec `box-shadow:0 0 0 2px #fff` pour la détacher de la grille.

### 2.7 En-têtes de la vue 2 jours
Actuel : `.cal-entete-jour` 15 px/600 centré (« mar. 8 déc. »). Proposé : deux lignes — jour `11px/600 #6C6C70` majuscules, date `13px/600` ; aujourd'hui en `--rouge-texte`.

### 2.8 Suffixe AM/PM trop petit
`.cal-heure .suffixe` 9 px (sous le minimum Apple de 11 pt). Proposé : 10 px, `#6C6C70` ; `.cal-heure.midi` 11 px `#6C6C70`.

### 2.9 Échelle typographique dispersée
13 tailles : 9, 9,5, 11, 11,5, 12, 12,5, 13, 14, 15, 16, 17, 20, 21.
Proposé : 7 tailles — 11, 12, 13, 15, 17, 20, 22 (voir §4).

### 2.10 Rayons et espacements non alignés
Rayons : 3, 4, 6, 12, 14, 16, 17, 999 → **4, 6, 10, 14, 999**.
Espacements : 1, 2, 3, 5, 6, 9, 10, 11, 12, 13, 14, 18, 22 → **2, 4, 8, 12, 16, 20, 24**.

### 2.11 Chevron de l'en-tête trop épais
`.h-mois svg` : 15×22, `stroke-width:3`. Proposé : 13×20, `stroke-width:2.5`.

---

## 3. Polish (P3)

- `.mois-plus` : 9,5 px → 11 px, `#6C6C70`.
- `.cal-tj-label` : 9 px → 11 px, `#6C6C70`.
- `.detail-titre` : 21 px → 22 px (title2).
- `.tag` : padding `3px 9px` → `3px 8px`.
- `prefers-reduced-motion` : couper `.carte.flash` et les transitions de `.feuille`.
- Mode sombre (optionnel, gros chantier) : `--fond:#000`, `--fond-doux:#1C1C1E`, `--separateur:#38383A`, `--texte:#FFF`, `--gris:#98989D`, `--capsule:#2C2C2E`, et `<meta name="theme-color" media="(prefers-color-scheme: dark)" content="#000000">`.
- `.annee-case` 27 px vs `.jour .numero` / `.mois-case .numero` 34 px : trois diamètres. Assumer 34 px (jour, mois) et 26 px (année), mais garder le même rayon de cercle pour « aujourd'hui ».

---

## 4. Palette recommandée

```css
:root{
  --rouge:#FF3B30;        /* remplissages, pastilles, cercle « aujourd'hui » */
  --rouge-texte:#D70015;  /* texte rouge sur blanc — 5,38:1 */
  --bleu:#007AFF;         /* fonds de bouton, icônes */
  --bleu-texte:#0062CC;   /* liens texte — 5,20:1 sur #F2F2F7 */
  --vert:#34C759;         /* remplissages */
  --vert-texte:#1E7A34;   /* texte vert sur teinte — 4,68:1 */
  --gris:#8E8E93;         /* texte secondaire ≥ 15 px */
  --gris-texte:#6C6C70;   /* texte secondaire ≤ 13 px — 5,23:1 */
  --separateur:#E5E5EA;
  --fond:#FFFFFF;
  --fond-doux:#F2F2F7;
  --texte:#000000;
  --selection:#1C1C1E;
  --capsule:#E5E5EA;      /* remplace #E9E9EB */
}
```

Contrastes mesurés (à conserver en tête) :

| Paire | Ratio | Verdict |
|---|---|---|
| `#8E8E93` / blanc | 3,26 | échec AA |
| `#6C6C70` / blanc | 5,23 | OK |
| `#007AFF` / `#F2F2F7` | 3,60 | échec AA |
| `#0062CC` / `#F2F2F7` | 5,20 | OK |
| `#34C759` / `#DCF5E3` | 1,93 | échec grave |
| `#1E7A34` / `#DCF5E3` | 4,68 | OK |
| `#FF3B30` / blanc | 3,55 | échec AA (texte) |
| `#D70015` / blanc | 5,38 | OK |
| `#C7C7CC` / blanc | 1,68 | décoratif seulement |

---

## 5. Échelle typographique recommandée

| Style Apple | px | poids | Usage dans l'app |
|---|---|---|---|
| caption2 | 11 | 600 | lettres des jours, « toute la journée », `+N` |
| caption1 | 12 | 600 | tags, étiquettes du mois |
| footnote | 13 | 400 / 600 | colonne horaire, barre de date, méta |
| subheadline | 15 | 400 | hôte, lieu, note |
| body | 17 | 400 / 600 | titre de carte, numéros des jours |
| title3 | 20 | 600 / 700 | mois de l'en-tête, titres de feuille |
| title2 | 22 | 700 | titre du détail |

Règle : une seule taille par rôle, jamais de valeur intermédiaire (9,5 / 11,5 / 12,5 / 14 / 16 / 21 disparaissent).

---

## 6. À ne pas changer

- **AM/PM** : format demandé par Patrick (commentaire ligne 1237). Améliorer seulement la typographie et l'alignement.
- **Pilules flottantes** de l'en-tête et de la barre du bas : identité de l'app, garder.
- **Rouge `#FF3B30`** pour « aujourd'hui » : conforme à iOS.
- **Rouge des noms de mois** dans la vue annuelle : conforme à iOS ; corriger seulement la taille et la teinte (`--rouge-texte`).
- **Structure des vues** (jour, calendrier 2 jours, mois, année) : ne pas réorganiser, seulement corriger les valeurs.
