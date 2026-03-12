# Elections Municipales 2026 — Documentation des données

## Vue d'ensemble

Ce jeu de données regroupe l'ensemble des candidatures aux élections municipales françaises de 2026 (1er tour, 15 mars 2026), enrichi avec :
- Le texte des professions de foi des candidats
- L'identification des maires sortants qui se représentent
- La nuance politique des élus de 2020

### Chiffres clés

| | |
|---|---|
| **Têtes de liste** | 49 908 |
| **Communes couvertes** | 34 836 |
| **Départements** | 103 |
| **Nuances politiques 2026** | 25 |
| **Maires sortants qui se représentent** | 22 319 (44.7%) |
| **Sortants avec nuance 2020 connue** | 5 855 |
| **Professions de foi (texte)** | 2 352 |

### Sources

| Donnée | Source | Licence |
|---|---|---|
| Candidatures 2026, nuances politiques | [data.gouv.fr](https://www.data.gouv.fr/datasets/elections-municipales-2026-listes-candidates-au-premier-tour) — Ministère de l'Intérieur | Licence Ouverte v2.0 |
| Professions de foi (PDFs) | [programme-candidats.interieur.gouv.fr](https://programme-candidats.interieur.gouv.fr/elections-municipales-2026/) | Données publiques |
| Maires actuels | [Répertoire National des Élus](https://www.data.gouv.fr/datasets/repertoire-national-des-elus-1) — Ministère de l'Intérieur | Licence Ouverte v2.0 |
| Résultats municipales 2020 | [data.gouv.fr](https://www.data.gouv.fr/fr/datasets/elections-municipales-2020-resultats/) — Ministère de l'Intérieur | Licence Ouverte v2.0 |

---

## Les fichiers

### 1. `export_candidats.csv` (5.1 Mo) — Le fichier principal

**49 908 lignes** — une ligne par tête de liste, pour toutes les communes de France.

C'est le fichier à ouvrir en premier. Il s'ouvre dans Excel, Google Sheets, ou tout tableur.

#### Colonnes

| Colonne | Description | Exemple |
|---|---|---|
| `code_insee` | Code INSEE de la commune (identifiant unique) | 92033 |
| `nom_ville` | Nom de la commune | Garches |
| `departement` | Nom du département | Hauts-de-Seine |
| `code_departement` | Code du département | 92 |
| `prenom` | Prénom de la tête de liste | Agnès |
| `nom` | Nom de famille de la tête de liste | DUMONT |
| `genre` | Homme ou Femme | Femme |
| `code_nuance` | Code de la nuance politique 2026 (voir référentiel) | LDVD |
| `nuance_politique` | Libellé de la nuance politique 2026 | Liste divers droite |
| `nom_liste` | Nom complet de la liste | Retrouvons Garches ! |
| `num_panneau` | Numéro d'ordre sur les panneaux d'affichage | 1 |
| `is_sortant` | Le candidat est-il le maire sortant ? | true / false |
| `nuance_sortant_2020` | Nuance politique du maire élu en 2020 dans cette commune | LNC, LDVD, LSOC... |
| `has_profession_de_foi` | La profession de foi est-elle disponible en texte ? | true / false |
| `longueur_profession_de_foi` | Nombre de caractères du texte (0 si indisponible) | 4300 |

#### Points d'attention

- **Les petites communes n'ont pas de nuance politique 2026.** La nuance est attribuée par la préfecture uniquement dans les communes de plus de 3 500 habitants. Sur 49 908 têtes de liste, 40 913 n'ont pas de nuance (cellules vides). Cela concerne les communes rurales.
- **La colonne `is_sortant`** identifie les maires actuels qui se représentent en 2026. Le matching se fait par nom de famille et code commune. Quelques faux positifs sont possibles en cas d'homonymes.
- **La colonne `nuance_sortant_2020`** indique la nuance politique sous laquelle le maire de la commune a été élu en 2020. Elle n'est disponible que pour les communes de plus de 1 000 habitants. Elle est renseignée pour le candidat sortant, ce qui permet de voir les évolutions de nuance entre 2020 et 2026.
- **Les professions de foi ne sont disponibles que pour les communes de plus de 2 500 habitants** où la commission de propagande a autorisé le dépôt numérique.

---

### 2. `export_professions_de_foi.csv` (10.5 Mo) — Les programmes électoraux

**2 352 lignes** — uniquement les candidats dont la profession de foi est disponible en texte.

#### Colonnes

Mêmes colonnes que le fichier principal, plus :

| Colonne | Description |
|---|---|
| `profession_de_foi` | Texte intégral de la profession de foi (programme électoral) |

#### Points d'attention

- Les cellules de texte peuvent être très longues (jusqu'à 35 000 caractères). Dans Excel, élargir la colonne ou utiliser le retour à la ligne automatique.
- Certains textes proviennent d'OCR (reconnaissance de caractères sur des scans) et peuvent contenir de légères erreurs.
- Le texte est nettoyé (pas de retours à la ligne, pas de caractères spéciaux problématiques).

---

## Référentiel des nuances politiques 2026

| Code | Nuance | Nb de listes |
|---|---|---|
| LDVD | Liste divers droite | 2 201 |
| LDVG | Liste divers gauche | 1 838 |
| LDIV | Liste Divers | 1 464 |
| LDVC | Liste divers centre | 1 211 |
| LUG | Liste d'union à gauche | 476 |
| LRN | Liste du Rassemblement National | 425 |
| LEXG | Liste d'extrême-gauche | 371 |
| LFI | Liste de La France insoumise | 241 |
| LLR | Liste des Républicains | 150 |
| LSOC | Liste du Parti socialiste | 85 |
| LEXD | Liste d'extrême droite | 85 |
| LREG | Liste régionaliste | 79 |
| LUXD | Liste d'union à l'extrême-droite | 68 |
| LUC | Liste d'union au centre | 58 |
| LUD | Liste d'union à droite | 48 |
| LECO | Liste écologiste | 42 |
| LCOM | Liste du Parti communiste français | 42 |
| LVEC | Liste Les Ecologistes | 31 |
| LUDI | Liste de l'Union des Démocrates et des Indépendants | 21 |
| LUDR | Liste d'union des droites pour la République | 20 |
| LREC | Liste Reconquête ! | 18 |
| LHOR | Liste Horizons | 7 |
| LDSV | Liste de droite souverainiste | 5 |
| LMDM | Liste Mouvement démocrate (MoDem) | 5 |
| LREN | Liste Renaissance | 4 |

---

## Comment exploiter les données

### Dans Google Sheets

1. Ouvrir Google Sheets
2. Fichier > Importer > Télécharger `export_candidats.csv`
3. Choisir "Virgule" comme séparateur

#### Idées de tableaux croisés dynamiques

- **Nombre de listes par nuance politique et par département** : lignes = `departement`, colonnes = `nuance_politique`, valeur = COUNTA
- **Taux de femmes têtes de liste par département** : filtrer `genre = Femme`, comparer au total
- **Communes les plus disputées** : compter le nombre de lignes par `nom_ville`
- **Taux de maires sortants par nuance** : filtrer `is_sortant = true`, grouper par `nuance_politique`
- **Migrations politiques 2020 → 2026** : comparer `nuance_sortant_2020` et `code_nuance` pour les sortants

### Dans Excel

1. Ouvrir le fichier CSV (ou Données > À partir d'un fichier texte/CSV)
2. Vérifier que l'encodage est UTF-8 pour les accents
3. Convertir en Tableau (Ctrl+T) pour activer les filtres

#### Formules utiles

```
=NB.SI(G:G;"Femme")                          → Nombre de femmes têtes de liste
=NB.SI(I:I;"Liste du Rassemblement National") → Nombre de listes RN
=NB.SI(B:B;"Bordeaux")                        → Nombre de listes à Bordeaux
=NB.SI(L:L;VRAI)                              → Nombre de maires sortants
=NB.SI.ENS(L:L;VRAI;M:M;"LNC")               → Sortants élus sans étiquette en 2020
```

### Analyses possibles

| Analyse | Comment |
|---|---|
| Cartographie des nuances par département | Tableau croisé `code_departement` × `code_nuance` |
| Parité hommes/femmes | Filtrer par `genre`, grouper par `nuance_politique` |
| Communes sans opposition | Filtrer les communes avec une seule ligne |
| Implantation du RN | Filtrer `code_nuance = LRN`, lister les communes |
| Maires sortants qui changent de nuance | Filtrer `is_sortant = true`, comparer `nuance_sortant_2020` et `code_nuance` |
| Communes où le sortant ne se représente pas | Aucune ligne avec `is_sortant = true` pour ce `code_insee` |
| Thèmes des professions de foi | Recherche de mots-clés dans `profession_de_foi` (fichier 2) |
| Comparer programmes gauche/droite | Filtrer par nuance dans le fichier 2, comparer les textes |
| Renouvellement politique | Compter les communes où `is_sortant = false` pour toutes les lignes |

---

## Limites des données

1. **Pas toutes les communes ont une nuance politique 2026** — seules les communes > 3 500 habitants en ont une (9 000 têtes de liste sur 49 908).
2. **La nuance 2020 n'est disponible que pour les communes > 1 000 habitants** — les résultats 2020 des plus petites communes ne sont pas dans le fichier source.
3. **Le matching "sortant" se fait par nom de famille** — des homonymes peuvent créer de rares faux positifs. Le prénom n'est pas utilisé car les formats diffèrent entre les sources.
4. **Professions de foi limitées aux communes > 2 500 habitants** — et seulement si le candidat a déposé une version numérique.
5. **Certains textes issus d'OCR** — quelques erreurs de reconnaissance possibles.
6. **Données au 6 mars 2026** — les candidatures peuvent évoluer jusqu'au jour du scrutin.
7. **Ce fichier ne contient que les têtes de liste**, pas l'ensemble des candidats de chaque liste.
