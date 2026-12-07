"""Lot 4 : migrer un parcours de la plateforme dans le moteur sans rien réécrire.

`moteur importer` lit un paquet de la plateforme (celui qui y est préchargé) et écrit un dossier de parcours au
format du moteur : le texte de chaque étape est recopié tel quel, les clés des parties et des étapes restent les
mêmes (la progression des élèves y est accrochée). Preuve : le paquet reconstruit par `moteur paquet` passe
`lire_paquet` et redonne les mêmes clés, titres, accès, durées et textes.
"""
import io
import json
import os
import re
import zipfile

import pytest

from moteur.chargement import charger
from moteur.controle import lire_paquet
from moteur.importer import importer
from moteur.sorties.paquet import fabriquer

ICI = os.path.join(os.path.dirname(__file__), "paquets_initiaux")
PAQUETS = sorted(os.listdir(ICI))
IDENTITE = dict(url="https://alsenytech.github.io/exemple/", theme="Essais", niveau="M1",
                symbole="Σ", couleur="#1c3bb0")


def _manifeste(octets):
    z = zipfile.ZipFile(io.BytesIO(octets))
    return z, json.loads(z.read("manifeste.json"))


@pytest.mark.parametrize("nom", PAQUETS)
def test_le_paquet_reconstruit_garde_cles_et_textes(nom, tmp_path):
    with open(os.path.join(ICI, nom), "rb") as f:
        origine = f.read()
    dossier = tmp_path / "parcours"
    importer(origine, str(dossier), **IDENTITE)
    nouveau = fabriquer(charger(str(dossier)))[0].donnees
    lire_paquet(nouveau)                                     # accepté par la plateforme (format 3)
    za, a = _manifeste(origine)
    zb, b = _manifeste(nouveau)
    assert b["format"] == 3 and b["parcours"]["slug"] == a["parcours"]["slug"]
    assert b["parcours"]["theme"] == "Essais"

    def resume(m):
        return [(p["cle"], p["titre"], [(e["cle"], e["titre"], e["acces"], e.get("duree_min")) for e in p["etapes"]])
                for p in m["parties"]]
    assert resume(b) == resume(a)
    for pa, pb in zip(a["parties"], b["parties"]):
        for ea, eb in zip(pa["etapes"], pb["etapes"]):
            assert meme_texte(zb.read(eb["fichier"]).decode()) == meme_texte(za.read(ea["fichier"]).decode()), ea["cle"]


def meme_texte(html):
    """Le texte d'une étape, aux deux seules retouches près du moteur : dans les formules, < et > écrits \\lt et
    \\gt (même rendu) ; les liens vers une autre étape menant à sa page (« …/module-2.html#cle » au lieu de « #cle »)."""
    html = html.strip().replace("\\lt ", "<").replace("\\gt ", ">")
    return re.sub(r'href="[^"#]*#', 'href="#', html)


def test_dossier_ecrit_lisible(tmp_path):
    with open(os.path.join(ICI, "nombres-complexes.zip"), "rb") as f:
        importer(f.read(), str(tmp_path / "nc"), **IDENTITE)
    noms = sorted(os.listdir(tmp_path / "nc"))
    assert noms == ["cles.lock", "contenu", "parcours.toml"]
    assert (tmp_path / "nc" / "contenu" / "etapes" / "algebrique.html").read_text(encoding="utf-8").startswith("<")
    assert "slug = \"nombres-complexes\"" in (tmp_path / "nc" / "parcours.toml").read_text(encoding="utf-8")


def test_refuse_un_dossier_deja_rempli(tmp_path):
    (tmp_path / "x").mkdir()
    (tmp_path / "x" / "parcours.toml").write_text("")
    with open(os.path.join(ICI, "nombres-complexes.zip"), "rb") as f:
        with pytest.raises(FileExistsError):
            importer(f.read(), str(tmp_path / "x"), **IDENTITE)


def test_commande_importer(tmp_path, capsys):
    from moteur.cli import principal
    code = principal(["importer", os.path.join(ICI, "reseaux-securite-s2.zip"), "--sortie", str(tmp_path / "rs"),
                      "--url", "https://alsenytech.github.io/reseaux-securite/", "--theme", "Réseaux"])
    assert code == 0 and (tmp_path / "rs" / "cles.lock").exists()
    assert principal(["paquet", "--dossier", str(tmp_path / "rs"), "--sortie", str(tmp_path / "rs.zip")]) == 0
    assert principal(["importer", os.path.join(ICI, "reseaux-securite-s2.zip"), "--sortie", str(tmp_path / "rs"),
                      "--url", "https://x/", "--theme", "R"]) == 1        # dossier déjà rempli : refusé
