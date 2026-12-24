"""Chapitre 1 : probabilités discrètes, conditionnelles et lois."""
import numpy as np
from scipy import stats

from .base import CLAIR, GRIS, ROUGE, VERT, Erreur, Resultat, dessiner, entier, liste, nombre, proba


def equiprobable(p):
    total = entier(p["total"], "card(Ω)", 1, 10**9)
    favorables = entier(p["favorables"], "card(A)", 0, total)
    r = Resultat()
    r.mesure("P(A)", favorables / total, "card(A) / card(Ω)")
    r.mesure("P(A′)", 1 - favorables / total, "1 − P(A)")
    return r


def evenements(p):
    a, b, ab = proba(p["pa"], "P(A)"), proba(p["pb"], "P(B)"), proba(p["pab"], "P(A∩B)")
    if ab > min(a, b) + 1e-12 or a + b - ab > 1 + 1e-12:
        raise Erreur("Valeurs incohérentes : vérifie P(A∩B).")
    r = Resultat()
    r.mesure("P(A∪B)", a + b - ab, "P(A) + P(B) − P(A∩B)")
    r.mesure("P(A|B)", ab / b if b else "indéfini", "P(A∩B) / P(B)")
    r.mesure("P(B|A)", ab / a if a else "indéfini", "P(A∩B) / P(A)")
    r.mesure("P(A′)", 1 - a, "1 − P(A)")
    r.mesure("P((A∪B)′)", max(0, 1 - (a + b - ab)), "1 − P(A∪B)")
    r.mesure("P((A∩B)′)", 1 - ab, "1 − P(A∩B)")
    r.conclusion = "A et B sont indépendants." if np.isclose(ab, a * b) else "A et B ne sont pas indépendants."
    return r


def bayes(p):
    priors = liste(p["priors"], "P(Bᵢ)")
    vraisemblances = liste(p["vraisemblances"], "P(A|Bᵢ)")
    if len(priors) != len(vraisemblances):
        raise Erreur("Il faut autant de P(A|Bᵢ) que de P(Bᵢ).")
    if ((priors < 0) | (priors > 1) | (vraisemblances < 0) | (vraisemblances > 1)).any():
        raise Erreur("Les probabilités doivent être entre 0 et 1.")
    if not np.isclose(priors.sum(), 1, atol=1e-6):
        raise Erreur(f"Les Bᵢ forment une partition : la somme des P(Bᵢ) doit faire 1 (ici {priors.sum():g}).")
    produit = priors * vraisemblances
    pa = produit.sum()
    if pa == 0:
        raise Erreur("P(A) = 0, la formule de Bayes ne s'applique pas.")
    r = Resultat()
    r.mesure("P(A)", pa, "Σ P(A|Bᵢ)·P(Bᵢ)  (probabilité totale)")
    r.tableau("Théorème de Bayes", [[f"B{i+1}", priors[i], vraisemblances[i], produit[i], produit[i] / pa]
                                    for i in range(len(priors))],
              ["Événement", "P(Bᵢ)", "P(A|Bᵢ)", "P(A∩Bᵢ)", "P(Bᵢ|A)"])
    return r


def _loi(p):
    """Renvoie (loi scipy, discrète ?, formule, support à dessiner)."""
    loi = p["loi"]
    a, b = p.get("a", ""), p.get("b", "")
    if loi == "bernoulli":
        q = proba(a, "p")
        return stats.bernoulli(q), True, "P(X=k) = pᵏ(1−p)¹⁻ᵏ", np.array([0, 1])
    if loi == "binomiale":
        n, q = entier(a, "n", 1, 1000), proba(b, "p")
        return stats.binom(n, q), True, "P(X=k) = C(n,k) pᵏ(1−p)ⁿ⁻ᵏ", np.arange(n + 1)
    if loi == "uniforme_discrete":
        lo, hi = entier(a, "a", -10000, 10000), entier(b, "b", -10000, 10000)
        if hi < lo or hi - lo > 2000:
            raise Erreur("Il faut a ≤ b avec au plus 2000 valeurs.")
        return stats.randint(lo, hi + 1), True, "P(X=k) = 1 / (b − a + 1)", np.arange(lo, hi + 1)
    if loi == "poisson":
        lam = nombre(a, "λ")
        if not 0 < lam <= 500:
            raise Erreur("λ doit être entre 0 et 500.")
        return stats.poisson(lam), True, "P(X=k) = e^(−λ) λᵏ / k!", np.arange(int(stats.poisson.ppf(.999, lam)) + 2)
    if loi == "uniforme":
        lo, hi = nombre(a, "a"), nombre(b, "b")
        if hi <= lo:
            raise Erreur("Il faut a < b.")
        m = (hi - lo) * .2
        return stats.uniform(lo, hi - lo), False, "f(x) = 1 / (b − a)", np.linspace(lo - m, hi + m, 600)
    if loi == "exponentielle":
        lam = nombre(a, "λ")
        if not 0 < lam <= 1e6:
            raise Erreur("λ doit être strictement positif.")
        return stats.expon(scale=1 / lam), False, "f(x) = λ e^(−λx)", np.linspace(0, 7 / lam, 500)
    if loi == "normale":
        mu, s = nombre(a, "μ"), nombre(b, "σ")
        if s <= 0:
            raise Erreur("σ doit être strictement positif.")
        return stats.norm(mu, s), False, "f(x) = e^(−(x−μ)²/2σ²) / (σ√2π)", np.linspace(mu - 4 * s, mu + 4 * s, 500)
    raise Erreur("Loi inconnue.")


def lois(p):
    d, discrete, formule, xs = _loi(p)
    x = nombre(p["x"], "x")
    r = Resultat()
    r.mesure("Espérance E(X)", d.mean())
    r.mesure("Variance V(X)", d.var())
    r.mesure("Écart-type", d.std())
    if discrete:
        r.mesure(f"P(X = {x:g})", d.pmf(x), formule)
        r.mesure(f"P(X ≤ {x:g})", d.cdf(x))
        r.mesure(f"P(X > {x:g})", d.sf(x))
    else:
        r.mesure(f"P(X ≤ {x:g})", d.cdf(x), formule)
        r.mesure(f"P(X > {x:g})", d.sf(x))
    if p["loi"] == "normale":
        z = (x - d.mean()) / d.std()
        r.mesure("z-score", z, "z = (x − μ) / σ")
        r.etape("Règle 68-95-99 : environ 68 %, 95 % et 99,7 % des valeurs à 1, 2 et 3 écarts-types.")

    def trace(ax):
        if discrete:
            ax.bar(xs, d.pmf(xs), color=[VERT if v <= x else GRIS for v in xs], width=.7 if len(xs) < 60 else 1)
            ax.set_ylabel("P(X = k)")
        else:
            y = d.pdf(xs)
            ax.plot(xs, y, color=CLAIR)
            ax.fill_between(xs, y, where=xs <= x, color=VERT, alpha=.45)
            ax.set_ylabel("densité")
        ax.set_title("En vert : P(X ≤ x)", fontsize=10)
    r.graphique = dessiner(trace)
    return r
