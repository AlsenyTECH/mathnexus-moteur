"""Lot 3 (M4-b) : paquets au format 3 (catalogue) et QCM sortis en évaluations au format 2.

- le paquet porte theme, niveau et couverture (parcours.toml) ; sans theme, refusé avant d'écrire ;
- chaque QCM devient une évaluation en données : un emplacement dans le fragment, un fichier JSON
  avec les bonnes réponses ; plus aucune réponse dans le HTML envoyé aux élèves ;
- les composants partagés (src/partages de la plateforme) sont recopiés à l'identique.
"""
import json
import zipfile
from pathlib import Path

from moteur import contrat
from moteur.controle import FORMAT_ACTUEL, lire_paquet
from moteur.sorties.paquet import construire
from tests.test_paquet import depot, refus, remplacer  # noqa: F401  (fixture et outils)


def lire(chemin):
    z = zipfile.ZipFile(chemin)
    return z, json.loads(z.read("manifeste.json"))


def test_paquet_au_format_3_avec_le_catalogue(depot, tmp_path):
    _, chemin, _ = construire(depot, tmp_path / "p.zip")
    assert FORMAT_ACTUEL == 5
    lu = lire_paquet(Path(chemin).read_bytes())
    assert lu.format == 5
    assert (lu.theme, lu.niveau) == ("Exemples", "M1")
    assert lu.couverture == {"symbole": "Σ", "couleur": "#1c3bb0"}


def test_sans_theme_le_paquet_est_refuse(depot, tmp_path):
    remplacer(depot / "parcours.toml", 'theme = "Exemples"', "")
    assert "theme" in refus(depot, tmp_path)


def test_couverture_illisible_refusee_par_la_plateforme(depot, tmp_path):
    remplacer(depot / "parcours.toml", 'couverture_couleur = "#1c3bb0"', 'couverture_couleur = "#ffff00"')
    assert "contraste" in refus(depot, tmp_path)


def test_les_qcm_deviennent_des_evaluations_en_donnees(depot, tmp_path):
    _, chemin, _ = construire(depot, tmp_path / "p.zip")
    z, m = lire(chemin)
    etape = next(e for p in m["parties"] for e in p["etapes"] if e.get("evaluations"))
    cles = [d["cle"] for d in etape["evaluations"]]
    assert cles == [f"{etape['cle']}-entree", f"{etape['cle']}-sortie"]
    fragment = z.read(etape["fichier"]).decode()
    for cle in cles:
        assert f'<div data-composant="evaluation" data-cle="{cle}"></div>' in fragment
    assert "Voir la réponse" not in fragment and 'data-composant="qcm"' not in fragment
    sortie = json.loads(z.read(f"evaluations/{cles[1]}.json"))
    assert sortie["role"] == "sortie" and sortie["seuil"] == 1
    assert sortie["questions"] == [{"cle": "q1", "type": "choix_unique", "enonce": "Et donc ?",
                                    "choix": ["oui", "non"], "bonnes": [0], "points": 1, "explication": "Oui."}]
    lu = lire_paquet(Path(chemin).read_bytes())
    assert [ev.cle for ev in next(e for p in lu.parties for e in p.etapes if e.evaluations).evaluations] == cles


def test_composants_partages_copies_a_l_identique():
    for nom, empreinte in contrat.PARTAGES.items():
        fichier = Path(contrat.__file__).with_name("partages") / nom
        assert contrat.empreinte(fichier.read_bytes()) == empreinte, nom
    assert set(contrat.PARTAGES) == {"evaluation.js", "evaluation.css", "banc.py"}
