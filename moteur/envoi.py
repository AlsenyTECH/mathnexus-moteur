"""Lot 7 : `moteur envoyer` — envoyer un paquet à l'API d'import de la plateforme (nouvelle version en brouillon).

La clé de déploiement est lue dans la variable d'environnement MATHNEXUS_CLE_DEPLOIEMENT (secret GitHub), jamais
en argument (elle finirait dans les journaux). La plateforme n'en garde que l'empreinte (CLE_DEPLOIEMENT_SHA256).
Réponses : 201 nouvelle version en brouillon ; 409 paquet identique à une version déjà importée (rien à faire) ;
400 paquet refusé (problèmes affichés) ; 401/403 clé refusée.
"""
import json
import os
import secrets
import urllib.error
import urllib.request

CHEMIN = "/api/admin/contenus/import/"


def _multipart(nom_fichier, octets):
    frontiere = "----mathnexus" + secrets.token_hex(12)
    debut = ('--%s\r\nContent-Disposition: form-data; name="paquet"; filename="%s"\r\n'
             "Content-Type: application/zip\r\n\r\n" % (frontiere, nom_fichier)).encode()
    return debut + octets + ("\r\n--%s--\r\n" % frontiere).encode(), "multipart/form-data; boundary=" + frontiere


def envoyer(chemin_paquet, api, cle):
    """Renvoie (code HTTP, réponse JSON)."""
    with open(chemin_paquet, "rb") as f:
        corps, type_ = _multipart(os.path.basename(chemin_paquet), f.read())
    requete = urllib.request.Request(api.rstrip("/") + CHEMIN, data=corps, method="POST", headers={
        "Content-Type": type_, "Authorization": "Cle-Deploiement " + cle, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(requete, timeout=120) as r:  # noqa: S310 (adresse donnée par le dépôt)
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as err:
        try:
            return err.code, json.loads(err.read() or b"{}")
        except ValueError:
            return err.code, {}
