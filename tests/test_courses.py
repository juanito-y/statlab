"""Vérifie les calculs sur les exemples des cours."""
import math

import pytest

from calculations.base import Erreur
from calculations.tools import OUTILS


def calcul(cle, **saisie):
    champs = OUTILS[cle][3]
    donnees = {c["nom"]: c["defaut"] for c in champs}
    donnees.update(saisie)
    return OUTILS[cle][2](donnees)


def valeur(r, nom):
    return next(m["valeur"] for m in r.mesures if m["nom"].startswith(nom))


@pytest.mark.parametrize("cle", list(OUTILS))
def test_exemple_par_defaut(cle):
    r = calcul(cle)
    assert r.mesures or r.tableaux


def test_mesures():
    r = calcul("mesures", valeurs="2 4 4 4 5 5 7 9")
    assert valeur(r, "Moyenne") == "5"
    assert valeur(r, "Variance") == "4"
    assert valeur(r, "Médiane") == "4.5"
    assert valeur(r, "Mode") == "4"


def test_virgule_decimale():
    assert valeur(calcul("mesures", valeurs="1,5 2,5"), "Moyenne") == "2"


def test_urne():
    assert valeur(calcul("equiprobable"), "P(A)") == "0.625"


def test_combinatoire():
    assert valeur(calcul("combinatoire"), "Nombre") == "6"
    assert valeur(calcul("combinatoire", type="arrangement"), "Nombre") == "12"
    assert valeur(calcul("combinatoire", type="enumeration"), "Nombre") == "16"
    assert valeur(calcul("combinatoire", type="permutation"), "Nombre") == "24"


def test_machine_bouteilles():
    r = calcul("test_z")
    assert float(valeur(r, "z observé")) == -2.5
    assert float(valeur(r, "p-value")) == pytest.approx(.0124, abs=1e-4)
    assert r.conclusion.startswith("On rejette")
    assert calcul("test_z", alpha="0.01").conclusion.startswith("On ne rejette pas")


def test_batteries():
    r = calcul("test_z", mu0="20", sens="gauche", moyenne="19,2", s="2,8", n="49")
    assert float(valeur(r, "z observé")) == pytest.approx(-2)
    assert r.conclusion.startswith("On rejette")


def test_student():
    r = calcul("test_t")
    assert float(valeur(r, "t observé")) == pytest.approx(2.37, abs=.005)
    assert float(valeur(r, "t critique").lstrip("±")) == pytest.approx(2.262, abs=.001)


def test_khi2():
    r = calcul("khi2_independance")
    assert float(valeur(r, "χ² observé")) == pytest.approx(8.08, abs=.01)


def test_intervalle():
    r = calcul("intervalle")
    assert float(valeur(r, "Borne inférieure")) == pytest.approx(491.08, abs=.01)
    assert float(valeur(r, "Borne supérieure")) == pytest.approx(498.92, abs=.01)


def test_algebre():
    assert [m["valeur"] for m in calcul("systeme").mesures] == ["2", "3"]
    assert valeur(calcul("determinant"), "Déterminant") == "5"
    assert calcul("produit").tableaux[0]["lignes"] == [["0", "-3"], ["2", "0"]]
    assert calcul("determinant", a="1 2\n2 4").tableaux == []


def test_binomiale():
    assert float(valeur(calcul("lois"), "P(X = 4)")) == pytest.approx(math.comb(10, 4) / 1024, abs=1e-4)


@pytest.mark.parametrize("cle,saisie", [
    ("mesures", {"valeurs": "abc"}), ("mesures", {"valeurs": "nan"}),
    ("systeme", {"a": "1 2\n2 4"}), ("bayes", {"priors": "0,5 0,2"}),
    ("combinatoire", {"p": "9"}), ("lois", {"b": "2"}),
])
def test_saisies_invalides(cle, saisie):
    with pytest.raises(Erreur):
        calcul(cle, **saisie)
