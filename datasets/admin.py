from datetime import timedelta

from django.contrib import admin
from django.db.models import Count
from django.db.models.functions import TruncDate
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone
from django.utils.html import format_html, format_html_join

from .models import Analysis, Column, Dataset
from .services import ecrire_csv


@admin.action(description="Exporter la sélection en CSV")
def exporter_csv(modeladmin, request, queryset):
    reponse = HttpResponse(content_type="text/csv; charset=utf-8")
    reponse["Content-Disposition"] = 'attachment; filename="jeux.csv"'
    reponse.write("\ufeff")
    lignes = []
    for jeu in queryset.prefetch_related("colonnes"):
        lignes += [[jeu.nom, jeu.proprietaire.username], [c.nom for c in jeu.colonnes.all()], *jeu.lignes, []]
    ecrire_csv(reponse, lignes)
    return reponse


class ColumnInline(admin.TabularInline):
    model = Column
    extra = 0
    fields = ("position", "nom", "genre")
    readonly_fields = fields
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Dataset)
class DatasetAdmin(admin.ModelAdmin):
    list_display = ("nom", "proprietaire", "nb_lignes", "nb_colonnes", "cree_le", "modifie_le")
    list_filter = ("proprietaire", "cree_le")
    search_fields = ("nom", "proprietaire__username", "colonnes__nom")
    readonly_fields = ("cree_le", "modifie_le", "apercu")
    inlines = [ColumnInline]
    actions = [exporter_csv]

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(n_col=Count("colonnes")).select_related("proprietaire")

    @admin.display(description="lignes")
    def nb_lignes(self, obj):
        return len(obj.lignes)

    @admin.display(description="colonnes", ordering="n_col")
    def nb_colonnes(self, obj):
        return obj.n_col

    @admin.display(description="aperçu des premières lignes")
    def apercu(self, obj):
        tete = format_html_join("", "<th>{}</th>", ((c.nom,) for c in obj.colonnes.all()))
        corps = format_html_join("", "<tr>{}</tr>", (
            (format_html_join("", "<td>{}</td>", (("" if v is None else v,) for v in ligne)),)
            for ligne in obj.lignes[:10]))
        return format_html("<table><thead><tr>{}</tr></thead><tbody>{}</tbody></table>", tete, corps)


@admin.register(Analysis)
class AnalysisAdmin(admin.ModelAdmin):
    list_display = ("titre", "outil", "proprietaire", "cree_le")
    list_filter = ("outil", "cree_le")
    search_fields = ("titre", "proprietaire__username")
    readonly_fields = ("proprietaire", "jeu", "outil", "titre", "saisie", "resultat", "cree_le")

    def has_add_permission(self, request):
        return False


def tableau_de_bord(request):
    depuis = timezone.now() - timedelta(days=30)
    par_jour = list(Analysis.objects.filter(cree_le__gte=depuis).annotate(jour=TruncDate("cree_le"))
                    .values("jour").annotate(total=Count("id")).order_by("jour"))
    outils = list(Analysis.objects.values("outil")
                  .annotate(total=Count("id")).order_by("-total")[:8])
    for serie in (par_jour, outils):
        maxi = max((l["total"] for l in serie), default=1)
        for l in serie:
            l["largeur"] = round(100 * l["total"] / maxi)
    return render(request, "admin/dashboard.html", {
        **admin.site.each_context(request), "title": "Tableau de bord", "par_jour": par_jour, "outils": outils,
        "nb_analyses": Analysis.objects.count(), "nb_jeux": Dataset.objects.count()})
