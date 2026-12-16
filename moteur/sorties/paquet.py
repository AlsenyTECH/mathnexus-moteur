"""Sortie « paquet » : l'archive que la plateforme importe, au format 3 (M3, puis lot 3).

    manifeste.json          le parcours, ses parties et ses étapes publiées
    etapes/<clé>.html       un fragment HTML statique par étape publiée (moteur.sorties.fragment)
    evaluations/<clé>.json  les QCM, en évaluations au format 2 (bonnes réponses gardées par le serveur)

Le format appartient à la plateforme (FORMAT_PAQUET.md). Trois garanties :

1. **Mêmes contrôles que le site** : registre, statuts, cles.lock, vidéos, liens (moteur.verifier).
   On ne peut pas produire un paquet d'un contenu dont le site serait refusé.
2. **Contrôle de la plateforme** : l'archive construite passe dans `lire_paquet`, copie exacte de la
   plateforme (moteur/controle.py). Si elle la refuserait, la construction échoue et rien n'est écrit.
3. **Reproductible** : même contenu → mêmes octets → même empreinte SHA-256, sur toute machine.
   Les entrées du ZIP sont « stockées » (sans compression : deux versions de zlib peuvent compresser
   différemment), datées du 1ᵉʳ janvier 1980, dans un ordre fixe, avec le même « système d'origine »
   et les mêmes droits sous Windows et sous Linux. La plateforme refuse un paquet identique au dernier
   importé : un contenu inchangé ne crée donc pas de version vide.

Seules les étapes publiées sortent ; une partie sans étape publiée est laissée de côté.
"""
import io
import json
import os
import re
import unicodedata
import zipfile
from dataclasses import dataclass

from .. import verifier as V
from ..chargement import ErreurConstruction, charger
from ..controle import FORMAT_ACTUEL, PaquetInvalide, _inspecter, lire_paquet
from .fragment import RenduFragment
from .site import Site, rendre_pages

DOSSIER_PAQUET = "_paquet"
DATE_FIXE = (1980, 1, 1, 0, 0, 0)   # la plus ancienne date qu'accepte le format ZIP
SYSTEME_UNIX = 3                    # « système d'origine » des entrées, le même sur toute machine
DROITS = 0o100644 << 16             # fichier ordinaire, rw-r--r--


@dataclass
class Paquet:
    donnees: bytes        # l'archive
    empreinte: str        # SHA-256, calculée par lire_paquet (celle que garde la plateforme)
    manifeste: dict
    laissees: int         # étapes non publiées, laissées de côté


def cle_partie(nom_partie, num):
    """« Module », 3 → « module-3 » : minuscules sans accents, chiffres et tirets (format plateforme)."""
    ascii_ = unicodedata.normalize("NFKD", nom_partie).encode("ascii", "ignore").decode().lower()
    mot = re.sub(r"[^a-z0-9]+", "-", ascii_).strip("-") or "partie"
    return "%s-%s" % (mot, num)


def ecrire_zip(fichiers):
    """L'archive de {nom : octets}, reproductible : manifeste.json d'abord, puis les autres triés."""
    noms = sorted(fichiers, key=lambda n: (n != "manifeste.json", n))
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w", zipfile.ZIP_STORED) as z:
        for nom in noms:
            info = zipfile.ZipInfo(nom, date_time=DATE_FIXE)
            info.compress_type = zipfile.ZIP_STORED
            info.create_system = SYSTEME_UNIX
            info.external_attr = DROITS
            z.writestr(info, fichiers[nom])
    return tampon.getvalue()


def manquants(reglages):
    """Les réglages que le paquet exige et que parcours.toml ne donne pas."""
    return ["[parcours] %s manque dans parcours.toml (%s)" % (cle, aide) for cle, aide in (
        ("slug", "identité du parcours sur la plateforme, ex. slug = \"complexite-algorithmes\""),
        ("matiere", "ex. matiere = \"Informatique\""),
        ("cycle", "lycee, prepa ou universite"),
        ("theme", "format 3 : thème du catalogue, ex. theme = \"Algorithmique\""),
    ) if not getattr(reglages, cle)]


DOSSIERS_FORMAT4 = {"exercice": "exercices", "graphique": "graphiques", "construction": "constructions"}


def _json_contenu(racine, chemin, problemes):
    """Un fichier JSON de contenu/ (format 4), ou None s'il manque ou ne se lit pas."""
    complet = os.path.join(racine, "contenu", *chemin.split("/"))
    if not os.path.isfile(complet):
        problemes.append("contenu/%s manque" % chemin)
        return None
    try:
        with open(complet, encoding="utf-8") as f:
            return json.load(f)
    except (ValueError, UnicodeDecodeError) as err:
        problemes.append("contenu/%s : JSON illisible (%s)" % (chemin, err))
        return None


def format4_etape(racine, texte, entree, fichiers, problemes):
    """Format 4 : les exercices, graphiques et constructions que le texte de l'étape place.

    Le texte porte les emplacements (<div data-composant="exercice" data-cle="…">) ; les données sont dans
    contenu/exercices/<clé>.json, contenu/graphiques/<clé>.json et contenu/constructions/<clé>.json, recopiées
    telles quelles dans le paquet. Un exercice amène aussi la figure qu'il cite (`figure`, `reponse.construction`).
    C'est le contrôle de la plateforme (lire_paquet) qui valide leur contenu."""
    places = _inspecter(texte, "etape").emplacements
    declares = {"exercices": [], "graphiques": [], "constructions": []}
    savoirs = []

    def ajouter(dossier, cle):
        if any(d["cle"] == cle for d in declares[dossier]):
            return None
        chemin = "%s/%s.json" % (dossier, cle)
        donnees = _json_contenu(racine, chemin, problemes)
        if donnees is None:
            return None
        fichiers[chemin] = (json.dumps(donnees, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
        declares[dossier].append({"cle": cle, "fichier": chemin})
        return donnees

    for genre in ("graphique", "construction"):
        for cle in places[genre]:
            ajouter(DOSSIERS_FORMAT4[genre], cle)
    for cle in places["exercice"]:
        x = ajouter("exercices", cle)
        if not isinstance(x, dict):
            continue
        if x.get("savoir_faire") and x["savoir_faire"] not in savoirs:
            savoirs.append(x["savoir_faire"])
        reponse = x.get("reponse") if isinstance(x.get("reponse"), dict) else {}
        if reponse.get("type") == "construction" and isinstance(reponse.get("construction"), str):
            ajouter("constructions", reponse["construction"])
        elif isinstance(x.get("figure"), str) and x["figure"]:
            for dossier in ("graphiques", "constructions"):
                if os.path.isfile(os.path.join(racine, "contenu", dossier, x["figure"] + ".json")):
                    ajouter(dossier, x["figure"])
                    break
    for dossier, liste in declares.items():
        if liste:
            entree[dossier] = liste
    if savoirs:
        entree["savoir_faire"] = savoirs


def fabriquer(depot):
    """Construit le paquet en mémoire. Renvoie (Paquet, résultat des contrôles) ; lève ErreurConstruction.

    Rien n'est écrit."""
    site = Site(depot)
    resultat = V.controler(site, rendre_pages(site))
    erreur = resultat.erreur()
    if erreur:
        raise erreur
    g = depot.reglages
    pbs = manquants(g)
    if pbs:
        raise ErreurConstruction("Réglages du paquet", pbs)

    rendu = RenduFragment(g.noms_temps, site.dossier_videos, g.url, g.macros)
    fichiers, parties = {}, []
    # Format 4 (facultatif) : contenu/savoir_faire.json = [{"cle", "titre"}] ; contenu/rattrapages.json =
    # {"clé de l'étape de rattrapage": "clé de l'évaluation"}.
    ignores = []
    savoir_faire = _json_contenu(depot.racine, "savoir_faire.json", ignores) or []
    rattrapages = _json_contenu(depot.racine, "rattrapages.json", ignores) or {}
    if not isinstance(rattrapages, dict):
        raise ErreurConstruction("Paquet", ["contenu/rattrapages.json doit être un objet {étape: évaluation}"])
    for p in depot.parcours.parties:
        etapes = []
        for e in p.etapes:
            if not e.publiee:
                continue
            fichier = "etapes/%s.html" % e.id
            texte = rendu.etape(e)
            fichiers[fichier] = texte.encode("utf-8")
            # Dans l'ordre où les élèves les rencontrent (l'ordre de rendu n'est pas celui de la page).
            rendu.evaluations.sort(key=lambda ev: texte.index('data-cle="%s"' % ev[0]))
            entree = {"cle": e.id, "titre": e.titre, "fichier": fichier, "acces": e.acces, "duree_min": e.minutes}
            if rendu.evaluations:  # format 2 : les QCM de l'étape, en données
                entree["evaluations"] = []
                for cle, donnees in rendu.evaluations:
                    chemin_ev = "evaluations/%s.json" % cle
                    fichiers[chemin_ev] = (json.dumps(donnees, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
                    entree["evaluations"].append({"cle": cle, "fichier": chemin_ev})
            format4_etape(depot.racine, texte, entree, fichiers, rendu.problemes)
            if e.id in rattrapages:
                entree["rattrapage_de"] = rattrapages[e.id]
            etapes.append(entree)
        if etapes:
            if p.cle:   # parcours migré (lot 4) : la clé et le titre d'origine
                parties.append({"cle": p.cle, "titre": p.titre, "etapes": etapes})
            else:
                parties.append({"cle": cle_partie(g.nom_partie, p.num),
                                "titre": "%s %s · %s" % (g.nom_partie, p.num, p.titre), "etapes": etapes})
    if rendu.problemes:
        raise ErreurConstruction("Paquet", rendu.problemes)
    if not parties:
        raise ErreurConstruction("Paquet", ["aucune étape publiée : le paquet serait vide (la plateforme exige au "
                                            "moins une partie et une étape)"])

    infos = {"slug": g.slug, "titre": g.titre_long, "matiere": g.matiere, "cycle": g.cycle}
    if g.description:
        infos["description"] = g.description
    infos["theme"] = g.theme  # format 3 (lot 3) : le catalogue « Mes cours »
    if g.niveau:
        infos["niveau"] = g.niveau
    if g.couverture_symbole or g.couverture_couleur:
        infos["couverture"] = {"symbole": g.couverture_symbole, "couleur": g.couverture_couleur}
    manifeste = {"format": FORMAT_ACTUEL, "parcours": infos, "parties": parties}
    if savoir_faire:
        manifeste["savoir_faire"] = savoir_faire
    fichiers["manifeste.json"] = (json.dumps(manifeste, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    donnees = ecrire_zip(fichiers)

    # Le contrôle de la plateforme, tel quel : s'il refuse, on n'écrit rien.
    try:
        lu = lire_paquet(donnees)
    except PaquetInvalide as err:
        raise ErreurConstruction("Paquet refusé par le contrôle de la plateforme (moteur/controle.py)",
                                 err.problemes) from None
    laissees = sum(1 for e in depot.parcours.etapes() if not e.publiee)
    return Paquet(donnees, lu.empreinte, manifeste, laissees), resultat


def construire(racine=".", sortie=None):
    """Construit et écrit le paquet. Renvoie (Paquet, chemin du fichier, résultat des contrôles)."""
    depot = charger(racine)
    paquet, resultat = fabriquer(depot)
    chemin = os.path.abspath(sortie or os.path.join(depot.racine, DOSSIER_PAQUET, depot.reglages.slug + ".zip"))
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    with open(chemin, "wb") as f:
        f.write(paquet.donnees)
    return paquet, chemin, resultat


def resume(paquet, chemin):
    m = paquet.manifeste
    nb = sum(len(p["etapes"]) for p in m["parties"])
    lignes = ["Paquet %s (format %d) : %d partie(s), %d étape(s) publiée(s)%s"
              % (m["parcours"]["slug"], m["format"], len(m["parties"]), nb,
                 ", %d non publiée(s) laissée(s) de côté" % paquet.laissees if paquet.laissees else "")]
    for p in m["parties"]:
        lignes.append("  %s : %s" % (p["titre"], ", ".join("%s (%s)" % (e["cle"], e["acces"]) for e in p["etapes"])))
    lignes.append("Contrôle de la plateforme (lire_paquet) : accepté")
    lignes.append("%s — %s octets" % (chemin, format(len(paquet.donnees), ",").replace(",", " ")))
    lignes.append("Empreinte SHA-256 : %s" % paquet.empreinte)
    return "\n".join(lignes)
