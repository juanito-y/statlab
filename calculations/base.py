"""Outils communs : lecture des saisies, format des résultats, graphiques."""
import io
import math
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns
from matplotlib.figure import Figure

VERT, CLAIR, GRIS, ROUGE = "#3ddc97", "#eaf6f0", "#8fa89d", "#ff8a7a"
STYLE = {
    "figure.facecolor": "none", "axes.facecolor": "none", "savefig.facecolor": "none",
    "text.color": CLAIR, "axes.labelcolor": CLAIR, "xtick.color": GRIS, "ytick.color": GRIS,
    "axes.edgecolor": "#3a5248", "grid.color": "#24382f", "axes.grid": True, "axes.axisbelow": True,
    "font.size": 10, "svg.fonttype": "none",
}


class Erreur(ValueError):
    """Erreur de saisie affichée à l'utilisateur."""


def nombre(texte, nom="valeur"):
    try:
        x = float(str(texte).strip().replace(",", "."))
    except ValueError:
        raise Erreur(f"{nom} : « {texte} » n'est pas un nombre.")
    if not math.isfinite(x) or abs(x) > 1e15:
        raise Erreur(f"{nom} : valeur hors limites.")
    return x


def entier(texte, nom="valeur", mini=0, maxi=1000):
    x = nombre(texte, nom)
    if x != int(x) or not mini <= x <= maxi:
        raise Erreur(f"{nom} doit être un entier entre {mini} et {maxi}.")
    return int(x)


def proba(texte, nom="probabilité"):
    x = nombre(texte, nom)
    if not 0 <= x <= 1:
        raise Erreur(f"{nom} doit être entre 0 et 1.")
    return x


def liste(texte, nom="valeurs", mini=1):
    """Nombres séparés par des espaces ou des points-virgules (virgule = décimale)."""
    morceaux = [m for m in re.split(r"[;\s]+", str(texte).strip()) if m]
    if len(morceaux) < mini:
        raise Erreur(f"{nom} : au moins {mini} nombre(s), séparés par des espaces.")
    if len(morceaux) > 10000:
        raise Erreur(f"{nom} : 10 000 valeurs au maximum.")
    return np.array([nombre(m, nom) for m in morceaux])


def matrice(texte, nom="matrice"):
    """Une ligne par ligne de matrice."""
    lignes = [l for l in str(texte).strip().splitlines() if l.strip()]
    if not lignes:
        raise Erreur(f"{nom} est vide.")
    rangs = [liste(l, nom) for l in lignes]
    if len({len(r) for r in rangs}) != 1:
        raise Erreur(f"{nom} : toutes les lignes doivent avoir la même longueur.")
    m = np.array(rangs)
    if max(m.shape) > 10:
        raise Erreur(f"{nom} : 10 lignes et 10 colonnes au maximum.")
    return m


def fmt(x):
    if isinstance(x, str):
        return x
    if isinstance(x, (int, np.integer)):
        return f"{int(x):,}".replace(",", " ")
    x = float(x)
    if not math.isfinite(x):
        return "indéfini"
    if abs(x) < 1e-12:
        return "0"
    if abs(x) >= 1e9 or abs(x) < 1e-4:
        return f"{x:.4e}"
    return f"{x:.4f}".rstrip("0").rstrip(".")


def fmt_tableau(m):
    return [[fmt(v) for v in ligne] for ligne in np.atleast_2d(m)]


class Resultat:
    def __init__(self):
        self.mesures, self.etapes, self.tableaux = [], [], []
        self.graphique, self.conclusion = "", ""

    def mesure(self, nom, valeur, formule=""):
        self.mesures.append({"nom": nom, "valeur": fmt(valeur), "formule": formule})

    def etape(self, texte):
        self.etapes.append(texte)

    def tableau(self, titre, lignes, entetes=None):
        self.tableaux.append({"titre": titre, "entetes": entetes or [],
                              "lignes": [[fmt(v) for v in l] for l in lignes]})

    def as_dict(self):
        return dict(vars(self))


def dessiner(trace, taille=(7, 3.6)):
    """Exécute trace(ax) et renvoie le graphique en SVG."""
    with plt.rc_context(STYLE):
        fig = Figure(figsize=taille, layout="constrained")
        ax = fig.subplots()
        trace(ax)
        sortie = io.StringIO()
        fig.savefig(sortie, format="svg", metadata={"Date": None})
    svg = sortie.getvalue()
    svg = svg[svg.index("<svg"):]
    # Identifiants uniques pour afficher plusieurs graphiques sur une page.
    prefixe = f"g{abs(hash(svg)) % 10**8}-"
    svg = re.sub(r'id="', f'id="{prefixe}', svg)
    return re.sub(r'(url\(#|href="#)', lambda m: m.group(1) + prefixe, svg)
