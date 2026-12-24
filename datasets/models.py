from django.conf import settings
from django.db import models


class Dataset(models.Model):
    proprietaire = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="jeux")
    nom = models.CharField(max_length=120)
    lignes = models.JSONField(default=list, editable=False)
    original = models.JSONField(default=dict, editable=False)
    cree_le = models.DateTimeField("créé le", auto_now_add=True)
    modifie_le = models.DateTimeField("modifié le", auto_now=True)

    class Meta:
        ordering = ["-modifie_le"]
        verbose_name = "jeu de données"
        verbose_name_plural = "jeux de données"

    def __str__(self):
        return self.nom


class Column(models.Model):
    jeu = models.ForeignKey(Dataset, on_delete=models.CASCADE, related_name="colonnes")
    nom = models.CharField(max_length=80)
    genre = models.CharField("type", max_length=10, choices=[("nombre", "Nombre"), ("texte", "Texte"), ("date", "Date")])
    position = models.PositiveSmallIntegerField()

    class Meta:
        ordering = ["position"]
        verbose_name = "colonne"

    def __str__(self):
        return self.nom


class Analysis(models.Model):
    proprietaire = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="analyses")
    jeu = models.ForeignKey(Dataset, on_delete=models.SET_NULL, null=True, blank=True)
    outil = models.CharField(max_length=40)
    titre = models.CharField(max_length=120)
    saisie = models.JSONField(default=dict)
    resultat = models.JSONField(default=dict)
    cree_le = models.DateTimeField("créée le", auto_now_add=True)

    class Meta:
        ordering = ["-cree_le"]
        verbose_name = "analyse"

    def __str__(self):
        return f"{self.titre} ({self.cree_le:%d/%m/%Y %H:%M})"
