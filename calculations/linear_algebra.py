"""Chapitre 3 : algèbre linéaire."""
import numpy as np

from .base import CLAIR, GRIS, ROUGE, VERT, Erreur, Resultat, dessiner, liste, matrice


def _carree(m):
    if m.shape[0] != m.shape[1]:
        raise Erreur("La matrice doit être carrée.")
    return m


def _plan(m):
    """Carré unité et son image, pour une matrice 2×2."""
    carre = np.array([[0, 1, 1, 0, 0], [0, 0, 1, 1, 0]])
    image = m @ carre

    def trace(ax):
        ax.plot(*carre, color=GRIS, ls="--", label="carré unité")
        ax.fill(*image, color=VERT, alpha=.35, label="image")
        for col, couleur, nom in ((0, CLAIR, "image de i"), (1, ROUGE, "image de j")):
            ax.annotate("", xy=m[:, col], xytext=(0, 0), arrowprops={"arrowstyle": "->", "color": couleur, "lw": 2})
            ax.plot([], [], color=couleur, label=nom)
        ax.set_aspect("equal", adjustable="datalim")
        ax.legend(frameon=False, fontsize=8)
    return dessiner(trace, (6, 3.8))


def systeme(p):
    a = _carree(matrice(p["a"], "A"))
    b = liste(p["b"], "b")
    if len(b) != len(a):
        raise Erreur("b doit avoir autant de valeurs que A a de lignes.")
    m = np.column_stack([a, b]).astype(float)
    n = len(a)
    tol = max(np.abs(a).max(), 1) * 1e-10
    r = Resultat()

    def noter(texte):
        r.tableau(texte, m.copy())

    noter("Matrice augmentée [A | b]")
    for c in range(n):
        pivot = c + int(np.argmax(np.abs(m[c:, c])))
        if abs(m[pivot, c]) <= tol:
            raise Erreur("Pas de solution unique : le déterminant de A est nul.")
        if pivot != c:
            m[[c, pivot]] = m[[pivot, c]]
            noter(f"Échange L{c+1} ↔ L{pivot+1}")
        if not np.isclose(m[c, c], 1):
            v = m[c, c]
            m[c] /= v
            noter(f"L{c+1} ← L{c+1} / {v:.4g}")
        for i in range(n):
            if i != c and abs(m[i, c]) > tol:
                k = m[i, c]
                m[i] -= k * m[c]
                noter(f"L{i+1} ← L{i+1} − ({k:.4g}) L{c+1}")
    for i, x in enumerate(m[:, -1]):
        r.mesure(f"x{i+1}", x, "méthode de Gauss")
    return r


def produit(p):
    a, b = matrice(p["a"], "A"), matrice(p["b"], "B")
    # Un vecteur saisi sur une seule ligne devient une colonne si nécessaire.
    if a.shape[1] != b.shape[0] and b.shape[0] == 1 and b.shape[1] == a.shape[1]:
        b = b.T
    if a.shape[1] != b.shape[0]:
        raise Erreur(f"Produit impossible : A a {a.shape[1]} colonnes et B a {b.shape[0]} lignes.")
    r = Resultat()
    c = a @ b
    r.tableau("A × B", c)
    r.etape("Chaque case est le produit scalaire d'une ligne de A par une colonne de B.")
    r.etape("Composer : on applique d'abord B, puis A.")
    if c.shape == (2, 2):
        r.graphique = _plan(c)
    return r


def scalaire(p):
    u, v = liste(p["u"], "u"), liste(p["v"], "v")
    if len(u) != len(v):
        raise Erreur("u et v doivent avoir la même dimension.")
    r = Resultat()
    ps, nu, nv = u @ v, np.linalg.norm(u), np.linalg.norm(v)
    r.mesure("u · v", ps, "Σ uᵢvᵢ")
    r.mesure("‖u‖", nu)
    r.mesure("‖v‖", nv)
    if nu and nv:
        r.mesure("Angle (degrés)", np.degrees(np.arccos(np.clip(ps / nu / nv, -1, 1))), "cos θ = u·v / (‖u‖‖v‖)")
        r.mesure("Projection de u sur v", ps / nv, "u·v / ‖v‖")
    return r


def determinant_inverse(p):
    a = _carree(matrice(p["a"], "A"))
    det = np.linalg.det(a)
    singuliere = np.linalg.matrix_rank(a) < len(a)
    if singuliere:
        det = 0.0
    r = Resultat()
    r.mesure("Déterminant", det, "ad − bc" if len(a) == 2 else "facteur d'échelle des aires ou volumes")
    if singuliere:
        r.conclusion = "det(A) = 0 : la transformation écrase l'espace, A n'a pas d'inverse."
    else:
        r.tableau("Inverse A⁻¹", np.linalg.inv(a))
        r.conclusion = "A est inversible." + (" L'orientation est retournée (det < 0)." if det < 0 else "")
        if len(a) == 2:
            r.etape(f"A⁻¹ = 1/{det:.4g} × [[d, −b], [−c, a]]")
    if a.shape == (2, 2):
        r.graphique = _plan(a)
    return r


def _complexe(z):
    if abs(z.imag) < 1e-9:
        return float(z.real)
    return f"{z.real:.4f} {'+' if z.imag > 0 else '−'} {abs(z.imag):.4f}i"


def propres(p):
    a = _carree(matrice(p["a"], "A"))
    valeurs, vecteurs = np.linalg.eig(a)
    r = Resultat()
    lignes = [[_complexe(complex(v)), " ; ".join(str(_texte(complex(c))) for c in vecteurs[:, i])]
              for i, v in enumerate(valeurs)]
    r.tableau("Valeurs et vecteurs propres (vecteurs normés)", lignes, ["λ", "vecteur"])
    r.etape("On résout det(A − λI) = 0, puis (A − λI)v = 0.")
    if np.iscomplex(valeurs).any():
        r.conclusion = "Valeurs propres complexes : aucune direction réelle n'est conservée."
    if a.shape == (2, 2):
        r.graphique = _plan(a)
    return r


def _texte(z):
    v = _complexe(z)
    return f"{v:.4f}" if isinstance(v, float) else v
