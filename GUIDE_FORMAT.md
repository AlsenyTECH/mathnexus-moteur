# Guide d'écriture du format (pour les projets « Cours · … »)

Une page pour écrire un parcours que le moteur sait construire (site public, paquet de la plateforme, PDF).
Le contenu s'écrit en Python dans le dépôt du parcours ; on ne touche jamais au moteur. Si une rédaction a
besoin de quelque chose que ce format n'offre pas, ouvrir une issue courte sur `mathnexus-moteur`, étiquette
`demande-contenu`.

## Les fichiers d'un parcours

```
parcours.toml            identité et réglages (titre, slug, matiere, cycle, theme, niveau, couverture…)
contenu/registre.py      les parties et les étapes (clés, titres, durées, statuts, accès)
contenu/partie1.py …     le cours : CORPS["<clé d'étape>"] = etape(…)
cles.lock                clés déjà publiées (écrit par `moteur verifier --maj-cles`, jamais à la main)
videos/                  vidéos courtes du site public (plus tard sur Bunny Stream)
```

## Une étape dans le registre

```python
from moteur.registre import Etape as E, Partie

PARTIES = [
    Partie(1, "Forme algébrique", "Écrire et calculer avec z = a + ib.", [
        E("nc-carte", "La carte d'un exercice de bac", 15, "Repérer ce qu'on attend.",
          statut="publie", acces="public"),
        E("nc-calcul", "Calculer", 25, "Additionner, multiplier, conjuguer.", ["nc-carte"]),
    ]),
]
```

`E(clé, titre, minutes, objectif, prérequis…, statut=, acces=)`. **Statuts** : `brouillon` (par défaut) →
`verifie` → `publie`. Seul le cours des étapes publiées sort ; vérifié ou publié sans cours est refusé.
**Accès** : `public`, `inscrit` (par défaut), `premium`.

## Les règles des clés

- minuscules, chiffres et tirets, 60 caractères au plus (`nc-forme-exp`) ;
- **une clé publiée ne change jamais** : la progression des élèves et leurs tentatives y sont accrochées.
  `cles.lock` le garantit : renommer une clé publiée fait échouer la construction ;
- les évaluations prennent la clé `<clé d'étape>-entree` ou `-sortie` : ne pas déplacer un QCM d'une étape à
  une autre une fois publiée.

## Le cours d'une étape : les quatre temps

```python
from moteur.blocs import etape, qcm, retenir, methode, exercice, video, a_retenir

CORPS["nc-calcul"] = etape(
    qcm("entree", [(r"\(i^2\) vaut :", [r"\(1\)", r"\(-1\)"], 1, "Par définition.")]),  # test d'entrée
    video("nc-calcul.mp4", "Multiplier deux complexes", "4 min") + r"<p>On développe \((a+ib)(c+id)\)…</p>",  # 1. Comprendre
    retenir("Propriété", r"<p>\(\overline{zz'} = \bar z\,\bar{z'}\)</p>"),          # 2. Démontrer
    methode("Calculer un quotient", ["Multiplier par le conjugué.", "Développer."]),  # 3. Calculer / Pratiquer…
    exercice(1, "★", "<p>Énoncé</p>", "<p>Indice</p>", "<p>Correction</p>"),         # 4. S'exercer
    qcm("sortie", [("Le conjugué de 2 + 3i :", ["2 − 3i", "−2 + 3i"], 0, "On change le signe de la partie imaginaire.")]),
    a_retenir(["Multiplier par le conjugué pour diviser."]),
)
```

Le nom des quatre temps se règle dans `[gabarit]` de `parcours.toml` (le 3ᵉ change selon la discipline :
Implémenter, Calculer, Pratiquer, Appliquer, Construire).

## Les briques

| Brique | Pour |
| --- | --- |
| `retenir(label, corps)`, `a_retenir([lignes])` | définition, propriété ; l'essentiel en fin d'étape |
| `preuve(label, énoncé, idée, étapes, complète)`, `demo(corps)` | démonstration |
| `methode(titre, [étapes])` | méthode en étapes numérotées |
| `exercice(n, niveau, énoncé, indice, correction)`, `exo(…)`, `a_toi(énoncé, solution)` | exercices corrigés |
| `qcm("entree" \| "sortie", [(énoncé, [choix], indice_bonne, explication)])` | test d'entrée ou de sortie : sur la plateforme, une **évaluation** (réponses gardées par le serveur jusqu'à la fin) |
| `examen(corps)`, `prof(corps)`, `master(corps)` | à l'examen ; le conseil du prof ; ouverture master |
| `tableau(entêtes, lignes)`, `code(src, lang)` | tableau ; code affiché |
| `video(fichier, légende, durée)`, `video_attente(sujet)` | vidéo courte ; vidéo à venir |
| `atelier`, `sage_atelier`, `animateur`, `mesure` | interactifs (informatique) : version statique sur la plateforme pour l'instant |

Formules en TeX entre `\( … \)` ou `\[ … \]` (chaînes `r"…"`). HTML simple seulement : **jamais** de
`<script>`, `<style>`, `<form>`, `on…=`, `javascript:` (la plateforme refuse le paquet).

## Catalogue (format 3)

Dans `[parcours]` de `parcours.toml` : `theme` (obligatoire pour la plateforme, ex. « Analyse »), `niveau`
(« Terminale »), `couverture_symbole` (24 caractères au plus, ex. « z = a + ib ») et `couverture_couleur`
(`#rrggbb` assez foncée : le symbole est écrit en blanc, contraste ≥ 4,5:1).

## Vérifier avant de proposer

```
moteur verifier                 clés, statuts, liens, vidéos (sans construire)
moteur construire --brouillons  aperçu du site avec les brouillons
moteur paquet                   le paquet, contrôlé par la copie exacte du contrôle de la plateforme
```

## Format 4 : exercices suivis, graphiques, constructions (moteur v0.7.0)

Dans le texte d'une étape (`contenu/etapes/<clé>.html`), on pose un emplacement ; les données vont dans un fichier
JSON à côté. Le moteur les recopie dans le paquet, et le contrôle de la plateforme les valide.

| Dans le texte de l'étape | Fichier à écrire |
| --- | --- |
| `<div data-composant="exercice" data-cle="ex-domaine-1"></div>` | `contenu/exercices/ex-domaine-1.json` |
| `<div data-composant="graphique" data-cle="courbe-f"></div>` | `contenu/graphiques/courbe-f.json` |
| `<div data-composant="construction" data-cle="mediatrice"></div>` | `contenu/constructions/mediatrice.json` |

- Un exercice peut montrer une figure sans emplacement : champ `figure` (ou `reponse.construction`).
- Les savoir-faire du parcours : `contenu/savoir_faire.json`, une liste `[{"cle": "…", "titre": "…"}]`. Chaque
  exercice cite le sien (`"savoir_faire": "cle"`).
- Une étape de rattrapage : `contenu/rattrapages.json`, `{"clé de l'étape": "clé de l'évaluation"}`.
- Les clés (exercices, figures) sont uniques dans tout le parcours et ne changent plus une fois publiées.

Exercice (un seul choix juste ; chaque mauvais choix dit l'erreur qu'il révèle) :

```json
{"titre": "Une racine au numérateur", "niveau": 1, "savoir_faire": "domaine-racine",
 "enonce": "<p>Quel est le domaine de \\(f(x)=\\dfrac{\\sqrt{x^2-4}}{x-3}\\) ?</p>",
 "indices": ["<p>Deux conditions doivent être vraies en même temps.</p>"],
 "reponse": {"type": "choix", "choix": [
   {"texte": "\\(]-\\infty;-2]\\cup[2;3[\\,\\cup\\,]3;+\\infty[\\)", "juste": true},
   {"texte": "\\(]-\\infty;-2]\\cup[2;+\\infty[\\)", "retour": "<p>Tu as oublié le dénominateur.</p>"}]},
 "correction": "<p>…la rédaction attendue sur la copie…</p>"}
```

Autres réponses : `{"type": "nombre", "valeur": 2.5, "tolerance": 0.001, "unite": "cm"}`,
`{"type": "redaction", "bareme": [{"intitule": "La condition est écrite", "points": 0.5}]}`,
`{"type": "construction", "construction": "mediatrice"}`. `niveau` : 1 application, 2 entraînement, 3 type examen.
`source` : par exemple « Bac S2 2025, problème, B.1 ».

Graphique (formules avec `+ - * / ^`, `sqrt ln exp sin cos tan abs`, `pi`, `e` ; toujours `2*x`, jamais `2x`) :

```json
{"titre": "Où f existe-t-elle ?", "fenetre": [-7, 9, -6, 8],
 "curseurs": [{"nom": "t", "min": -6.5, "max": 8.5, "pas": 0.05, "init": 4.5, "etiquette": "x"}],
 "courbes": [{"expr": "sqrt(x^2-4)/(x-3)", "couleur": "bleu"}],
 "droites": [{"x": 3, "couleur": "rouge", "pointille": true, "etiquette": "x = 3"}],
 "zones": [{"de": -2, "a": 2, "sorte": "interdit"}],
 "points": [{"x": "t", "y": "sqrt(t^2-4)/(t-3)", "couleur": "rouge"}],
 "lectures": [{"etiquette": "f(x)", "expr": "sqrt(t^2-4)/(t-3)"}]}
```

Tous les champs : `mathnexus-plateforme/backend/contenus/FORMAT_PAQUET.md`, section « Format 4 ».

## Format 5 : l'atelier Python (moteur v0.8.0)

Un exercice de plus : l'élève écrit un programme Python dans la leçon, l'exécute et le teste. Même emplacement et mêmes
champs que les autres exercices ; seule la réponse change. Le programme corrigé s'écrit dans `correction`.

```json
{"type": "programme", "depart": "n = int(input(\"Combien ? \"))\n# À toi\n", "entrees": [3, 12, 8, 16],
 "cas": [{"nom": "3 notes", "entrees": [3, 12, 8, 16], "nombres": [12], "attendu": "12.0"},
         {"nom": "La fonction", "appel": "moyenne([10, 20])", "vaut": "15", "attendu": "15.0"}],
 "exige": ["for"], "interdit": ["sum"]}
```

Un essai contrôle l'affichage (`nombres`, `contient`, `affiche`) ou l'appel d'une fonction (`vaut`, `verif`, `leve`). Pour vérifier un
corrigé avant l'envoi, utiliser le même banc d'essai que l'application : `moteur/partages/banc.py`,
`rapport(code, cas, exige, interdit, entrees)`. Tous les champs : `FORMAT_PAQUET.md`, section « Format 5 ».
Le site public et le PDF ne montrent pas ces ateliers.
