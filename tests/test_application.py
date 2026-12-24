"""Parcours complet dans le site."""
import re

import pytest
from django.contrib.auth.models import User
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile

from calculations.tools import MODULES, OUTILS
from datasets.models import Analysis, Dataset
from datasets.services import GRAPHIQUES

pytestmark = pytest.mark.django_db


@pytest.fixture
def moi(client):
    u = User.objects.create_user("yaya", "y@exemple.ma", "Un-mot-de-passe-long-1")
    client.force_login(u)
    return u


def importer(client, contenu=b"ville;ventes;cout\nRabat;10,5;4\nCasa;20;9\nRabat;;5\n=1+1;3;1\n"):
    client.post("/donnees/", {"fichier": SimpleUploadedFile("v.csv", contenu)})
    return Dataset.objects.first()


def test_connexion_obligatoire(client):
    assert client.get("/").status_code == 302


def test_inscription_et_mot_de_passe(client):
    r = client.post("/comptes/inscription/", {"username": "nouvelle", "email": "n@exemple.ma",
                    "password1": "Un-mot-de-passe-long-1", "password2": "Un-mot-de-passe-long-1"})
    assert r.status_code == 302 and User.objects.filter(username="nouvelle").exists()
    client.logout()
    client.post("/comptes/mot-de-passe/", {"email": "n@exemple.ma"})
    assert re.search(r"/comptes/reinitialiser/\S+", mail.outbox[0].body)


def test_tous_les_outils(client, moi):
    for nom in MODULES:
        assert client.get(f"/module/{nom}/").status_code == 200
    for cle, (module, _, _, champs) in OUTILS.items():
        donnees = {c["nom"]: c["defaut"] for c in champs} | {"outil": cle}
        r = client.post(f"/module/{module}/?outil={cle}", donnees, headers={"HX-Request": "true"})
        assert r.status_code == 200 and b'role="alert"' not in r.content, cle
    assert Analysis.objects.count() == len(OUTILS)
    a = Analysis.objects.first()
    assert client.get(f"/historique/{a.pk}/").status_code == 200
    assert client.get(f"/historique/{a.pk}/?export=csv").status_code == 200


def test_donnees(client, moi):
    j = importer(client)
    assert [c.genre for c in j.colonnes.all()] == ["texte", "nombre", "nombre"]
    url = f"/donnees/{j.pk}/"
    for analyse in ("resume", "groupes", "correlation"):
        r = client.post(url + "?etape=analyser", {"analyse": analyse, "colonne": "ville", "colonne2": "ventes"})
        assert b'role="alert"' not in r.content, analyse
    for g in GRAPHIQUES:
        x = "ville" if g in ("comptage", "secteurs", "barres") else "ventes"
        r = client.post(url + "?etape=visualiser", {"graphique": g, "x": x, "y": "cout"})
        assert b"<svg" in r.content, g
    client.post(url + "?etape=nettoyer", {"action": "moyenne", "colonne": "ventes"})
    client.post(url + "?etape=nettoyer", {"action": "calculer", "colonne": "ventes", "colonne2": "cout",
                                          "operation": "−", "valeur": "marge"})
    client.post(url + "?etape=nettoyer", {"action": "filtrer", "colonne": "ventes", "operateur": ">", "valeur": "5"})
    j.refresh_from_db()
    assert j.colonnes.count() == 4 and len(j.lignes) == 3
    client.post(url + "?etape=nettoyer", {"action": "restaurer"})
    j.refresh_from_db()
    assert j.colonnes.count() == 3 and len(j.lignes) == 4
    csv_ = client.get(url + "export/csv/").content.decode("utf-8-sig")
    assert "'=1+1" in csv_
    assert client.get(url + "export/xlsx/").status_code == 200
    assert client.get(f"/colonne/?source={j.pk}:2").json()["valeurs"] == "4 9 5 1"


def test_saisie_manuelle(client, moi):
    assert client.get("/donnees/saisie/?graphique=nuage&n=3").status_code == 200
    donnees = {"graphique": "nuage", "n": "3"} | {f"c{i}_{j}": str(i + j) for i in range(3) for j in range(2)}
    r = client.post("/donnees/saisie/", donnees)
    assert b"<svg" in client.get(r.url).content


def test_cloisonnement(client, moi):
    j = importer(client)
    client.post("/module/descriptif/", {"outil": "mesures", "valeurs": "1 2 3"})
    a = Analysis.objects.first()
    autre = User.objects.create_user("autre", password="Un-mot-de-passe-long-1")
    client.force_login(autre)
    for url in (f"/donnees/{j.pk}/", f"/donnees/{j.pk}/export/csv/", f"/colonne/?source={j.pk}:1",
                f"/historique/{a.pk}/"):
        assert client.get(url).status_code == 404, url
    assert client.post(f"/donnees/{j.pk}/supprimer/").status_code == 404


def test_admin(client, moi):
    importer(client)
    client.post("/module/descriptif/", {"outil": "mesures", "valeurs": "1 2 3"})
    assert client.get("/admin/tableau-de-bord/").status_code == 302
    moi.is_staff = moi.is_superuser = True
    moi.save()
    j = Dataset.objects.first()
    for url in ("/admin/", "/admin/datasets/dataset/?q=ville", f"/admin/datasets/dataset/{j.pk}/change/",
                "/admin/datasets/analysis/", "/admin/tableau-de-bord/"):
        assert client.get(url).status_code == 200, url
    r = client.post("/admin/datasets/dataset/", {"action": "exporter_csv", "_selected_action": [j.pk]})
    assert b"Rabat" in r.content
