"""Lot 8 (M5) : la sortie PDF au style maison (mathnexus.sty), depuis le même contenu que le site et le paquet."""
import os
import shutil
import subprocess

import pytest

from moteur.cli import principal
from moteur.importer import importer
from moteur.sorties.latex import echapper, html_vers_latex

EXEMPLE = os.path.join(os.path.dirname(__file__), "exemple")
PAQUETS = os.path.join(os.path.dirname(__file__), "paquets_initiaux")
XELATEX = shutil.which("xelatex")


def test_echappement_hors_formules():
    assert echapper("50 % & #1 _x_ {a} ~ ^ \\") == r"50 \% \& \#1 \_x\_ \{a\} \textasciitilde{} \textasciicircum{} \textbackslash{}"
    assert html_vers_latex(r"<p>Si \(x<2\) et 10 % de $a_n$</p>") == "\n\n" + r"Si \(x<2\) et 10 \% de $a_n$" + "\n\n"


def test_symboles_du_texte_en_mode_mathematique():
    assert html_vers_latex("<p>∀ x ∈ ℝ</p>").strip() == r"$∀$ x $∈$ $ℝ$"


def test_balises_courantes():
    t = html_vers_latex('<h3>Titre</h3><p><strong>gras</strong>, <em>pente</em>, <code>x_1</code>.</p>'
                        '<ul><li>un</li><li>deux</li></ul><ol><li>a</li></ol>'
                        '<details><summary>Correction</summary><p>ok</p></details>'
                        '<a href="https://ex.fr/a_b#c">lien</a><script>alert(1)</script><svg><text>x</text></svg>')
    assert r"\textbf{gras}" in t and r"\emph{pente}" in t and r"\texttt{x\_1}" in t
    assert r"\begin{itemize}" in t and t.count(r"\item") == 3 and r"\begin{enumerate}" in t
    assert r"\begin{mnsolution}{Correction}" in t and r"\href{https://ex.fr/a_b\#c}{lien}" in t
    assert "alert" not in t and "figure" in t.lower()


def test_tableau():
    t = html_vers_latex("<table><tr><th>n</th><th>2n</th></tr><tr><td>1</td><td>2</td></tr></table>")
    assert r"\begin{tabular}{|l|l|}" in t and r"\textbf{n} & \textbf{2n} \\" in t and r"1 & 2 \\" in t


def test_tex_seulement(tmp_path):
    assert principal(["pdf", "--dossier", EXEMPLE, "--sortie", str(tmp_path), "--tex"]) == 0
    tex = (tmp_path / "exemple-moteur.tex").read_text(encoding="utf-8")
    assert r"\usepackage{mathnexus}" in tex and r"\section{" in tex and r"\subsection{" in tex
    assert (tmp_path / "mathnexus.sty").exists()


@pytest.mark.skipif(not XELATEX, reason="XeLaTeX absent (installé dans la tâche CI « pdf »)")
@pytest.mark.parametrize("source", ["exemple", "nombres-complexes.zip", "mcs-fondements-niveau-3.zip"])
def test_pdf_compile(source, tmp_path):
    dossier = EXEMPLE
    if source.endswith(".zip"):
        dossier = str(tmp_path / "parcours")
        with open(os.path.join(PAQUETS, source), "rb") as f:
            importer(f.read(), dossier, url="https://alsenytech.github.io/x/", theme="Essais")
    sortie = tmp_path / "pdf"
    assert principal(["pdf", "--dossier", dossier, "--sortie", str(sortie)]) == 0
    pdf = next(sortie.glob("*.pdf"))
    assert pdf.read_bytes()[:5] == b"%PDF-"
    if shutil.which("pdfinfo"):
        pages = int(next(l for l in subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True).stdout.splitlines()
                         if l.startswith("Pages:")).split()[1])
        assert pages >= 2
