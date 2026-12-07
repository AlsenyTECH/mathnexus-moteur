"""Lot 4 : `moteur importer` — migrer un parcours déjà sur la plateforme, sans rien réécrire.

Lit un paquet de la plateforme (formats 1 à 3) et écrit un dossier de parcours au format du moteur :

    parcours.toml            identité (slug, titre, matière, cycle, thème, couverture) et [site] url
    contenu/registre.py      les parties (avec leur clé d'origine) et les étapes (mêmes clés), toutes publiées
    contenu/cours.py         CORPS : chaque étape lit son texte dans contenu/etapes/<clé>.html
    contenu/etapes/*.html    le texte de chaque étape, recopié tel quel depuis le paquet
    cles.lock                les clés publiées (elles ne changeront plus)

Les évaluations au format 2 (fichiers JSON) ne sont pas reprises : un paquet qui en contient est refusé (aucun
des parcours préchargés n'en a ; elles s'écrivent avec la brique `qcm`).
"""
import io
import json
import os
import re
import zipfile

from .controle import PaquetInvalide, lire_paquet  # noqa: F401  (le paquet d'origine est contrôlé d'abord)


def _toml(texte):
    return json.dumps(texte, ensure_ascii=False)   # une chaîne JSON est une chaîne TOML valide


def _py(valeur):
    return repr(valeur)


def importer(octets, dossier, *, url, theme, niveau=None, symbole=None, couleur=None):
    if os.path.exists(os.path.join(dossier, "parcours.toml")):
        raise FileExistsError("%s contient déjà un parcours (parcours.toml)" % dossier)
    lire_paquet(octets)
    z = zipfile.ZipFile(io.BytesIO(octets))
    m = json.loads(z.read("manifeste.json"))
    p = m["parcours"]
    if any(e.get("evaluations") for partie in m["parties"] for e in partie["etapes"]):
        raise ValueError("ce paquet contient des évaluations en données : à réécrire avec la brique qcm")

    os.makedirs(os.path.join(dossier, "contenu", "etapes"))
    reglages = [
        "# Parcours migré depuis la plateforme par « moteur importer » (lot 4) : le texte des étapes est dans",
        "# contenu/etapes/, tel qu'il était ; les clés ne doivent plus changer (cles.lock).",
        "[parcours]",
        "titre = %s" % _toml(p["titre"]),
        "titre_long = %s" % _toml(p["titre"]),
        "description = %s" % _toml(p.get("description", "")),
        "auteur = \"MathNexus\"",
        "slug = %s" % _toml(p["slug"]),
        "matiere = %s" % _toml(p["matiere"]),
        "cycle = %s" % _toml(p["cycle"]),
        "theme = %s" % _toml(p.get("theme") or theme),
    ]
    niveau = p.get("niveau") or niveau
    if niveau:
        reglages.append("niveau = %s" % _toml(niveau))
    couverture = p.get("couverture") or {}
    if couverture.get("symbole") or symbole:
        reglages.append("couverture_symbole = %s" % _toml(couverture.get("symbole") or symbole))
    if couverture.get("couleur") or couleur:
        reglages.append("couverture_couleur = %s" % _toml(couverture.get("couleur") or couleur))
    reglages += ["", "[site]", "url = %s" % _toml(url), ""]
    with open(os.path.join(dossier, "parcours.toml"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(reglages))

    # Une ancre vers une autre étape (« #cle ») visait la même longue page du cahier ; dans le moteur, chaque partie
    # a sa page : le lien devient « module-N.html#cle » (même texte, lien qui marche ; la plateforme le garde dans
    # la classe, lot 9).
    page = {e["cle"]: "module-%d.html" % num for num, partie in enumerate(m["parties"], start=1) for e in partie["etapes"]}

    def relier(html):
        return re.sub(r'href="#([^"]+)"', lambda r: 'href="%s#%s"' % (page[r.group(1)], r.group(1))
                      if r.group(1) in page else r.group(0), html)

    registre = ["from moteur.registre import Etape as E, Partie", "", "PARTIES = ["]
    cles = []
    for num, partie in enumerate(m["parties"], start=1):
        registre.append("    Partie(%d, %s, \"\", [" % (num, _py(partie["titre"])))
        for e in partie["etapes"]:
            cles.append(e["cle"])
            registre.append("        E(%s, %s, %s, \"\", statut=\"publie\", acces=%s)," % (
                _py(e["cle"]), _py(e["titre"]), _py(e.get("duree_min")), _py(e.get("acces", "inscrit"))))
            with open(os.path.join(dossier, "contenu", "etapes", e["cle"] + ".html"), "w", encoding="utf-8",
                      newline="\n") as f:
                f.write(relier(z.read(e["fichier"]).decode("utf-8").strip()) + "\n")
        registre.append("    ], cle=%s)," % _py(partie["cle"]))
    registre.append("]\n")
    with open(os.path.join(dossier, "contenu", "registre.py"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(registre))
    with open(os.path.join(dossier, "contenu", "cours.py"), "w", encoding="utf-8", newline="\n") as f:
        f.write('''"""Le texte de chaque étape, lu dans contenu/etapes/<clé>.html (recopié tel quel à la migration)."""
import os

ICI = os.path.join(os.path.dirname(__file__), "etapes")
CORPS = {}
for _nom in sorted(os.listdir(ICI)):
    if _nom.endswith(".html"):
        with open(os.path.join(ICI, _nom), encoding="utf-8") as _f:
            CORPS[_nom[:-5]] = _f.read().strip()
''')
    with open(os.path.join(dossier, "cles.lock"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(sorted(cles)) + "\n")
