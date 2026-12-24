"""Chapitre 2 : tests z, t, χ², p-value et intervalle de confiance."""
import numpy as np
from scipy import stats

from .base import CLAIR, ROUGE, VERT, Erreur, Resultat, dessiner, entier, matrice, liste, nombre

SIGNES = {"bilateral": "≠", "droit": ">", "gauche": "<"}


def _alpha(p):
    a = nombre(p.get("alpha", "0.05"), "α")
    if not 0 < a < 1:
        raise Erreur("α doit être entre 0 et 1 (ex. 0,05).")
    return a


def _echantillon(p):
    """Données brutes si fournies, sinon moyenne, écart-type et n."""
    if p.get("donnees", "").strip():
        x = liste(p["donnees"], "données", 2)
        return x.mean(), x.std(ddof=1), len(x)
    s = nombre(p.get("s", ""), "écart-type")
    if s <= 0:
        raise Erreur("L'écart-type doit être strictement positif.")
    return nombre(p.get("moyenne", ""), "moyenne"), s, entier(p.get("n", ""), "n", 2, 10**7)


def _courbe(d, obs, critiques, sens, nom):
    borne = max(4, abs(obs) * 1.15)
    xs = np.linspace(-borne, borne, 700)
    y = d.pdf(xs)

    def trace(ax):
        ax.plot(xs, y, color=CLAIR)
        c = critiques
        if sens in ("bilateral", "gauche"):
            ax.fill_between(xs, y, where=xs <= -c, color=ROUGE, alpha=.6)
        if sens in ("bilateral", "droit"):
            ax.fill_between(xs, y, where=xs >= c, color=ROUGE, alpha=.6)
        ax.axvline(obs, color=VERT, lw=2, label=f"{nom} observé = {obs:.3f}")
        ax.legend(frameon=False, title="Zone de rejet en rouge")
    return dessiner(trace)


def _test_moyenne(p, student):
    moyenne, s, n = _echantillon(p)
    mu0, alpha, sens = nombre(p["mu0"], "μ₀"), _alpha(p), p["sens"]
    if s == 0:
        raise Erreur("Toutes les valeurs sont identiques : le test est impossible.")
    d = stats.t(n - 1) if student else stats.norm()
    nom = "t" if student else "z"
    se = s / np.sqrt(n)
    obs = (moyenne - mu0) / se
    crit = d.ppf(1 - alpha / 2 if sens == "bilateral" else 1 - alpha)
    if sens == "bilateral":
        pval, rejet = 2 * d.sf(abs(obs)), abs(obs) > crit
    elif sens == "droit":
        pval, rejet = d.sf(obs), obs > crit
    else:
        pval, rejet = d.cdf(obs), obs < -crit
    r = Resultat()
    r.etape(f"H₀ : μ = {mu0:g}   contre   H₁ : μ {SIGNES[sens]} {mu0:g}")
    r.etape(f"Seuil α = {alpha:g}" + (f", degrés de liberté = {n - 1}" if student else ""))
    r.etape(f"{nom}e = ({moyenne:.6g} − {mu0:g}) / ({s:.6g} / √{n}) = {obs:.4f}")
    signe = {"bilateral": "±", "droit": "+", "gauche": "−"}[sens]
    r.etape(f"Valeur critique {nom}c = {signe}{crit:.3f}")
    r.mesure(f"{nom} observé", obs, f"(x̄ − μ₀) / (s / √n)")
    r.mesure(f"{nom} critique", f"{signe}{crit:.3f}")
    r.mesure("p-value", pval, "rejet si p ≤ α")
    if not student and n < 30 and p.get("donnees", "").strip():
        r.etape("Attention : n < 30 et σ estimé, le test t est plus adapté.")
    r.conclusion = (f"On rejette H₀ au seuil de {alpha:.0%} : les données soutiennent H₁." if rejet else
                    f"On ne rejette pas H₀ au seuil de {alpha:.0%} (ce qui ne prouve pas qu'elle soit vraie).")
    r.graphique = _courbe(d, obs, crit, sens, nom)
    return r


def test_z(p):
    return _test_moyenne(p, False)


def test_t(p):
    return _test_moyenne(p, True)


def intervalle(p):
    moyenne, s, n = _echantillon(p)
    alpha = _alpha(p)
    student = p.get("loi") == "student"
    q = stats.t.ppf(1 - alpha / 2, n - 1) if student else stats.norm.ppf(1 - alpha / 2)
    marge = q * s / np.sqrt(n)
    r = Resultat()
    r.mesure("Coefficient " + ("t" if student else "z"), q)
    r.mesure("Marge d'erreur", marge, "coefficient × s / √n")
    r.mesure("Borne inférieure", moyenne - marge, "x̄ − marge")
    r.mesure("Borne supérieure", moyenne + marge, "x̄ + marge")
    r.conclusion = f"IC à {1 - alpha:.0%} : [{moyenne - marge:.4f} ; {moyenne + marge:.4f}]"

    def trace(ax):
        ax.errorbar([moyenne], [0], xerr=[marge], fmt="o", color=VERT, capsize=8, lw=2)
        ax.set_yticks([])
        ax.set_xlabel("valeurs plausibles de μ")
    r.graphique = dessiner(trace, (7, 1.8))
    return r


def _khi2(r, khi, ddl, alpha, attendus):
    d = stats.chi2(ddl)
    crit, pval = d.ppf(1 - alpha), d.sf(khi)
    r.mesure("χ² observé", khi, "Σ (O − E)² / E")
    r.mesure("Degrés de liberté", ddl)
    r.mesure("χ² critique", crit)
    r.mesure("p-value", pval, "rejet si p ≤ α")
    if (attendus < 5).any():
        r.etape("Attention : au moins un effectif théorique est inférieur à 5, le test n'est pas fiable.")
    rejet = khi > crit
    xs = np.linspace(.001, max(crit * 2, khi * 1.15), 600)

    def trace(ax):
        y = d.pdf(xs)
        ax.plot(xs, y, color=CLAIR)
        ax.fill_between(xs, y, where=xs >= crit, color=ROUGE, alpha=.6)
        ax.axvline(khi, color=VERT, lw=2, label=f"χ² observé = {khi:.3f}")
        ax.set_ylim(0, np.percentile(y, 97) * 1.4)
        ax.legend(frameon=False)
    r.graphique = dessiner(trace)
    return rejet


def khi2_independance(p):
    o = matrice(p["tableau"], "Le tableau")
    if min(o.shape) < 2 or (o < 0).any() or (o.sum(0) == 0).any() or (o.sum(1) == 0).any():
        raise Erreur("Il faut au moins 2×2 effectifs positifs, sans ligne ni colonne vide.")
    alpha = _alpha(p)
    e = np.outer(o.sum(1), o.sum(0)) / o.sum()
    r = Resultat()
    r.etape("H₀ : les deux variables sont indépendantes.")
    r.tableau("Effectifs théoriques E = total ligne × total colonne / N", e)
    rejet = _khi2(r, ((o - e) ** 2 / e).sum(), (o.shape[0] - 1) * (o.shape[1] - 1), alpha, e)
    r.conclusion = "On rejette H₀ : les variables sont liées." if rejet else "On ne rejette pas H₀ : aucune preuve de lien."
    return r


def khi2_adequation(p):
    o = liste(p["observes"], "effectifs observés", 2)
    if (o < 0).any() or o.sum() == 0:
        raise Erreur("Les effectifs doivent être positifs.")
    if p.get("theoriques", "").strip():
        e = liste(p["theoriques"], "effectifs ou proportions théoriques", 2)
        if len(e) != len(o) or (e <= 0).any():
            raise Erreur("Il faut une valeur théorique positive par catégorie.")
        e = e / e.sum() * o.sum()
    else:
        e = np.full(len(o), o.sum() / len(o))
    r = Resultat()
    r.etape("H₀ : la répartition observée suit la répartition théorique.")
    r.tableau("Effectifs", [[i + 1, o[i], e[i]] for i in range(len(o))], ["Catégorie", "Observé O", "Théorique E"])
    rejet = _khi2(r, ((o - e) ** 2 / e).sum(), len(o) - 1, _alpha(p), e)
    r.conclusion = "On rejette H₀ : la répartition diffère." if rejet else "On ne rejette pas H₀."
    return r
