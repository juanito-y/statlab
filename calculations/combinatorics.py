"""Chapitre 1 : analyse combinatoire."""
import itertools
import math

from .base import Erreur, Resultat, entier

LIMITE = 200


def _elements(texte):
    return [e.strip() for e in texte.replace(";", ",").split(",") if e.strip()]


def calculer(p):
    genre = p["type"]
    noms = _elements(p.get("elements", ""))
    if len(set(noms)) != len(noms):
        raise Erreur("Les éléments doivent être distincts.")
    n = len(noms) if noms else entier(p.get("n", ""), "n", 0, 1000)
    p_ = n if genre == "permutation" else entier(p.get("p", ""), "p", 0, 1000)
    r = Resultat()
    if genre == "enumeration":
        total, formule, liste_ = n ** p_, "nᵖ", lambda: itertools.product(noms, repeat=p_)
        r.etape("L'ordre compte et la répétition est permise.")
    else:
        if p_ > n:
            raise Erreur("p ne peut pas dépasser n sans répétition.")
        if genre == "arrangement":
            total, formule = math.perm(n, p_), "n! / (n − p)!"
            liste_ = lambda: itertools.permutations(noms, p_)
            r.etape("L'ordre compte, sans répétition.")
        elif genre == "permutation":
            total, formule = math.factorial(n), "n!"
            liste_ = lambda: itertools.permutations(noms)
            r.etape("On ordonne les n éléments.")
        else:
            total, formule = math.comb(n, p_), "n! / (p! (n − p)!)"
            liste_ = lambda: itertools.combinations(noms, p_)
            r.etape("L'ordre ne compte pas, sans répétition.")
    texte = str(total)
    if len(texte) > 30:
        texte = f"{texte[0]}.{texte[1:6]}e+{len(texte) - 1}"
    else:
        texte = f"{total:,}".replace(",", " ")
    r.mesure(f"Nombre ({genre.replace('enumeration', 'énumération')}), n = {n}, p = {p_}", texte, formule)
    if noms and p_ <= 20:
        lignes = [[i + 1, ", ".join(c)] for i, c in enumerate(itertools.islice(liste_(), LIMITE))]
        titre = "Liste complète" if total <= LIMITE else f"{LIMITE} premiers résultats"
        r.tableau(titre, lignes, ["N°", "Résultat"])
    return r
