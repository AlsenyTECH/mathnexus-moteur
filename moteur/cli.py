"""La commande `moteur`, lancée depuis la racine d'un dépôt de parcours.

    moteur --version
    moteur construire     le site statique        (étape M1)
    moteur comparer A B   deux sites, octet par octet (étape M1)
    moteur verifier       tous les contrôles, sans construire (étape M2)
    moteur paquet         le paquet plateforme    (étape M3)
    moteur pdf            les PDF                 (étape M5)

Les sous-commandes pas encore livrées annoncent l'étape qui les livrera.
argparse (bibliothèque standard) suffit : pas de dépendance à installer.
"""
import argparse
import os
import sys

from . import __version__

# Sous-commandes pas encore livrées → (aide affichée, étape du plan qui la livre).
A_VENIR = {}

# Codes de sortie, pour que les scripts et la CI sachent ce qui s'est passé.
OK = 0
ECHEC = 1        # construction refusée, sites différents
PAS_ENCORE = 3


def analyseur():
    p = argparse.ArgumentParser(
        prog="moteur",
        description="Moteur de contenu des parcours MathNexus.",
    )
    p.add_argument("--version", action="version", version=f"mathnexus-moteur {__version__}")
    sous = p.add_subparsers(dest="commande", metavar="commande")

    c = sous.add_parser("construire", help="construit le site statique du parcours",
                        description="Construit le site statique du parcours (réglages dans parcours.toml).")
    c.add_argument("--dossier", default=".", help="racine du dépôt du parcours (par défaut : ici)")
    c.add_argument("--sortie", help="dossier du site (par défaut : [site] sortie de parcours.toml)")
    c.add_argument("--brouillons", action="store_true",
                   help="aperçu pour relire : sort aussi le cours des étapes en brouillon ou vérifiées, "
                        "avec un bandeau, dans _apercu/ (à ne jamais publier)")

    c = sous.add_parser("comparer", help="compare deux sites générés, octet par octet",
                        description="Compare deux sites générés, octet par octet. "
                                    "Code de sortie 0 s'ils sont identiques, 1 sinon.")
    c.add_argument("ancien", help="dossier du site de référence")
    c.add_argument("nouveau", help="dossier du site à comparer")

    c = sous.add_parser("verifier", help="contrôle le parcours sans construire (registre, statuts, clés, vidéos, liens)",
                        description="Lance tous les contrôles de la construction sans rien construire. "
                                    "Code de sortie 0 sans erreur (même avec des avertissements), 1 sinon.")
    c.add_argument("--dossier", default=".", help="racine du dépôt du parcours (par défaut : ici)")
    c.add_argument("--maj-cles", action="store_true",
                   help="ajoute à cles.lock les clés des étapes publiées qui manquent (n'en retire jamais)")

    c = sous.add_parser("paquet", help="produit le paquet pour la plateforme (format 1)",
                        description="Produit le paquet du parcours pour la plateforme (format 1) : manifeste.json + "
                                    "un fragment par étape publiée. Le paquet passe le contrôle de la plateforme "
                                    "(lire_paquet) ; s'il est refusé, rien n'est écrit et le code de sortie vaut 1.")
    c.add_argument("--dossier", default=".", help="racine du dépôt du parcours (par défaut : ici)")
    c.add_argument("--sortie", help="fichier .zip à écrire (par défaut : _paquet/<slug>.zip)")

    c = sous.add_parser("importer", help="migre un paquet de la plateforme en dossier de parcours (lot 4)",
                        description="Écrit un dossier de parcours au format du moteur à partir d'un paquet de la "
                                    "plateforme : texte des étapes recopié tel quel, mêmes clés de parties et d'étapes.")
    c.add_argument("paquet", help="le paquet .zip de la plateforme")
    c.add_argument("--sortie", required=True, help="dossier à créer (il ne doit pas déjà contenir de parcours)")
    c.add_argument("--url", required=True, help="adresse publique du site du parcours ([site] url)")
    c.add_argument("--theme", required=True, help="thème du catalogue « Mes cours » (format 3)")
    c.add_argument("--niveau", help="étiquette de niveau (facultatif)")
    c.add_argument("--symbole", help="symbole de la couverture (facultatif)")
    c.add_argument("--couleur", help="couleur de la couverture, #rrggbb (facultatif)")

    c = sous.add_parser("envoyer", help="envoie un paquet à l'API d'import de la plateforme (brouillon, lot 7)",
                        description="Envoie le paquet à la plateforme, qui en fait une nouvelle version en brouillon "
                                    "(publiée ensuite par l'admin). Clé : variable MATHNEXUS_CLE_DEPLOIEMENT.")
    c.add_argument("paquet", help="le paquet .zip (moteur paquet)")
    c.add_argument("--api", default="https://app.mathnexus.net", help="adresse de la plateforme")

    c = sous.add_parser("pdf", help="produit le PDF du parcours au style maison (lot 8)",
                        description="Produit le PDF des étapes publiées (LuaLaTeX, style mathnexus.sty). Avec --tex : "
                                    "écrit seulement le .tex et le style, à compiler ailleurs.")
    c.add_argument("--dossier", default=".", help="racine du dépôt du parcours (par défaut : ici)")
    c.add_argument("--sortie", default=None, help="dossier de sortie (par défaut : _pdf/)")
    c.add_argument("--tex", action="store_true", help="écrire le .tex sans compiler")

    for nom, (aide, _etape) in A_VENIR.items():
        sous.add_parser(nom, help=aide, description=aide)
    return p


def commande_construire(args):
    from .chargement import ErreurConstruction
    from .sorties.site import avancement, construire
    try:
        site, sortie = construire(args.dossier, args.sortie, args.brouillons)
    except ErreurConstruction as err:
        print(str(err), file=sys.stderr)
        return ECHEC
    print(avancement(site, sortie))
    return OK


def commande_comparer(args):
    from .comparer import comparer
    try:
        ecarts = comparer(args.ancien, args.nouveau)
    except FileNotFoundError as err:
        print("moteur comparer : %s" % err, file=sys.stderr)
        return ECHEC
    print(ecarts.rapport())
    return OK if ecarts.identiques() else ECHEC


def commande_verifier(args):
    from . import cles
    from .chargement import ErreurConstruction, charger
    from .sorties.site import Site, rendre_pages
    from .verifier import controler
    try:
        depot = charger(args.dossier)
        if args.maj_cles:
            try:
                ajoutees = cles.mettre_a_jour(depot.racine, depot.parcours)
                print("cles.lock : %s" % ("ajoutée(s) : " + ", ".join(ajoutees) if ajoutees else "rien à ajouter"))
            except cles.ErreurCles:
                pass  # fichier illisible : le contrôle ci-dessous le signale
        site = Site(depot)
        resultat = controler(site, rendre_pages(site))
    except ErreurConstruction as err:
        print("Erreurs (la construction sera refusée) :\n  " + str(err).replace("\n", "\n  "))
        return ECHEC
    etapes = depot.parcours.etapes()
    nb = {st: sum(1 for e in etapes if e.statut == st) for st in ("publie", "verifie", "brouillon")}
    print("moteur verifier : %d étapes (%d publiée(s), %d vérifiée(s), %d brouillon(s))"
          % (len(etapes), nb["publie"], nb["verifie"], nb["brouillon"]))
    print(resultat.rapport())
    return ECHEC if resultat.erreurs else OK


def commande_paquet(args):
    from .chargement import ErreurConstruction
    from .sorties.paquet import construire, resume
    try:
        paquet, chemin, resultat = construire(args.dossier, args.sortie)
    except ErreurConstruction as err:
        print(str(err), file=sys.stderr)
        return ECHEC
    print(resume(paquet, chemin))
    if resultat.avertissements:
        print("Avertissements (à regarder, ne bloquent pas) :\n" + "\n".join("  - " + a for a in resultat.avertissements))
    return OK


def commande_importer(args):
    from .controle import PaquetInvalide
    from .importer import importer
    try:
        with open(args.paquet, "rb") as f:
            importer(f.read(), args.sortie, url=args.url, theme=args.theme, niveau=args.niveau,
                     symbole=args.symbole, couleur=args.couleur)
    except (OSError, ValueError, PaquetInvalide) as err:
        print("Import refusé : %s" % err, file=sys.stderr)
        return ECHEC
    print("Parcours écrit dans %s. Vérifie avec : moteur paquet --dossier %s" % (args.sortie, args.sortie))
    return OK


def commande_envoyer(args):
    from .envoi import envoyer
    cle = os.environ.get("MATHNEXUS_CLE_DEPLOIEMENT", "")
    if not cle:
        print("MATHNEXUS_CLE_DEPLOIEMENT n'est pas réglée : rien n'est envoyé.", file=sys.stderr)
        return ECHEC
    code, reponse = envoyer(args.paquet, args.api, cle)
    if code == 201:
        print("Nouvelle version en brouillon : %s v%s (%s étapes)." % (
            reponse.get("parcours"), reponse.get("numero"), reponse.get("nombre_etapes")))
        return OK
    if code == 409:
        print("Rien de nouveau : %s" % reponse.get("detail", "paquet identique à une version déjà importée."))
        return OK
    print("Envoi refusé (%d) : %s" % (code, reponse.get("detail", "")), file=sys.stderr)
    for probleme in reponse.get("problemes", []):
        print("  - " + str(probleme), file=sys.stderr)
    return ECHEC


def commande_pdf(args):
    from .chargement import ErreurConstruction, charger
    from .sorties.latex import construire
    try:
        depot = charger(args.dossier)
        chemin = construire(depot, args.sortie or os.path.join(depot.racine, "_pdf"), compiler=not args.tex)
    except (ErreurConstruction, RuntimeError) as err:
        print(str(err), file=sys.stderr)
        return ECHEC
    print("Écrit : %s" % chemin)
    return OK


COMMANDES = {"construire": commande_construire, "comparer": commande_comparer, "verifier": commande_verifier,
             "paquet": commande_paquet, "importer": commande_importer, "envoyer": commande_envoyer, "pdf": commande_pdf}


def principal(arguments=None):
    """Point d'entrée de la commande. Renvoie le code de sortie (utile dans les tests)."""
    p = analyseur()
    args = p.parse_args(arguments)
    if args.commande is None:
        p.print_help()
        return OK
    if args.commande in COMMANDES:
        return COMMANDES[args.commande](args)
    _aide, etape = A_VENIR[args.commande]
    print(f"« moteur {args.commande} » n'est pas encore disponible : il arrive à l'étape {etape}.",
          file=sys.stderr)
    return PAS_ENCORE


if __name__ == "__main__":
    sys.exit(principal())
