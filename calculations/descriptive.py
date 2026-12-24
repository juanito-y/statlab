"""Chapitre 1 : mesures de base et tendances."""
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats

from .base import CLAIR, ROUGE, VERT, Erreur, Resultat, dessiner, entier, liste


def mesures(p):
    x = liste(p["valeurs"])
    n = len(x)
    ddof = 1 if p.get("diviseur") == "n-1" else 0
    if n <= ddof:
        raise Erreur("Il faut au moins 2 valeurs avec le diviseur n-1.")
    r = Resultat()
    moyenne, mediane = x.mean(), np.median(x)
    uniques, effectifs = np.unique(x, return_counts=True)
    modes = uniques[effectifs == effectifs.max()]
    if effectifs.max() == 1 and n > 1:
        mode = "aucun"
    else:
        mode = " ; ".join(f"{m:g}" for m in modes[:10])
    var = x.var(ddof=ddof)
    d = "n − 1" if ddof else "n"
    r.mesure("Effectif", n, "n")
    r.mesure("Moyenne", moyenne, "x̄ = Σxᵢ / n")
    r.mesure("Médiane", mediane, "valeur centrale des données triées")
    r.mesure("Mode", mode, "valeur la plus fréquente")
    r.mesure("Étendue", x.max() - x.min(), "max − min")
    r.mesure("Variance", var, f"Σ(xᵢ − x̄)² / ({d})")
    r.mesure("Écart-type", np.sqrt(var), "√variance")
    r.mesure("1er quartile", np.percentile(x, 25), "25 % des valeurs en dessous")
    r.mesure("3e quartile", np.percentile(x, 75), "75 % des valeurs en dessous")
    r.etape(f"Somme : {x.sum():g}, donc moyenne = {x.sum():g} / {n} = {moyenne:.4g}.")
    r.etape(f"Somme des carrés des écarts : {((x - moyenne) ** 2).sum():.4g}, divisée par {n - ddof}.")

    def trace(ax):
        sns.histplot(x=x, ax=ax, color=VERT, alpha=.55, edgecolor="none")
        ax.axvline(moyenne, color=CLAIR, label="moyenne")
        ax.axvline(mediane, color=ROUGE, ls="--", label="médiane")
        ax.set_ylabel("Effectif")
        ax.legend(frameon=False)
    r.graphique = dessiner(trace)
    return r


def regression(p):
    y = liste(p["y"], "y", 2)
    x = liste(p["x"], "x", 2) if p.get("x", "").strip() else np.arange(1, len(y) + 1.0)
    if len(x) != len(y):
        raise Erreur("x et y doivent avoir le même nombre de valeurs.")
    if np.ptp(x) == 0:
        raise Erreur("x doit contenir au moins deux valeurs différentes.")
    fit = stats.linregress(x, y)
    r = Resultat()
    r.mesure("Pente a", fit.slope, "cov(x, y) / var(x)")
    r.mesure("Ordonnée à l'origine b", fit.intercept, "ȳ − a·x̄")
    r.mesure("Coefficient de corrélation", fit.rvalue if np.ptp(y) else "indéfini", "r")
    r.mesure("R²", fit.rvalue ** 2 if np.ptp(y) else "indéfini", "part de variance expliquée")
    sens = "à la hausse" if fit.slope > 0 else "à la baisse" if fit.slope < 0 else "stable"
    r.conclusion = f"Tendance {sens} : y = {fit.slope:.4g}·x + {fit.intercept:.4g}."

    def trace(ax):
        sns.scatterplot(x=x, y=y, ax=ax, color=CLAIR)
        bornes = np.array([x.min(), x.max()])
        ax.plot(bornes, fit.intercept + fit.slope * bornes, color=VERT, lw=2)
    r.graphique = dessiner(trace)
    return r


def moyenne_mobile(p):
    y = liste(p["y"], "valeurs", 2)
    k = entier(p["fenetre"], "La fenêtre", 2, len(y))
    lisse = pd.Series(y).rolling(k).mean()
    r = Resultat()
    r.tableau("Série lissée", [[i + 1, y[i], "" if np.isnan(v) else v] for i, v in enumerate(lisse[:200])],
              ["Rang", "Valeur", f"Moyenne sur {k}"])

    def trace(ax):
        t = np.arange(1, len(y) + 1)
        ax.plot(t, y, color=CLAIR, alpha=.5, marker="o", ms=4, label="valeurs")
        ax.plot(t, lisse, color=VERT, lw=2.5, label=f"moyenne mobile ({k})")
        ax.legend(frameon=False)
    r.graphique = dessiner(trace)
    return r
