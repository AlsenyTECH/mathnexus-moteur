"""Lot 8 (M5) : la sortie PDF, au style maison (modele/latex/mathnexus.sty), depuis le même contenu.

Le cours est fait de briques (blocs) et de HTML : chaque brique a son rendu LaTeX, et le HTML passe par un petit
convertisseur (html.parser) qui garde les formules telles quelles et échappe le reste. Ce qui n'existe qu'en
ligne (vidéo, atelier, animation) est signalé par une mention. Seules les étapes publiées sortent.

Compilation : XeLaTeX (polices Unicode, aucune dépendance Python) ; sans XeLaTeX, `moteur pdf --tex` écrit le
.tex et le style, à compiler ailleurs (MiKTeX sous Windows).
"""
import dataclasses
import os
import re
import shutil
import subprocess
from html.parser import HTMLParser

from .. import blocs as B

STYLE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "modele", "latex", "mathnexus.sty")
_SPECIAUX = {"\\": r"\textbackslash{}", "{": r"\{", "}": r"\}", "%": r"\%", "&": r"\&", "#": r"\#", "_": r"\_",
             "$": r"\$", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}
_MATHS = re.compile(r"(\\\(.*?\\\)|\\\[.*?\\\]|\$\$.*?\$\$|\$[^$]+?\$)", re.S)
_BOITES = {"retenir": "À retenir", "methode": "Méthode", "demo": "Démonstration", "preuve": "Preuve",
           "prof": "Le conseil", "master": "Pour aller plus loin", "examen": "À l'examen", "a-toi": "À toi",
           "definition": "Définition", "propriete": "Propriété", "theoreme": "Théorème", "exemple": "Exemple",
           "remarque": "Remarque", "attention": "Attention"}
_IGNORER = {"script", "style", "svg", "canvas", "button", "input", "select", "textarea", "template", "noscript",
            "iframe", "video", "audio", "math"}


def echapper(texte):
    return "".join(_SPECIAUX.get(c, c) for c in texte)


# Symboles mathématiques écrits dans le texte (∀, ℝ, →, 𝔽, grec…) : la police du texte ne les a pas, la police
# mathématique (Latin Modern Math) si ; on les passe en mode mathématique.
_SYMBOLES = re.compile("([\u0370-\u03ff\u2070-\u209f\u2100-\u214f\u2190-\u22ff\u27c0-\u27ef\u2980-\u2aff"
                       "\U0001d400-\U0001d7ff]+)")


def _texte(texte):
    """Échappe le texte en gardant les formules (\\( \\), \\[ \\], $ $, $$ $$) telles quelles."""
    morceaux = _MATHS.split(texte)
    return "".join(m if i % 2 else _SYMBOLES.sub(r"$\1$", echapper(m)) for i, m in enumerate(morceaux))


def colonnes(cellules):
    """Colonnes d'un tableau : « l » s'il est étroit ; sinon des largeurs proportionnelles au texte, retour à la
    ligne compris, pour ne jamais déborder de la page."""
    n = len(cellules[0])
    longueurs = [max(3, max(len(re.sub(r"\\[a-z]+|[{}$]", "", l[i])) for l in cellules)) for i in range(n)]
    if sum(longueurs) <= 70:
        return "|".join("l" * n)
    total = sum(min(x, 60) for x in longueurs)
    return "|".join(r">{\raggedright\arraybackslash}p{%.2f\linewidth}" % (0.94 * min(x, 60) / total - 0.02)
                    for x in longueurs)


class _Convertisseur(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.sortie, self.fermetures, self.ignore = [], [], 0
        self.pre = 0
        self.tableau = None   # [lignes] pendant un <table>, chaque ligne = [cellules]
        self.tampon = []      # le texte arrive en morceaux : on l'assemble avant d'y chercher les formules

    def vider(self):
        if self.tampon:
            texte = "".join(self.tampon)
            self.tampon = []
            self._ajouter(texte if self.pre else _texte(re.sub(r"\s+", " ", texte)))

    def ecrire(self, s):
        self.vider()
        self._ajouter(s)

    def _ajouter(self, s):
        if self.tableau is not None and self.tableau and self.tableau[-1] is not None and self.tableau[-1]:
            self.tableau[-1][-1].append(s)
        else:
            self.sortie.append(s)

    def handle_starttag(self, tag, attrs):
        self.vider()
        a = dict(attrs)
        classes = (a.get("class") or "").split()
        if self.ignore or tag in _IGNORER:
            if tag in _IGNORER:
                if self.ignore == 0 and tag in ("svg", "canvas", "video", "iframe"):
                    self.ecrire(r"\mnenligne{Figure ou média}")
                self.ignore += 1 if tag not in ("input", "br") else 0
            return
        fin = ""
        if tag == "p":
            self.ecrire("\n\n"); fin = "\n\n"
            if "lab" in classes:
                self.ecrire(r"\textbf{\sffamily "); fin = "}\n\n"
        elif tag in ("strong", "b"):
            self.ecrire(r"\textbf{"); fin = "}"
        elif tag in ("em", "i"):
            self.ecrire(r"\emph{"); fin = "}"
        elif tag in ("code", "kbd", "samp"):
            if not self.pre:
                self.ecrire(r"\texttt{"); fin = "}"
        elif tag == "sup":
            self.ecrire(r"\textsuperscript{"); fin = "}"
        elif tag == "sub":
            self.ecrire(r"\textsubscript{"); fin = "}"
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.ecrire("\n\n" + r"\paragraph*{"); fin = "}\n"
        elif tag == "ul":
            self.ecrire("\n" + r"\begin{itemize}" + "\n"); fin = "\n" + r"\end{itemize}" + "\n"
        elif tag == "ol":
            self.ecrire("\n" + r"\begin{enumerate}" + "\n"); fin = "\n" + r"\end{enumerate}" + "\n"
        elif tag == "li":
            self.ecrire("\n" + r"\item "); fin = ""
        elif tag == "br":
            self.ecrire("\n\n"); return
        elif tag == "hr":
            self.ecrire("\n\n" + r"\noindent\rule{\linewidth}{0.3pt}" + "\n\n"); return
        elif tag == "img":
            self.ecrire(r"\mnenligne{Figure}"); return
        elif tag == "a":
            href = a.get("href") or ""
            if href.startswith(("http://", "https://")):
                self.ecrire(r"\href{%s}{" % href.replace("\\", "/").replace("%", r"\%").replace("#", r"\#")); fin = "}"
        elif tag == "blockquote":
            self.ecrire("\n" + r"\begin{quote}" + "\n"); fin = "\n" + r"\end{quote}" + "\n"
        elif tag == "pre":
            self.pre += 1
            self.ecrire("\n" + r"\begin{verbatim}" + "\n"); fin = "\n" + r"\end{verbatim}" + "\n"
        elif tag == "details":
            self.ecrire("\n" + r"\begin{mnsolution}{"); fin = "\n" + r"\end{mnsolution}" + "\n"
            self.fermetures.append(("details", fin, "titre"))
            return
        elif tag == "summary":
            fin = "}\n"
        elif tag == "table":
            self.tableau = []
            fin = None
        elif tag == "tr" and self.tableau is not None:
            self.tableau.append([]); fin = None
        elif tag in ("td", "th") and self.tableau is not None and self.tableau:
            self.tableau[-1].append([]); fin = None
            if tag == "th":
                self.tableau[-1][-1].append(r"\textbf{"); fin = "}"
        elif tag in ("div", "section", "article", "aside", "figure"):
            boite = next((_BOITES[c] for c in classes if c in _BOITES), None)
            if boite:
                self.ecrire("\n" + r"\begin{mnboite}{%s}" % boite + "\n"); fin = "\n" + r"\end{mnboite}" + "\n"
            elif "exo" in classes:
                self.ecrire("\n\n" + r"\medskip" + "\n"); fin = "\n\n"
        self.fermetures.append((tag, fin, None))

    def handle_endtag(self, tag):
        self.vider()
        if tag in _IGNORER:
            if self.ignore:
                self.ignore -= 1
            return
        if self.ignore:
            return
        if tag == "table" and self.tableau is not None:
            lignes = [l for l in self.tableau if l]
            self.tableau = None
            self._fermer_jusqua("table")
            if lignes:
                n = max(len(l) for l in lignes)
                cellules = [["".join(c).strip() for c in l + [[]] * (n - len(l))] for l in lignes]
                corps = "\n".join(" & ".join(l) + r" \\ \hline" for l in cellules)
                self.ecrire("\n\n" + r"\begin{center}\small\begin{tabular}{|%s|}\hline" % colonnes(cellules) + "\n" + corps
                            + "\n" + r"\end{tabular}\end{center}" + "\n\n")
            return
        if tag == "summary":
            # le titre de la boîte est écrit : on ouvre son contenu
            self._fermer_jusqua("summary")
            return
        if tag == "pre":
            self.pre = max(0, self.pre - 1)
        self._fermer_jusqua(tag)

    def _fermer_jusqua(self, tag):
        for i in range(len(self.fermetures) - 1, -1, -1):
            if self.fermetures[i][0] == tag:
                for t, fin, etat in reversed(self.fermetures[i:]):
                    if t == "details" and etat == "titre":   # <details> sans <summary>
                        self.ecrire("Correction}")
                    if fin:
                        self.ecrire(fin)
                del self.fermetures[i:]
                if tag == "summary":
                    for j in range(len(self.fermetures) - 1, -1, -1):
                        if self.fermetures[j][0] == "details":
                            self.fermetures[j] = ("details", self.fermetures[j][1], None)
                            break
                return

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in ("br", "hr", "img", "input"):
            self.handle_endtag(tag)

    def handle_data(self, data):
        if not self.ignore:
            self.tampon.append(data)

    def resultat(self):
        self.vider()
        self._fermer_jusqua(self.fermetures[0][0]) if self.fermetures else None
        return "".join(self.sortie)


def html_vers_latex(html):
    c = _Convertisseur()
    c.feed(html)
    c.close()
    return re.sub(r"\n{3,}", "\n\n", c.resultat())


class RenduLatex:
    def __init__(self, noms_temps):
        self.noms_temps = noms_temps

    def __call__(self, noeud):
        if noeud is None or noeud == "":
            return ""
        if isinstance(noeud, str):
            return html_vers_latex(noeud)
        if isinstance(noeud, (list, tuple)):
            return "".join(self(x) for x in noeud)
        nom = "rendu_" + type(noeud).__name__
        if hasattr(self, nom):
            return getattr(self, nom)(noeud)
        return "".join(self(e) for e in B.enfants(noeud))   # repli : le contenu, dans l'ordre

    def _boite(self, titre, corps):
        return "\n" + r"\begin{mnboite}{%s}" % _texte(titre) + "\n" + self(corps) + "\n" + r"\end{mnboite}" + "\n"

    def _solution(self, titre, corps):
        if not corps:
            return ""
        return "\n" + r"\begin{mnsolution}{%s}" % titre + "\n" + self(corps) + "\n" + r"\end{mnsolution}" + "\n"

    def rendu_QuatreTemps(self, e):
        sortie = [self(e.entree)]
        for nom, corps in zip(self.noms_temps, (e.comprendre, e.demontrer, e.implementer, e.exercer)):
            if corps:
                sortie.append("\n" + r"\subsubsection*{%s}" % _texte(nom) + "\n" + self(corps))
        sortie += [self(e.sortie), self._boite("À retenir", e.retenir) if e.retenir else ""]
        return "".join(sortie)

    def rendu_Retenir(self, b):
        return self._boite(b.label, b.corps)

    def rendu_Demo(self, b):
        return self._boite(b.label, b.corps)

    rendu_Prof = rendu_Master = rendu_Examen = rendu_Demo

    def rendu_Methode(self, b):
        items = "".join("\n" + r"\item " + self(x) for x in b.etapes)
        return self._boite("Méthode : " + (b.titre if isinstance(b.titre, str) else ""),
                           [r"\begin{enumerate}" + items + "\n" + r"\end{enumerate}"]) if False else (
            "\n" + r"\begin{mnboite}{Méthode}" + "\n" + self(b.titre) + "\n" + r"\begin{enumerate}" + items
            + "\n" + r"\end{enumerate}" + "\n" + r"\end{mnboite}" + "\n")

    def rendu_ARetenir(self, b):
        items = "".join("\n" + r"\item " + self(x) for x in b.lignes)
        return "\n" + r"\begin{mnboite}{À retenir}\begin{itemize}" + items + "\n" + r"\end{itemize}\end{mnboite}" + "\n"

    def rendu_AToi(self, b):
        return self._boite("À toi", b.enonce) + self._solution("Solution", b.solution)

    def rendu_Preuve(self, b):
        etapes = "".join("\n" + r"\item " + self(x) for x in b.etapes)
        return (self._boite(b.enonce_label if isinstance(b.enonce_label, str) else "Énoncé", b.enonce)
                + "\n" + r"\textbf{Idée.} " + self(b.idee)
                + ("\n" + r"\begin{enumerate}" + etapes + "\n" + r"\end{enumerate}" if b.etapes else "")
                + self._solution("Preuve complète", b.complete))

    def rendu_Exercice(self, b):
        tete = r"\paragraph*{Exercice %s}" % _texte(str(b.n)) + (" ({\\small %s})" % _texte(str(b.niveau)) if b.niveau else "")
        return ("\n\n" + tete + "\n" + self(b.enonce) + self._solution("Indice", getattr(b, "indice", None))
                + self._solution("Correction", b.correction) + (self(b.remarque) if b.remarque else ""))

    rendu_Exo = rendu_Exercice

    def rendu_Qcm(self, b):
        sortie, reponses = ["\n" + r"\begin{enumerate}"], []
        for i, q in enumerate(b.questions, start=1):
            options = "".join("\n" + r"\item " + self(o) for o in q.options)
            sortie.append("\n" + r"\item " + self(q.enonce) + "\n" + r"\begin{enumerate}[label=(\alph*)]" + options
                          + "\n" + r"\end{enumerate}")
            reponses.append(r"\textbf{%d.} (%s) " % (i, "abcdefghij"[q.bonne]) + self(q.explication))
        sortie.append("\n" + r"\end{enumerate}" + "\n")
        titre = "Test d'entrée" if b.role == "entree" else "Test de sortie" if b.role == "sortie" else "QCM"
        return (r"\paragraph*{%s}" % titre + "".join(sortie)
                + self._solution("Réponses", ["\n\n".join(reponses)]))

    def rendu_Code(self, b):
        return ("\n" + (r"\textbf{%s}" % self(b.titre).strip() if b.titre else "") + "\n" + r"\begin{verbatim}" + "\n"
                + b.src.rstrip() + "\n" + r"\end{verbatim}" + "\n")

    def rendu_Tableau(self, b):
        cellules = [[r"\textbf{%s}" % self(x).strip() for x in b.entetes]] + [[self(x).strip() for x in l] for l in b.lignes]
        lignes = [" & ".join(l) for l in cellules]
        return ("\n" + r"\begin{center}\small\begin{tabular}{|%s|}\hline" % colonnes(cellules) + "\n"
                + "\n".join(l + r" \\ \hline" for l in lignes) + "\n" + r"\end{tabular}\end{center}" + "\n")

    def rendu_Video(self, b):
        return r"\mnenligne{Vidéo}" + (self(b.legende) if b.legende else "")

    def rendu_VideoAttente(self, b):
        return r"\mnenligne{Vidéo à venir}"

    def rendu_Atelier(self, b):
        return (self._boite("Atelier", b.consigne) + "\n" + r"\begin{verbatim}" + "\n" + (b.depart or "").rstrip()
                + "\n" + r"\end{verbatim}" + "\n" + self._solution("Corrigé", b.corrige) + r"\mnenligne{Atelier interactif}")

    def rendu_Animateur(self, b):
        return r"\mnenligne{Animation}" + (self(b.legende) if b.legende else "")

    def rendu_Mesure(self, b):
        return self._boite("Mesure", b.consigne) + r"\mnenligne{Mesure interactive}"

    def rendu_SageAtelier(self, b):
        return self._boite("Atelier", b.consigne) + r"\mnenligne{Atelier interactif}"


def document(depot):
    g, parcours = depot.reglages, depot.parcours
    rendu = RenduLatex(g.noms_temps)
    corps = []
    for p in parcours.parties:
        etapes = [e for e in p.etapes if e.publiee]
        if not etapes:
            continue
        titre = p.titre if p.cle else "%s %s · %s" % (g.nom_partie, p.num, p.titre)
        corps.append("\n" + r"\section{%s}" % _texte(titre) + "\n")
        if p.resume:
            corps.append(_texte(p.resume) + "\n")
        for e in etapes:
            corps.append("\n" + r"\subsection{%s}" % _texte(e.titre) + "\n")
            if e.objectif or e.minutes:
                corps.append(r"\mnobjectif{%s}{%s}" % (_texte(e.objectif or ""), "%d min" % e.minutes if e.minutes else "") + "\n")
            corps.append(rendu(e.corps))
    sous = r"\\[0.6em]\large %s" % _texte(g.sous_titre) if g.sous_titre else ""
    return "\n".join([
        r"\documentclass[11pt]{article}",
        r"\usepackage{mathnexus}",
        r"\renewcommand{\mnparcours}{%s}" % _texte(g.titre),
        r"\title{\sffamily\bfseries\color{mnencre}%s%s}" % (_texte(g.titre_long or g.titre), sous),
        r"\author{%s}" % _texte(g.auteur or "MathNexus"),
        r"\date{}",
        r"\begin{document}",
        r"\maketitle",
        (_texte(g.description) + "\n\n" if g.description else "") + r"\tableofcontents",
        r"\newpage",
        "".join(corps),
        r"\end{document}",
        "",
    ])


def construire(depot, sortie, compiler=True):
    """Écrit <slug>.tex et mathnexus.sty dans `sortie`, puis compile (deux passes, pour la table des matières).
    Renvoie le chemin du PDF, ou du .tex si `compiler` est faux. Lève RuntimeError si XeLaTeX manque ou échoue."""
    os.makedirs(sortie, exist_ok=True)
    nom = depot.reglages.slug or "parcours"
    tex = os.path.join(sortie, nom + ".tex")
    with open(tex, "w", encoding="utf-8", newline="\n") as f:
        f.write(document(depot))
    shutil.copyfile(STYLE, os.path.join(sortie, "mathnexus.sty"))
    if not compiler:
        return tex
    xelatex = shutil.which("xelatex")
    if not xelatex:
        raise RuntimeError("XeLaTeX introuvable : %s est écrit, compile-le avec « xelatex %s.tex » (MiKTeX sous "
                           "Windows), ou relance avec --tex." % (tex, nom))
    for _ in range(2):
        r = subprocess.run([xelatex, "-interaction=nonstopmode", "-halt-on-error", nom + ".tex"], cwd=sortie,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0:
            fin = "\n".join(r.stdout.splitlines()[-25:])
            raise RuntimeError("XeLaTeX a échoué (journal : %s.log) :\n%s" % (os.path.join(sortie, nom), fin))
    return os.path.join(sortie, nom + ".pdf")
