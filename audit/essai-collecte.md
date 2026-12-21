# Essai collecte structuree — 2026-12-21

Fenetre : 2026-12-21 → 2027-01-24. data.json actuel : 999 evenements. Duree de l'essai : 0.1 s.

| Source | Pages lues | Evenements | Jours-evenement | Jours deja couverts | Jours nouveaux | Evenements entierement nouveaux | Debut | Fin | Lieu | Prix | Note | Image |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Ville de Montreal | 1 | 467 | 2 179 | 42 | 2 137 | 425 | 0 % | 0 % | 100 % | 99 % | 100 % | 0 % |
| eventcalendarmtl.com | 1 | 12 | 73 | 18 | 55 | 6 | 0 % | 0 % | 100 % | 0 % | 0 % | 0 % |

## Corrections possibles d'evenements deja presents

- **Ville de Montreal** : prix a completer dans data.json (7).

## Nouveaux evenements par jour (moyenne)

- **Ville de Montreal** : 61.1 nouveaux par jour en moyenne (47 → 96).
- **eventcalendarmtl.com** : 2.8 nouveaux par jour en moyenne (1 → 9).

## Profil des nouveaux evenements

- **Ville de Montreal** : Exposition (1426), Club de lecture et littérature (176), Informatique (104), Jeux (65), Sport et plein air (59), Art et artisanat (56), Cinéma (48), Heure du conte (45) ; 338 nouveaux evenements sur une seule journee, 87 sur plusieurs jours.
- **eventcalendarmtl.com** : Spectacle (55) ; 0 nouveaux evenements sur une seule journee, 6 sur plusieurs jours.

## Exemples de nouveaux evenements

### Ville de Montreal

- 2026-12-21 → 2027-01-24 (35 jours) — Dans l’œil du lièvre - Christine Sioui Wawanoloath (heure non listee) — Mercier–Hochelaga-Maisonneuve, Montréal
- 2026-12-21 → 2027-01-24 (35 jours) — Ko tè a tounen istwa (Là où la terre se fait récit) | Richarson Dorvil (heure non listee) — Montréal-Nord, Montréal
- 2026-12-21 → 2027-01-24 (35 jours) — Les deux côtés de la médaille : 50 ans des jeux olympiques à Hochelaga-Maisonneuve (heure non listee) — Mercier–Hochelaga-Maisonneuve, Montréal
- 2026-12-21 → 2027-01-24 (35 jours) — Vestiges du passé (heure non listee) — Verdun, Montréal
- 2026-12-21 → 2027-01-24 (35 jours) — La grâce des floraisons - Joannie Lafrenière (heure non listee) — Villeray–Saint-Michel–Parc-Extension, Montréal
- 2026-12-21 → 2027-01-24 (35 jours) — Regarde! 2026-2027 (heure non listee) — Rue Ontario Est, entre les rues Saint-Hubert et Lespérance, Montréal
- 2026-12-21 → 2027-01-10 (21 jours) — The Other Side - Masako Miyazaki (heure non listee) — Saint-Laurent, Montréal
- 2026-12-21 → 2027-01-24 (35 jours) — Quartier fleuri - Association des artistes de Saint-Laurent (heure non listee) — Saint-Laurent, Montréal

### eventcalendarmtl.com

- 2026-12-24 → 2027-01-02 (13 jours) — 2026 revue et corrigée (heure non listee) — Rideau Vert, Montréal
- 2027-01-11 → 2027-01-15 (5 jours) — About cruising : Lignes de désir (heure non listee) — La Chapelle, Montréal
- 2027-01-14 → 2027-01-24 (12 jours) — Un tramway nommé Désir (heure non listee) — Duceppe, Montréal
- 2027-01-15 → 2027-01-16 (2 jours) — FANTASMES (heure non listee) — Aux Écuries, Montréal
- 2027-01-19 → 2027-01-24 (6 jours) — L’Académie Eurêka (heure non listee) — La Licorne, Montréal
- 2027-01-21 → 2027-01-24 (6 jours) — Madeleine (heure non listee) — Théâtre d'Aujourd'hui, Montréal
- 2027-01-19 → 2027-01-24 (6 jours) — Medea Luz (heure non listee) — Denise-Pelletier, Montréal
- 2027-01-21 → 2027-01-24 (6 jours) — Bashir Lazhar (heure non listee) — TNM, Montréal

## Limites observees

- **eventsmontreal.ca** : source non lue par defaut. Le site refuse la lecture automatique au-dela de quelques centaines de pages (HTTP 403, acces suspendu environ une heure). Ses pages donnent pourtant l'heure de debut et de fin, le lieu, le prix et la categorie. Essai du 2026-12-21 avant le blocage : 33 pages de date ont liste 1 541 evenements uniques (142 par jour en moyenne) ; sur un echantillon de 40 pages d'evenement, 28 donnaient l'heure de debut, 9 l'heure de fin, 36 le lieu et 10 le prix. Les series n'ont pas d'heure par journee.
- **Ville de Montreal** : le jeu de donnees ne contient aucune heure (dates de debut et de fin seulement), beaucoup d'expositions et d'activites de bibliotheque recurrentes, et la plupart des evenements n'ont pas d'adresse (arrondissement seulement, avec latitude et longitude).
- **eventcalendarmtl.com** : spectacles de theatre seulement, sans heure, sans prix ni description, avec des series de plusieurs jours.

