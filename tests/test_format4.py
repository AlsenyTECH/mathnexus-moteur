"""Format 4 : exercices, graphiques, constructions et savoir-faire recopiés de contenu/ dans le paquet."""
import io
import json
import os
import zipfile

import pytest

from moteur.chargement import charger  # noqa: I001
from moteur.controle import lire_paquet
from moteur.chargement import ErreurConstruction
from moteur.importer import importer
from moteur.sorties.paquet import fabriquer

ICI = os.path.join(os.path.dirname(__file__), "paquets_initiaux")
EXERCICE = {"titre": "La valeur interdite", "enonce": "<p>Quelle valeur de x est interdite pour 1/(x-2) ?</p>", "niveau": 1,
            "savoir_faire": "domaine-rationnelle", "figure": "courbe", "reponse": {"type": "nombre", "valeur": 2},
            "correction": "<p>Il faut x différent de 2.</p>"}
GRAPHIQUE = {"fenetre": [-4, 8, -6, 6], "courbes": [{"expr": "1/(x-2)", "couleur": "bleu"}], "droites": [{"x": 2, "pointille": True}]}


@pytest.fixture
def dossier(tmp_path):
    nom = sorted(os.listdir(ICI))[0]
    with open(os.path.join(ICI, nom), "rb") as f:
        importer(f.read(), str(tmp_path / "p"), url="https://alsenytech.github.io/exemple/", theme="Essais")
    racine = tmp_path / "p"
    etape = sorted((racine / "contenu" / "etapes").glob("*.html"))[0]
    etape.write_text(etape.read_text(encoding="utf-8") + '<div data-composant="exercice" data-cle="ex-domaine"></div>', encoding="utf-8")
    for sous, cle, donnees in (("exercices", "ex-domaine", EXERCICE), ("graphiques", "courbe", GRAPHIQUE)):
        (racine / "contenu" / sous).mkdir()
        (racine / "contenu" / sous / (cle + ".json")).write_text(json.dumps(donnees), encoding="utf-8")
    (racine / "contenu" / "savoir_faire.json").write_text(
        json.dumps([{"cle": "domaine-rationnelle", "titre": "Trouver le domaine d'une fonction rationnelle"}]), encoding="utf-8")
    return racine, etape.stem


def test_exercice_graphique_et_savoir_faire_arrivent_dans_le_paquet(dossier):
    racine, cle = dossier
    paquet = fabriquer(charger(str(racine)))[0]
    lu = lire_paquet(paquet.donnees)
    etape = next(e for p in lu.parties for e in p.etapes if e.cle == cle)
    assert lu.format == 5 and [s["cle"] for s in lu.savoir_faire] == ["domaine-rationnelle"]
    assert [x.cle for x in etape.exercices] == ["ex-domaine"] and etape.exercices[0].figure == "courbe"
    assert [f.cle for f in etape.figures] == ["courbe"] and etape.savoir_faire == ["domaine-rationnelle"]
    noms = zipfile.ZipFile(io.BytesIO(paquet.donnees)).namelist()
    assert "exercices/ex-domaine.json" in noms and "graphiques/courbe.json" in noms
    assert fabriquer(charger(str(racine)))[0].empreinte == paquet.empreinte   # toujours reproductible


def test_un_exercice_place_sans_fichier_fait_echouer(dossier):
    racine, _ = dossier
    os.remove(racine / "contenu" / "exercices" / "ex-domaine.json")
    with pytest.raises(ErreurConstruction) as e:
        fabriquer(charger(str(racine)))
    assert "contenu/exercices/ex-domaine.json manque" in str(e.value.problemes)


def test_un_exercice_faux_est_refuse_par_le_controle_de_la_plateforme(dossier):
    racine, _ = dossier
    (racine / "contenu" / "graphiques" / "courbe.json").write_text(
        json.dumps({**GRAPHIQUE, "courbes": [{"expr": "__import__(x)"}]}), encoding="utf-8")
    with pytest.raises(ErreurConstruction) as e:
        fabriquer(charger(str(racine)))
    assert "caractère inattendu" in str(e.value.problemes)


def test_un_atelier_python_arrive_dans_le_paquet_et_son_corrige_passe(dossier):
    """Format 5 : l'exercice « programme » est recopié, contrôlé, et banc.py sait vérifier son corrigé."""
    import importlib.util
    from moteur.contrat import FICHIER_CONTROLE
    racine, cle = dossier
    reponse = {"type": "programme", "depart": "n = int(input())\n", "entrees": [3], "exige": ["for"],
               "cas": [{"nom": "n = 3", "entrees": [3], "nombres": [6], "attendu": "6"}]}
    chemin = racine / "contenu" / "exercices" / "ex-domaine.json"
    chemin.write_text(json.dumps({**EXERCICE, "reponse": reponse}), encoding="utf-8")
    lu = lire_paquet(fabriquer(charger(str(racine)))[0].donnees)
    assert next(e for p in lu.parties for e in p.etapes if e.cle == cle).exercices[0].reponse["type"] == "programme"

    spec = importlib.util.spec_from_file_location("banc", FICHIER_CONTROLE.parent / "partages" / "banc.py")
    banc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(banc)
    corrige = "t = 0\nfor i in range(int(input()) + 1):\n    t += i\nprint(t)"
    assert banc.rapport(corrige, reponse["cas"], ["for"])["reussi"] and not banc.rapport("print(6)", reponse["cas"], ["for"])["reussi"]

    chemin.write_text(json.dumps({**EXERCICE, "reponse": {**reponse, "cas": []}}), encoding="utf-8")
    with pytest.raises(ErreurConstruction):
        fabriquer(charger(str(racine)))
