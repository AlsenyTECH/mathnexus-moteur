# CLAUDE.md — mathnexus-moteur

À lire au début de chaque conversation. À mettre à jour à la fin de chaque session (« État » et « Journal »).

## But

Chantier 1 du skill projet-dev : un seul format et un seul générateur pour tous les parcours MathNexus,
avec trois sorties : site statique, **paquet pour la plateforme**, PDF.

- **Seule référence de conception** (depuis le 03/12/2026) : document « Dev-app — organisation et travail restant
  (MathNexus) », dans le projet Claude *dev-app* (lots 3, 4, 7 et 8 pour le moteur). Les anciens documents de
  conception ont été supprimés volontairement : ne pas les citer ni les recréer. Les décisions déjà prises restent
  dans ce fichier (« Décisions », « Paquet plateforme »).
- Modèle de départ : `AlsenyTECH/parcours-complexite` (registre + briques + `build.py`).
- **Contrat de format** : `mathnexus-plateforme/backend/contenus/FORMAT_PAQUET.md` et `paquet.py` font autorité.
  Le moteur produit le format 3 (lot 3, v0.4.0) et contrôle chaque paquet avec `lire_paquet`, reprise de la
  plateforme (commit `f9cc081`). Les composants partagés sont copiés dans `moteur/partages/` (empreintes dans
  `contrat.PARTAGES`, vérifiées par la tâche `contrat`).
  Toute évolution du format commence dans la plateforme.

Alseny construit pour apprendre : il lance lui-même le code et les tests. Expliquer chaque choix.

## Décisions

- Dépôt moteur partagé, installé par pip à une version épinglée (`@vX.Y.Z`) dans chaque dépôt de parcours.
- PDF en LaTeX au style maison (`mathnexus.sty`).
- Vidéos sur Bunny Stream pour tout (site public et plateforme), plus dans Git.
- Sites publiés par une action GitHub ; plus de `docs/` généré dans Git ; archive hors ligne jointe à chaque version.

## Stack

- Python ≥ 3.11, **aucune dépendance à l'exécution** (bibliothèque standard : argparse, html.parser, zipfile, json).
- pytest pour les tests ; CI GitHub Actions sur Linux et **Windows** (Alseny travaille sous Windows), Python 3.11 et 3.13,
  avec une installation « comme un dépôt de parcours » (Linux).
- Paquet configuré dans `pyproject.toml` (setuptools) ; version lue dans `moteur/__init__.py` (seule source).

## Commandes

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
python -m pytest
moteur --help            # ou : python -m moteur --help
moteur verifier --dossier tests/exemple                        # tous les contrôles, sans construire
moteur construire --dossier tests/exemple --sortie /tmp/site   # le parcours d'exemple
moteur construire --brouillons                                 # aperçu avec le cours non publié (_apercu/)
moteur comparer ANCIEN NOUVEAU                                 # deux sites, octet par octet
moteur verifier --maj-cles                                     # ajoute les clés publiées à cles.lock
moteur paquet --dossier tests/exemple --sortie /tmp/p.zip      # le paquet plateforme (format 1)
python -m moteur.contrat                                       # controle.py = paquet.py de la plateforme ?
```

Sous Windows (invite de commandes) : `py -m venv .venv`, puis `.venv\Scripts\activate`.

Publier une version : changer `__version__`, committer, `git tag -a vX.Y.Z -m "…" && git push origin vX.Y.Z`.
**Les étiquettes sont posées par Alseny** : les sessions Claude ne peuvent pas pousser d'étiquette (refus 403 du proxy).

## Organisation

```
moteur/
  cli.py           la commande `moteur` : construire, comparer (M1), verifier (M2), paquet (M3) , importer (lot 4), envoyer (lot 7), pdf (lot 8)
  registre.py      Parcours > Parties > Étapes, index, numérotation, prérequis (M1) ; statuts (M2) ; acces (M3)
  blocs.py         les briques renvoient des objets (dataclasses figées), + → Suite, parcourir()  (M1)
  reglages.py      parcours.toml (tomllib), clés inconnues refusées (M1) ; slug, matiere, cycle, [site] url (M3)
  chargement.py    registre, cours (CORPS), pages propres ; refuse registre et statuts incohérents
  cles.py          cles.lock : lire, écrire, controler, mettre_a_jour (ajoute seulement)   (M2)
  verifier.py      contrôles partagés par verifier et construire : cles.lock, vidéos, liens ;
                   avertissements (prérequis non publié, vidéo manquante d'un brouillon)    (M2)
  comparer.py      deux sites octet par octet                                      (M1)
  sorties/site.py  une fonction de rendu par classe de bloc, pages, assets (M1) ; cours des seules
                   étapes publiées, aperçu --brouillons (M2)
  modele/          style commun, site.js, outils.js, atelier(-worker).js, mesure.js, vendor/
                   (MathJax, polices, Pyodide) : installé avec le paquet (package-data)   (M1)
  controle.py      COPIE EXACTE de mathnexus-plateforme/backend/contenus/paquet.py : ne jamais la modifier ici (M3)
  contrat.py       empreinte et commit de cette copie ; `python -m moteur.contrat` la compare à la plateforme (M3)
  sorties/fragment.py  rendu sans script d'une étape (composants statiques, vidéos et liens vers [site] url,
                   macros TeX développées)                                         (M3)
  sorties/paquet.py    manifeste, ZIP reproductible, passage obligatoire dans lire_paquet, `moteur paquet` (M3)
  sorties/latex.py     PDF                                                         (M5)
composants/        un module JS par composant interactif                          (M4)
modele/latex/      mathnexus.sty (le style des PDF)                               (lot 8)
tests/
  ancien/          copie figée des briques de Complexité : oracle des tests de rendu (ne pas modifier)
  exemple/         parcours d'exemple complet (parcours.toml commenté, cles.lock), construit par les tests et la CI
```

Les JS du modèle portent deux marqueurs remplacés à la copie : `__PREFIXE__` (réglage `prefixe_stockage` :
tous les sites partagent l'origine alsenytech.github.io) et `'__ACCUEIL_VIDE__'` (réglage `message_accueil_vide`).
`.gitattributes` interdit toute conversion de fin de ligne dans `moteur/modele/` (sites identiques à l'octet).

## Conventions

- Code, noms, messages et tests en **français**.
- Pas de dépendance ajoutée sans en parler : chaque dépendance s'installe dans tous les dépôts de parcours.
- Chaque étape livre une preuve testable (voir le plan) ; les tests passent avant de pousser.
- Paquets reproductibles : même contenu → même archive (dates et ordre des fichiers ZIP fixés).
- Les clés d'étapes publiées ne changent jamais (`cles.lock`, à partir de M2).
- `moteur/controle.py` ne se modifie pas : si la plateforme change `paquet.py`, la tâche CI « contrat » échoue ;
  relire le changement, recopier le fichier, mettre à jour `EMPREINTE` et `COMMIT` dans `contrat.py`, adapter le moteur.

## Statuts et clés publiées (M2)

- `E(…, statut="brouillon" | "verifie" | "publie")`, brouillon par défaut, donné par son nom. Seul le cours des
  étapes publiées sort ; les autres affichent leur fiche. Vérifié ou publié sans cours : refusé.
- `Etape.publiee` décide de ce qui sort ; `Etape.redigee` veut dire « cours écrit ». `site.montre_cours(e)` :
  publiée, ou rédigée dans l'aperçu (`--brouillons`, bandeau réutilisant `.a-venir` : style commun inchangé).
- `cles.lock` (texte, une clé par ligne, triées, fins de ligne Unix) : la construction refuse une clé absente du
  registre, une étape publiée absente de la liste, des publiées sans fichier, une clé hors du format plateforme.
  Seul `moteur verifier --maj-cles` l'écrit (ajoute seulement). Dépublier est permis.
- `moteur construire` rend les pages en mémoire, lance `verifier.controler`, lève la première erreur avant
  d'écrire quoi que ce soit.

## Paquet plateforme (M3)

Décisions du 27/11/2026 (QCM) :
- **seules les étapes publiées** sortent ; une partie sans étape publiée est omise ; aucune publiée → refus ;
- **identité** dans `[parcours]` : `slug`, `matiere`, `cycle` (facultatifs pour le site, exigés par `moteur paquet`) ;
  titre plateforme = `titre_long`, description = `description` ; clé de partie = `<nom de partie>-<num>` (`module-3`),
  titre de partie = « Module 3 · titre » ;
- **accès** dans le registre : `E(…, acces="public" | "inscrit" | "premium")`, `inscrit` par défaut ; **durée** = `minutes` ;
- **contrat** : `controle.py` copie octet pour octet (`.gitattributes` : `-text`), test d'empreinte, tâche CI `contrat` ;
- **ZIP stocké** (sans compression), entrées datées du 1980-01-01, `manifeste.json` puis le reste trié, système Unix,
  droits 644 : mêmes octets sous Windows et Linux (test à empreinte figée `test_archive_type_meme_octets_sur_toute_machine`) ;
- **vidéos et liens relatifs** → site public (`[site] url`) ; sans `url`, refus ; macros TeX développées (KaTeX côté plateforme) ;
- composants statiques : quatre temps en sections `<h3>`, QCM avec réponse dans `<details>` (pas de `data-bonne`),
  atelier (consigne, code de départ, corrigé ; tests cachés absents), animateur (entrées d'exemple), mesure (consigne),
  tous avec `data-composant` et la mention « Version statique » — interactifs en M4.

`moteur paquet` lance d'abord les contrôles du site (`verifier.controler`), puis rend les fragments, écrit le ZIP en mémoire,
le passe dans `lire_paquet` et n'écrit le fichier que s'il est accepté (`_paquet/<slug>.zip`, ignoré par Git).

## État (au 03/12/2026 : v0.3.0, fin de M3)

- [x] **M0** : squelette (pyproject, commande `moteur` avec `--version` et l'aide, sous-commandes qui annoncent
      leur étape, tests, CI, README, licence MIT). Version `0.0.1`, pas encore d'étiquette.
- [x] **M1** (v0.1.0) : registre, blocs objets, sortie site, modèle commun, `moteur construire` et `moteur comparer`.
      Complexité construit avec le moteur ; site identique à l'ancien `build.py` (43 fichiers, 25 296 175 octets),
      vérifié par `moteur comparer` et `diff -r`. 102 tests (Linux et Windows).
- [x] **M2** (v0.2.0, `ea5fd39`) : statuts, sortie site des seules étapes publiées, aperçu `--brouillons`,
      `cles.lock`, `moteur verifier` (+ `--maj-cles`). Preuve : `test_renommer_une_cle_publiee_fait_echouer_la_construction`
      (158 tests, Linux et Windows) ; Complexité épinglé à v0.2.0 avec ses 3 étapes publiées : site identique à celui de
      v0.1.1 (PR parcours-complexite#3, actions vertes ; à fusionner après #2).
- [x] **M3** (v0.3.0, `35ba059`) : `moteur paquet`, `controle.py` + contrat, rendu fragment, accès et identité.
      Preuves : `test_chaque_paquet_passe_lire_paquet`, `test_paquet_refuse_fait_echouer_la_construction`,
      `test_deux_constructions_meme_empreinte` (243 tests, Linux et Windows, tâche `contrat` verte). Complexité épinglé
      à v0.3.0 (PR parcours-complexite#4) : site identique à celui de v0.2.0 ; paquet de 83 166 octets, empreinte
      `b65da349…05391` **identique sous Windows et sous Linux** ; importé par Alseny avec `importer_paquet` dans sa
      plateforme locale (Windows, SQLite) → « complexite-algorithmes v1 (Brouillon) : 3 étapes » ; réimport refusé
      (« identique à la version 1 »).
- [x] **Lot 3 = M4-b** (v0.4.0, 06/12/2026) : `controle.py` = `paquet.py` au format 3 (commit plateforme `f9cc081`),
      `[parcours] theme` (exigé par `moteur paquet`), `niveau`, `couverture_symbole`, `couverture_couleur` ; chaque
      `qcm` sort en évaluation au format 2 (`evaluations/<étape>-<rôle>.json`, emplacement
      `data-composant="evaluation"` dans le fragment, plus aucune réponse dans le HTML), dans l'ordre de la page ;
      `moteur/partages/` (evaluation.js/.css) et contrôle de leurs empreintes ; `GUIDE_FORMAT.md` (une page pour les
      projets de contenu). Étiquette `v0.4.0` à poser par Alseny après la fusion.
- [x] **Lot 4 + lot 7 (moteur)** (v0.5.0, 07/12/2026) : `moteur importer` (`moteur/importer.py`) migre un paquet
      de la plateforme sans réécriture (texte dans `contenu/etapes/`, `Partie(cle=…)`, étapes sans durée ni objectif
      permises) ; preuve `tests/test_migration.py` sur les 9 paquets préchargés (`tests/paquets_initiaux/`) ;
      `moteur envoyer` (multipart sans dépendance, clé par MATHNEXUS_CLE_DEPLOIEMENT, testé contre un vrai serveur
      HTTP local) ; workflow réutilisable `paquet-plateforme.yml`. Parcours migrés dans leurs dépôts (dossier
      `plateforme/`, à côté du site existant, qui ne change pas).
- [x] **Lot 8 = M5** (v0.6.0, 07/12/2026) : `moteur pdf` (`moteur/sorties/latex.py`, `modele/latex/mathnexus.sty`) ;
      rendu LaTeX de chaque brique, HTML converti par `html.parser` (formules gardées, symboles du texte passés en
      mode mathématique, tableaux à colonnes proportionnelles), macros KaTeX des pages cahier définies dans le style ;
      XeLaTeX ; les 9 parcours migrés compilent (5 à 72 pages) ; tâche CI `pdf` (texlive installé).
- [x] **Format 4** (v0.7.0, 16/12/2026) : `controle.py` = `paquet.py` de la plateforme au format 4 ; `moteur paquet`
      recopie dans le paquet les exercices, graphiques et constructions que le texte d'une étape place
      (`contenu/exercices|graphiques|constructions/<clé>.json`), les savoir-faire (`contenu/savoir_faire.json`) et les
      rattrapages (`contenu/rattrapages.json`) ; `GUIDE_FORMAT.md` complété. Le site public et le PDF ne les montrent
      pas encore. Étiquette `v0.7.0` à poser par Alseny, puis épingler les dépôts de parcours dessus.
- [x] **Format 5** (v0.8.0, 30/12/2026) : `controle.py` au format 5 (exercice `programme`, l'atelier Python de la plateforme) ;
      `moteur/partages/banc.py` = le banc d'essai de l'application, pour vérifier les corrigés dans un dépôt de parcours. Rien à changer
      dans la recopie des exercices. Étiquette `v0.8.0` à poser par Alseny après la fusion (`v0.7.0` aussi, si elle manque encore).
- [ ] M4 (suite) : composants interactifs sur le site public (montage de `moteur/partages/` avec correction locale).
- [ ] M6 : vidéos Bunny + action GitHub qui envoie le paquet à l'API d'import.

## À reprendre plus tard (repéré pendant M1)

- `modele/site.js` dit « Commencer ce module » : à rendre réglable quand un parcours aura des chapitres.
- `outils.js` mêle le thème (commun) et la progression de l'accueil : à séparer avec l'accueil générique
  (migration de Terminale). `animateur.js` (moteur + algorithmes) reste dans Complexité jusqu'à M4.
- L'archive hors ligne jointe à chaque version (décision de publication) n'est pas encore faite :
  à ajouter quand un parcours aura sa première étiquette.
- La construction ne vide pas le dossier de sortie (comme l'ancien build.py) ; en CI il part vide.
- `moteur verifier` ne contrôle pas les liens des brouillons, ni les liens vers des fichiers (vidéos, images).
- (M3) La plateforme n'a pas encore de style pour toutes les classes des fragments (`preuve`, `demo`, `master`,
  `examen`, `atelier`, `anim`, `mesure`, `qcm`, `temps`, `statique`) : à faire côté plateforme, avec M4.
- (M3) `construire_paquet` de la plateforme date encore les entrées au moment présent : à corriger côté plateforme.
- (M3) Les liens du cours vers une autre étape (`module-3.html#m3-…`) mènent au site public, pas à l'étape sur la
  plateforme : à revoir quand le lecteur saura résoudre une clé d'étape.

## Journal

- 26/11/2026 — M0 : squelette créé, 10 tests passent sur Python 3.11 et 3.13, installation pip vérifiée dans un environnement neuf.
- 26/11/2026 — M1 : plan en QCM (blocs objets + Suite stricte ; moteur = socle + atelier/mesure, Complexité garde
  son CSS, animateur, calculateurs et pages propres ; preuve par `moteur comparer` ; publication par action en fin
  de M1). Registre, blocs, réglages, chargement, sortie site, modèle et comparateur livrés ; tests de rendu contre
  les anciennes briques. Complexité migré (PR AlsenyTECH/parcours-complexite#1) : sites identiques. Version 0.1.0 ;
  étiquette à poser par Alseny.
- 26/11/2026 — v0.1.0 étiquetée par Alseny. CI élargie à Windows : trois défauts corrigés (message d'erreur avec
  « \ », test de fin de ligne écrit en mode texte, cache de filecmp qui masquait un fichier réécrit dans la même
  seconde → lecture octet par octet). Version 0.1.1 sur main, étiquette à poser ; Complexité reste sur v0.1.0
  jusqu'à M2 (la montée de version se prouvera avec moteur comparer).
- 27/11/2026 — v0.1.1 étiquetée par Alseny. PR Complexité #1 fusionnée ; site publié par l'action, construit avec le moteur
  v0.1.0. **M1 terminé.** Prochaine tâche : M2 (statuts, `cles.lock`, `moteur verifier`), avec le passage de Complexité
  à v0.1.1 prouvé par `moteur comparer`.
- 27/11/2026 — M2 : plan en QCM (statuts dans le registre ; cles.lock en texte, écrit par `moteur verifier --maj-cles`,
  la construction lit et refuse ; verifier = socle complet avec avertissements ; aperçu `--brouillons` dans
  `_apercu/`). Complexité passé à v0.1.1 (PR parcours-complexite#2, sites identiques). E1 statuts, E2 sortie site
  et aperçu, E3 `cles.lock` (preuve : renommer une clé publiée fait échouer la construction), E4 `moteur verifier`,
  CI qui lance verifier sur l'exemple. Version 0.2.0 ; étiquette à poser par Alseny ; puis E5 dans Complexité.
- 27/11/2026 — PR #1 fusionnée, v0.2.0 étiquetée par Alseny (une première étiquette posée avant la fusion visait
  l'ancien main : supprimée et reposée sur `ea5fd39`). Retenir : **fusionner d'abord, étiqueter ensuite**, et vérifier
  `git --no-pager log -1 --oneline vX.Y.Z`. Complexité : PR #3 (v0.2.0, 3 étapes publiées, cles.lock), sites identiques.
  **M2 terminé.** Prochaine tâche : M3 (sortie paquet au format 1, contrôlée par `lire_paquet`).
- 27/11/2026 — M3 : plan en QCM (voir « Paquet plateforme »). P1 `controle.py` (copie de paquet.py au commit `30be916`)
  et tâche CI `contrat` ; P2 `slug`/`matiere`/`cycle`/`[site] url`, `acces` dans le registre ; P3 rendu fragment ;
  P4 `moteur paquet` (ZIP stocké reproductible, `lire_paquet` obligatoire). P5 version 0.3.0, README. Essai complet
  sur Complexité et import dans une plateforme locale avant la PR. Étiquette `v0.3.0` à poser par Alseny après la fusion.
- 27/11/2026 — PR #2 fusionnée, v0.3.0 étiquetée par Alseny sur le commit de fusion `35ba059`. Complexité : PR #4
  (v0.3.0, réglages, 0.1 en public, paquet construit deux fois et joint par l'action), actions vertes. Sous Windows :
  même empreinte que sous Linux, deux constructions identiques (`fc`), import dans la plateforme locale réussi, réimport
  refusé. Note Windows : `importer_paquet` se lance depuis `mathnexus-plateforme\backend` avec son propre `.venv`
  (un venv par dépôt) et `set DJANGO_DEBUG=1`. **M3 terminé.** Prochaine tâche : M4 (composants partagés + évaluations
  en données ; format suivant défini d'abord dans la plateforme).
- 03/12/2026 — Lot 0 (ménage), projet Claude *dev-app* : renvois à l'ancien document de conception (supprimé)
  remplacés par « Dev-app — organisation et travail restant » (CLAUDE.md et README) ; M4-b et la migration des
  parcours rattachées aux lots 3 et 4. Aucun changement de code. Prochaine tâche moteur : lot 3 (M4-b).
- 06/12/2026 — Lot 3 (M4-b), carte blanche (options recommandées, sans QCM). Décisions : clés d'évaluation
  `<étape>-<rôle>` (stables tant que le QCM reste dans son étape) ; seuil repris de `Qcm.seuil` ; questions `q1…qn` ;
  couverture en clés plates de `[parcours]` (une table imbriquée aurait demandé un cas à part dans `reglages.py`) ;
  la tâche `contrat` vérifie aussi les composants partagés.
- 07/12/2026 — Lots 4 et 7 (moteur), carte blanche. Décisions : migration **depuis les paquets préchargés** de la
  plateforme (ils portent exactement les clés auxquelles la progression est accrochée) plutôt qu'une reconversion
  des pages cahier ; texte gardé en fichiers HTML (`contenu/etapes/`), lu par `cours.py` (aucune brique imposée,
  aucune réécriture) ; les dossiers vont dans `plateforme/` de chaque dépôt de parcours, **à côté** du site actuel
  (le passage du site au moteur se fera parcours par parcours, plus tard) ; envoi par commande `moteur envoyer`
  (testable) plutôt que `curl` dans le workflow ; envoi seulement si le secret existe. Étiquette `v0.5.0` à poser
  par Alseny (après `v0.4.0`).
- 07/12/2026 — Lot 8 (M5), carte blanche. Décisions : **XeLaTeX** plutôt que LuaLaTeX (même résultat avec fontspec
  et unicode-math, et LuaLaTeX ne trouvait pas les polices OTF dans l'environnement de la session) ; un seul PDF par
  parcours (parties = sections, étapes = sous-sections), corrigés à la suite dans des encadrés ; aucune dépendance
  Python ; le style ne demande que des paquets de TeX Live courants (tcolorbox, unicode-math, cancel…).
- 16/12/2026 — Format 4 (plan du 16/12 de la plateforme, carte blanche). Décisions : les données du format 4 sont
  des fichiers JSON du dépôt de parcours, recopiés tels quels (le contrôle de la plateforme les valide : une seule
  définition du format) ; c'est l'emplacement dans le texte qui déclare l'exercice ou la figure (rien à tenir à jour
  dans le registre) ; savoir-faire et rattrapages en JSON dans `contenu/` plutôt que dans `parcours.toml` (pas de cas
  à part dans `reglages.py`) ; les paquets sortent maintenant avec `"format": 4` même sans exercice (surensemble du 3).
- 30/12/2026 — Format 5 (lot 48 de la plateforme). L'ordre compte : fusionner la plateforme d'abord, sinon la tâche `contrat` est rouge.
