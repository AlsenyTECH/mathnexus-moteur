"""Le contrat avec la plateforme : moteur/controle.py doit rester la copie exacte de son paquet.py.

Le format des paquets appartient à la plateforme (`backend/contenus/FORMAT_PAQUET.md` et `paquet.py`).
Le moteur en garde une copie octet pour octet, `moteur/controle.py`, et passe chaque paquet construit
dans sa fonction `lire_paquet` : si la plateforme le refuserait, la construction échoue.

Pour que la copie ne dérive pas sans qu'on le voie :

- un test vérifie que l'empreinte SHA-256 de controle.py est bien EMPREINTE ci-dessous ;
- la CI lance `python -m moteur.contrat`, qui télécharge paquet.py depuis la branche main de la
  plateforme et échoue si son empreinte a changé. Quand cela arrive : relire le changement dans la
  plateforme, recopier le fichier, mettre à jour EMPREINTE et COMMIT, adapter le moteur, nouvelle version.

    python -m moteur.contrat          code 0 : identique ; 1 : la plateforme a changé ; 2 : téléchargement impossible
"""
import hashlib
import sys
import urllib.request
from pathlib import Path

DEPOT = "AlsenyTECH/mathnexus-plateforme"
CHEMIN = "backend/contenus/paquet.py"
COMMIT = "934086fb50e89d2d16bfd1d8d36ddde42b7e5f7f"  # commit de la plateforme au moment de la copie (lot 48)
EMPREINTE = "ef950b4b3cbafc9195dca519e262df3c5c5431d76430f569012bbdc02a1404cd"
URL = "https://raw.githubusercontent.com/%s/main/%s" % (DEPOT, CHEMIN)

# Composants partagés (lot 3) : copies exactes de frontend/src/partages/ de la plateforme, dans moteur/partages/.
# La plateforme est la référence ; le site public du moteur les montera (correction locale) à M4.
CHEMIN_PARTAGES = "frontend/src/partages/"
PARTAGES = {
    "evaluation.js": "488d9f4eb4471e5b097d4c24bd994c93a4d218b4d5cc9d64a9e1b0cb78887946",
    "evaluation.css": "3f206956b74495d27201a6a1fe0c8b5433444de04cce1da82be2af0212ad3794",
    "banc.py": "0d3828c86ba24cec2af1ba841df10378bbefcb073533db1a0046ef0c89f61eb7",
}

FICHIER_CONTROLE = Path(__file__).with_name("controle.py")

IDENTIQUE, CHANGE, INJOIGNABLE = 0, 1, 2


def empreinte(donnees: bytes) -> str:
    return hashlib.sha256(donnees).hexdigest()


def empreinte_controle() -> str:
    """Empreinte de la copie installée avec le moteur."""
    return empreinte(FICHIER_CONTROLE.read_bytes())


def principal(url=URL):
    try:
        with urllib.request.urlopen(url, timeout=30) as reponse:
            distant = reponse.read()
    except OSError as err:
        print("moteur.contrat : impossible de télécharger %s (%s)" % (url, err), file=sys.stderr)
        return INJOIGNABLE
    if empreinte(distant) == EMPREINTE:
        print("Contrat respecté : controle.py est identique au paquet.py de la plateforme (main).")
        return partages_identiques(url)
    print("La plateforme a changé %s depuis la copie (commit %s).\n"
          "Relire le changement, recopier le fichier dans moteur/controle.py, mettre à jour EMPREINTE et COMMIT\n"
          "dans moteur/contrat.py, puis adapter le moteur." % (CHEMIN, COMMIT[:7]), file=sys.stderr)
    return CHANGE


def partages_identiques(url_paquet=URL):
    """Les composants partagés (moteur/partages/) sont-ils ceux de la plateforme (main) ?"""
    base = url_paquet.replace(CHEMIN, CHEMIN_PARTAGES)
    for nom, attendue in PARTAGES.items():
        try:
            with urllib.request.urlopen(base + nom, timeout=30) as reponse:
                distant = reponse.read()
        except OSError as err:
            print("moteur.contrat : impossible de télécharger %s (%s)" % (base + nom, err), file=sys.stderr)
            return INJOIGNABLE
        if empreinte(distant) != attendue:
            print("La plateforme a changé %s%s : recopier le fichier dans moteur/partages/ et mettre à jour PARTAGES."
                  % (CHEMIN_PARTAGES, nom), file=sys.stderr)
            return CHANGE
    print("Composants partagés identiques à ceux de la plateforme.")
    return IDENTIQUE


if __name__ == "__main__":
    sys.exit(principal())
