from django.urls import path

from . import views

urlpatterns = [
    path("", views.accueil, name="accueil"),
    path("module/<str:nom>/", views.module, name="module"),
    path("colonne/", views.valeurs_colonne, name="valeurs_colonne"),
    path("donnees/", views.mes_donnees, name="mes_donnees"),
    path("donnees/saisie/", views.saisie, name="saisie"),
    path("donnees/<int:pk>/", views.jeu, name="jeu"),
    path("donnees/<int:pk>/export/<str:format_>/", views.exporter, name="exporter"),
    path("donnees/<int:pk>/supprimer/", views.supprimer_jeu, name="supprimer_jeu"),
    path("historique/", views.historique, name="historique"),
    path("historique/<int:pk>/", views.analyse, name="analyse"),
]
