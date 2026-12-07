"""Lot 7 : `moteur envoyer`, contre un vrai petit serveur HTTP local qui joue l'API d'import."""
import hashlib
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from moteur.cli import principal

CLE = "cle-de-test-du-moteur"


class FausseApi(BaseHTTPRequestHandler):
    recus = []

    def do_POST(self):
        corps = self.rfile.read(int(self.headers["Content-Length"]))
        FausseApi.recus.append((self.path, self.headers["Authorization"], self.headers["Content-Type"], corps))
        bonne = hashlib.sha256(self.headers["Authorization"].split(" ", 1)[1].encode()).hexdigest() == \
            hashlib.sha256(CLE.encode()).hexdigest()
        code, reponse = (201, {"parcours": "exemple", "numero": 2, "nombre_etapes": 3}) if bonne else (403, {"detail": "Clé refusée."})
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(reponse).encode())

    def log_message(self, *args):
        pass


@pytest.fixture
def api():
    serveur = HTTPServer(("127.0.0.1", 0), FausseApi)
    fil = threading.Thread(target=serveur.serve_forever, daemon=True)
    fil.start()
    FausseApi.recus = []
    yield "http://127.0.0.1:%d" % serveur.server_port
    serveur.shutdown()


def test_envoi_en_brouillon(api, tmp_path, monkeypatch, capsys):
    paquet = tmp_path / "p.zip"
    paquet.write_bytes(b"PK\x03\x04 paquet")
    monkeypatch.setenv("MATHNEXUS_CLE_DEPLOIEMENT", CLE)
    assert principal(["envoyer", str(paquet), "--api", api]) == 0
    chemin, autorisation, type_, corps = FausseApi.recus[0]
    assert chemin == "/api/admin/contenus/import/" and autorisation == "Cle-Deploiement " + CLE
    assert type_.startswith("multipart/form-data; boundary=") and b'name="paquet"' in corps and b"PK\x03\x04 paquet" in corps
    assert "brouillon" in capsys.readouterr().out
    assert CLE not in capsys.readouterr().out


def test_sans_cle_rien_n_est_envoye(api, tmp_path, monkeypatch):
    monkeypatch.delenv("MATHNEXUS_CLE_DEPLOIEMENT", raising=False)
    (tmp_path / "p.zip").write_bytes(b"x")
    assert principal(["envoyer", str(tmp_path / "p.zip"), "--api", api]) == 1 and FausseApi.recus == []


def test_cle_refusee(api, tmp_path, monkeypatch):
    monkeypatch.setenv("MATHNEXUS_CLE_DEPLOIEMENT", "mauvaise")
    (tmp_path / "p.zip").write_bytes(b"x")
    assert principal(["envoyer", str(tmp_path / "p.zip"), "--api", api]) == 1
