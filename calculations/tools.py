"""Catalogue des outils : chaque entrée décrit son formulaire et sa fonction."""
from . import combinatorics, descriptive, inference, linear_algebra, probability


def champ(nom, label, defaut="", genre="text", aide="", choix=None):
    return {"nom": nom, "label": label, "defaut": defaut, "genre": genre, "aide": aide, "choix": choix or []}


VALEURS = "Sépare les nombres par des espaces ; la virgule sert de décimale."
MAT = "Une ligne de texte par ligne de la matrice."
ALPHA = champ("alpha", "Seuil α", "0.05", "select", choix=[("0.10", "10 %"), ("0.05", "5 %"), ("0.01", "1 %")])
SENS = champ("sens", "Type de test (H₁)", "bilateral", "select", choix=[
    ("bilateral", "Bilatéral (μ ≠ μ₀)"), ("droit", "Unilatéral droit (μ > μ₀)"),
    ("gauche", "Unilatéral gauche (μ < μ₀)")])


def echantillon(moyenne, s, n, mu=True):
    champs = [
        champ("moyenne", "Moyenne x̄", moyenne), champ("s", "Écart-type s", s), champ("n", "Taille n", n),
        champ("donnees", "Ou données brutes (facultatif)", "", "colonne", "Si rempli, x̄, s (n − 1) et n sont calculés."),
    ]
    return champs


MODULES = {
    "descriptif": ("Statistiques descriptives", "Chapitre 1 : mesures de base et tendances"),
    "combinatoire": ("Analyse combinatoire", "Chapitre 1 : l'ordre compte-t-il ? peut-on répéter ?"),
    "probabilites": ("Probabilités et lois", "Chapitre 1 : discrètes, conditionnelles, lois"),
    "inferentiel": ("Statistique inférentielle", "Chapitre 2 : hypothèses, tests, intervalle de confiance"),
    "algebre": ("Algèbre linéaire", "Chapitre 3 : matrices et transformations"),
}

# clé : (module, titre, fonction, champs)
OUTILS = {
    "mesures": ("descriptif", "Mesures de base", descriptive.mesures, [
        champ("valeurs", "Valeurs", "12 15 9 18 15 11 14", "colonne", VALEURS),
        champ("diviseur", "Variance : diviser par", "n", "select",
              choix=[("n", "n (cours, chapitre 1)"), ("n-1", "n − 1 (estimation)")])]),
    "regression": ("descriptif", "Tendance linéaire", descriptive.regression, [
        champ("y", "Valeurs y", "10 12 15 15 18 21", "colonne", VALEURS),
        champ("x", "Valeurs x (facultatif)", "", "colonne", "Vide : 1, 2, 3, …")]),
    "moyenne_mobile": ("descriptif", "Moyenne mobile", descriptive.moyenne_mobile, [
        champ("y", "Série", "10 14 9 17 13 19 16 22", "colonne", VALEURS), champ("fenetre", "Fenêtre", "3")]),
    "combinatoire": ("combinatoire", "Compter et énumérer", combinatorics.calculer, [
        champ("type", "Type", "combinaison", "select", choix=[
            ("enumeration", "Énumération (ordre, répétition)"), ("arrangement", "Arrangement (ordre)"),
            ("permutation", "Permutation"), ("combinaison", "Combinaison (sans ordre)")]),
        champ("elements", "Éléments (facultatif)", "A, B, C, D", aide="Séparés par des virgules, pour obtenir la liste."),
        champ("n", "n (si pas d'éléments)"), champ("p", "p (inutile pour une permutation)", "2")]),
    "equiprobable": ("probabilites", "Cas équiprobable", probability.equiprobable, [
        champ("favorables", "card(A), cas favorables", "5"), champ("total", "card(Ω), cas possibles", "8")]),
    "evenements": ("probabilites", "Conditionnelle", probability.evenements, [
        champ("pa", "P(A)", "0.5"), champ("pb", "P(B)", "0.4"), champ("pab", "P(A∩B)", "0.2")]),
    "bayes": ("probabilites", "Bayes et probabilité totale", probability.bayes, [
        champ("priors", "P(B₁) P(B₂) …", "0,6 0,4", aide="La somme doit faire 1."),
        champ("vraisemblances", "P(A|B₁) P(A|B₂) …", "0,02 0,05")]),
    "lois": ("probabilites", "Lois de probabilité", probability.lois, [
        champ("loi", "Loi", "binomiale", "select", choix=[
            ("bernoulli", "Bernoulli (a = p)"), ("binomiale", "Binomiale (a = n, b = p)"),
            ("uniforme_discrete", "Uniforme discrète (a, b)"), ("poisson", "Poisson (a = λ)"),
            ("uniforme", "Uniforme continue (a, b)"), ("exponentielle", "Exponentielle (a = λ)"),
            ("normale", "Normale (a = μ, b = σ)")]),
        champ("a", "Paramètre a", "10"), champ("b", "Paramètre b (si besoin)", "0.5"), champ("x", "Valeur x", "4")]),
    "test_z": ("inferentiel", "Test z", inference.test_z,
               [champ("mu0", "μ₀ (valeur sous H₀)", "500"), SENS, ALPHA] + echantillon("495", "12", "36")),
    "test_t": ("inferentiel", "Test t de Student", inference.test_t,
               [champ("mu0", "μ₀ (valeur sous H₀)", "50"), SENS, ALPHA] + echantillon("53", "4", "10")),
    "intervalle": ("inferentiel", "Intervalle de confiance", inference.intervalle,
                   [champ("loi", "Loi utilisée", "normale", "select", choix=[
                       ("normale", "Normale (grand échantillon)"), ("student", "Student (petit, σ inconnu)")]), ALPHA]
                   + echantillon("495", "12", "36")),
    "khi2_independance": ("inferentiel", "χ² d'indépendance", inference.khi2_independance, [
        champ("tableau", "Tableau de contingence (effectifs)", "45 55\n65 35", "matrice", MAT), ALPHA]),
    "khi2_adequation": ("inferentiel", "χ² d'adéquation", inference.khi2_adequation, [
        champ("observes", "Effectifs observés", "8 12 9 11 6 14"),
        champ("theoriques", "Théoriques (facultatif)", "", aide="Vide : répartition uniforme."), ALPHA]),
    "systeme": ("algebre", "Système (Gauss)", linear_algebra.systeme, [
        champ("a", "Matrice A", "1 1\n2 -1", "matrice", MAT), champ("b", "Second membre b", "5 1")]),
    "produit": ("algebre", "Produit matriciel", linear_algebra.produit, [
        champ("a", "Matrice A", "0 -1\n1 0", "matrice", MAT),
        champ("b", "Matrice B (ou vecteur)", "2 0\n0 3", "matrice", MAT)]),
    "scalaire": ("algebre", "Produit scalaire", linear_algebra.scalaire, [
        champ("u", "Vecteur u", "3 1"), champ("v", "Vecteur v", "2 2")]),
    "determinant": ("algebre", "Déterminant et inverse", linear_algebra.determinant_inverse, [
        champ("a", "Matrice A", "2 1\n1 3", "matrice", MAT)]),
    "propres": ("algebre", "Valeurs et vecteurs propres", linear_algebra.propres, [
        champ("a", "Matrice A", "3 1\n0 2", "matrice", MAT)]),
}


def outils_du_module(module):
    return [(cle, o[1]) for cle, o in OUTILS.items() if o[0] == module]
