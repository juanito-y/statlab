import io

import pandas as pd
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from calculations.base import Erreur, fmt
from calculations.tools import MODULES, OUTILS, outils_du_module

from . import services
from .models import Analysis, Dataset


def _jeu(request, pk):
    """Un utilisateur ne peut ouvrir que ses propres données."""
    return get_object_or_404(Dataset, pk=pk, proprietaire=request.user)


def _garder(request, outil, titre, saisie, resultat, jeu=None):
    return Analysis.objects.create(proprietaire=request.user, jeu=jeu, outil=outil, titre=titre,
                                   saisie=saisie, resultat=resultat.as_dict())


@login_required
def accueil(request):
    return render(request, "datasets/home.html", {
        "nb_jeux": request.user.jeux.count(),
        "nb_analyses": request.user.analyses.count(),
        "recentes": request.user.analyses.all()[:5],
        "modules": [(c, m[0], m[1]) for c, m in MODULES.items()],
    })


@login_required
def module(request, nom):
    if nom not in MODULES:
        raise Http404
    outils = outils_du_module(nom)
    cle = request.POST.get("outil") or request.GET.get("outil") or outils[0][0]
    if cle not in dict(outils):
        raise Http404
    _, titre, fonction, champs = OUTILS[cle]
    saisie = {c["nom"]: request.POST.get(c["nom"], c["defaut"]) for c in champs}
    resultat = erreur = None
    if request.method == "POST":
        try:
            resultat = fonction(saisie)
            _garder(request, cle, titre, saisie, resultat)
        except Erreur as e:
            erreur = str(e)
        except (ArithmeticError, ValueError, MemoryError):
            erreur = "Calcul impossible avec ces valeurs."
    if request.headers.get("HX-Request"):
        return render(request, "datasets/_result.html", {"r": resultat, "erreur": erreur})
    sources = [(f"{j.pk}:{c.position}", f"{j.nom} : {c.nom}")
               for j in request.user.jeux.prefetch_related("colonnes")[:30]
               for c in j.colonnes.all() if c.genre == "nombre"]
    return render(request, "datasets/module.html", {
        "module": nom, "titre_module": MODULES[nom][0], "description": MODULES[nom][1], "outils": outils,
        "cle": cle, "champs": [{**c, "valeur": saisie[c["nom"]]} for c in champs],
        "sources": sources, "r": resultat, "erreur": erreur,
    })


@login_required
def valeurs_colonne(request):
    """Valeurs d'une colonne numérique, pour remplir un formulaire."""
    try:
        pk, position = (int(v) for v in request.GET.get("source", "").split(":"))
    except ValueError:
        raise Http404
    jeu = _jeu(request, pk)
    colonne = get_object_or_404(jeu.colonnes, position=position, genre="nombre")
    valeurs = [l[colonne.position] for l in jeu.lignes if l[colonne.position] is not None]
    return JsonResponse({"valeurs": " ".join(f"{v:.12g}" for v in valeurs)})


@login_required
def mes_donnees(request):
    if request.method == "POST":
        fichier = request.FILES.get("fichier")
        try:
            if not fichier:
                raise Erreur("Choisis un fichier.")
            df = services.lire_fichier(fichier)
            jeu = Dataset(proprietaire=request.user, nom=fichier.name[:120])
            services.enregistrer(jeu, df)
            request.session["jeu_actif"] = jeu.pk
            messages.success(request, f"{len(df)} lignes importées.")
            return redirect("jeu", jeu.pk)
        except Erreur as e:
            messages.error(request, str(e))
    return render(request, "datasets/my_data.html", {
        "jeux": request.user.jeux.prefetch_related("colonnes"), "graphiques": services.GRAPHIQUES})


@login_required
def saisie(request):
    """On choisit le graphique, puis le nombre de valeurs, puis on remplit la grille."""
    source = request.POST if request.method == "POST" else request.GET
    genre = source.get("graphique")
    if genre not in services.GRAPHIQUES:
        return redirect("mes_donnees")
    titre, colonnes = services.GRAPHIQUES[genre]
    try:
        n = max(2, min(200, int(source.get("n", 8))))
    except ValueError:
        n = 8
    cellules = [[request.POST.get(f"c{i}_{j}", "") for j in range(len(colonnes))] for i in range(n)]
    erreur = None
    if request.method == "POST":
        try:
            donnees = {}
            for j, (nom, type_) in enumerate(colonnes):
                col = []
                for i in range(n):
                    v = cellules[i][j].strip()
                    if not v:
                        raise Erreur(f"Ligne {i+1} : « {nom} » est vide.")
                    col.append(services.nombre(v, f"Ligne {i+1}") if type_ == "nombre" else v)
                donnees[nom] = col
            jeu = Dataset(proprietaire=request.user, nom=(request.POST.get("nom") or f"Saisie : {titre}")[:120])
            services.enregistrer(jeu, pd.DataFrame(donnees))
            request.session["jeu_actif"] = jeu.pk
            x = colonnes[0][0]
            y = colonnes[1][0] if len(colonnes) > 1 else ""
            return redirect(f"/donnees/{jeu.pk}/?etape=visualiser&graphique={genre}&x={x}&y={y}")
        except Erreur as e:
            erreur = str(e)
    return render(request, "datasets/manual_entry.html", {
        "genre": genre, "titre": titre, "colonnes": colonnes, "n": n, "cellules": cellules, "erreur": erreur})


ETAPES = [("apercu", "1. Importer"), ("nettoyer", "2. Nettoyer"), ("analyser", "3. Analyser"),
          ("visualiser", "4. Visualiser"), ("exporter", "5. Exporter")]


@login_required
def jeu(request, pk):
    j = _jeu(request, pk)
    request.session["jeu_actif"] = j.pk
    etape = request.GET.get("etape", "apercu")
    if etape not in dict(ETAPES):
        etape = "apercu"
    resultat = erreur = None
    p = request.POST if request.method == "POST" else request.GET
    try:
        if request.method == "POST" and etape == "nettoyer":
            if p.get("action") == "restaurer":
                services.restaurer(j)
            else:
                services.enregistrer(j, services.nettoyer(services.cadre(j), p))
            messages.success(request, "Modification appliquée.")
            return redirect(f"{request.path}?etape=nettoyer")
        if request.method == "POST" and etape == "analyser":
            resultat = services.analyser(services.cadre(j), p)
            _garder(request, "analyse", f"Analyse : {j.nom}"[:120], {"analyse": p.get("analyse")}, resultat, j)
        if etape == "visualiser" and p.get("graphique") and p.get("x") is not None:
            resultat = services.graphique(services.cadre(j), p)
            if request.method == "POST":
                _garder(request, "graphique", f"Graphique : {j.nom}"[:120],
                        {k: p.get(k, "") for k in ("graphique", "x", "y")}, resultat, j)
    except Erreur as e:
        erreur = str(e)
    except (ArithmeticError, ValueError, TypeError):
        erreur = "Opération impossible sur ces colonnes."
    colonnes = list(j.colonnes.all())
    page = Paginator(j.lignes, 25).get_page(request.GET.get("page"))
    lignes = [["" if v is None else fmt(v) if isinstance(v, float) else v for v in l] for l in page]
    return render(request, "datasets/dataset.html", {
        "jeu": j, "etape": etape, "etapes": ETAPES, "colonnes": colonnes, "page": page, "lignes": lignes,
        "total": len(j.lignes), "graphiques": services.GRAPHIQUES, "p": p, "r": resultat, "erreur": erreur})


@login_required
def exporter(request, pk, format_):
    j = _jeu(request, pk)
    df = services.neutraliser(services.cadre(j))
    nom = "".join(c if c.isalnum() else "_" for c in j.nom.rsplit(".", 1)[0]) or "donnees"
    if format_ == "csv":
        reponse = HttpResponse(df.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
                               content_type="text/csv; charset=utf-8")
    elif format_ == "xlsx":
        tampon = io.BytesIO()
        df.to_excel(tampon, index=False)
        reponse = HttpResponse(tampon.getvalue(),
                               content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    else:
        raise Http404
    reponse["Content-Disposition"] = f'attachment; filename="{nom}.{format_}"'
    return reponse


@login_required
@require_POST
def supprimer_jeu(request, pk):
    _jeu(request, pk).delete()
    messages.success(request, "Jeu de données supprimé.")
    return redirect("mes_donnees")


@login_required
def historique(request):
    page = Paginator(request.user.analyses.all(), 20).get_page(request.GET.get("page"))
    return render(request, "datasets/history.html", {"page": page})


@login_required
def analyse(request, pk):
    a = get_object_or_404(Analysis, pk=pk, proprietaire=request.user)
    if request.method == "POST":
        a.delete()
        messages.success(request, "Analyse supprimée.")
        return redirect("historique")
    if request.GET.get("export") == "csv":
        reponse = HttpResponse(content_type="text/csv; charset=utf-8")
        reponse.write("\ufeff")
        r = a.resultat
        lignes = [[a.titre, a.cree_le.strftime("%d/%m/%Y %H:%M")], []]
        lignes += [[m["nom"], m["valeur"]] for m in r.get("mesures", [])]
        for t in r.get("tableaux", []):
            lignes += [[], [t["titre"]], t["entetes"], *t["lignes"]]
        if r.get("conclusion"):
            lignes += [[], [r["conclusion"]]]
        services.ecrire_csv(reponse, lignes)
        reponse["Content-Disposition"] = f'attachment; filename="analyse_{a.pk}.csv"'
        return reponse
    return render(request, "datasets/analysis.html", {"a": a, "r": a.resultat})
