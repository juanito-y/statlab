"""Manipulation des jeux de données avec pandas."""
import csv
import io
import json

import numpy as np
import pandas as pd
import seaborn as sns
from django.db import transaction

from calculations.base import CLAIR, VERT, Erreur, Resultat, dessiner, nombre

from .models import Column

MAX_LIGNES, MAX_COLONNES, MAX_OCTETS = 5000, 40, 5 * 1024 * 1024


def lire_fichier(f):
    if f.size > MAX_OCTETS:
        raise Erreur("Fichier trop gros (5 Mo au maximum).")
    nom = f.name.lower()
    try:
        if nom.endswith((".xlsx", ".xlsm")):
            df = pd.read_excel(f, nrows=MAX_LIGNES + 1)
        elif nom.endswith((".csv", ".txt", ".tsv")):
            brut = f.read()
            try:
                texte = brut.decode("utf-8-sig")
            except UnicodeDecodeError:
                texte = brut.decode("cp1252")
            entete = texte.split("\n", 1)[0]
            sep = max(";\t,|", key=entete.count)
            df = pd.read_csv(io.StringIO(texte), sep=sep, decimal="," if sep == ";" else ".",
                             nrows=MAX_LIGNES + 1)
        else:
            raise Erreur("Formats acceptés : CSV, TXT, TSV, XLSX.")
    except Erreur:
        raise
    except Exception:
        raise Erreur("Impossible de lire ce fichier. Vérifie qu'il n'est pas abîmé.")
    return df


def genre_de(serie):
    if pd.api.types.is_numeric_dtype(serie) and not pd.api.types.is_bool_dtype(serie):
        return "nombre"
    if pd.api.types.is_datetime64_any_dtype(serie):
        return "date"
    return "texte"


def _vers_json(df):
    return json.loads(df.to_json(orient="values", date_format="iso", double_precision=12))


@transaction.atomic
def enregistrer(jeu, df):
    if df.shape[1] == 0 or len(df) == 0:
        raise Erreur("Le jeu de données serait vide.")
    if len(df) > MAX_LIGNES or df.shape[1] > MAX_COLONNES:
        raise Erreur(f"Maximum {MAX_LIGNES} lignes et {MAX_COLONNES} colonnes.")
    noms = [str(c).strip()[:80] or f"colonne {i+1}" for i, c in enumerate(df.columns)]
    if len(set(noms)) != len(noms):
        raise Erreur("Deux colonnes portent le même nom.")
    df = df.replace([np.inf, -np.inf], np.nan)
    jeu.lignes = _vers_json(df)
    colonnes = [(n, genre_de(df.iloc[:, i])) for i, n in enumerate(noms)]
    if not jeu.original:
        jeu.original = {"colonnes": colonnes, "lignes": jeu.lignes}
    jeu.save()
    jeu.colonnes.all().delete()
    Column.objects.bulk_create(Column(jeu=jeu, nom=n, genre=g, position=i) for i, (n, g) in enumerate(colonnes))


def _cadre(colonnes, lignes):
    df = pd.DataFrame(lignes, columns=[n for n, _ in colonnes])
    for nom, genre in colonnes:
        if genre == "nombre":
            df[nom] = pd.to_numeric(df[nom], errors="coerce")
        elif genre == "date":
            df[nom] = pd.to_datetime(df[nom], errors="coerce").dt.tz_localize(None)
    return df


def cadre(jeu):
    return _cadre([(c.nom, c.genre) for c in jeu.colonnes.all()], jeu.lignes)


def restaurer(jeu):
    o = jeu.original
    enregistrer(jeu, _cadre(o["colonnes"], o["lignes"]))


def _col(df, nom, numerique=False, label="la colonne"):
    if nom not in df.columns:
        raise Erreur(f"Choisis {label}.")
    if numerique and genre_de(df[nom]) != "nombre":
        raise Erreur(f"« {nom} » doit être une colonne de nombres.")
    return nom


def nettoyer(df, p):
    action = p.get("action")
    if action == "doublons":
        return df.drop_duplicates()
    if action == "lignes_vides":
        return df.dropna()
    col = _col(df, p.get("colonne"))
    if action in ("moyenne", "mediane", "mode"):
        if action != "mode":
            _col(df, col, True)
        s = df[col]
        if s.dropna().empty:
            raise Erreur("La colonne est entièrement vide.")
        v = s.mean() if action == "moyenne" else s.median() if action == "mediane" else s.mode().iloc[0]
        return df.assign(**{col: s.fillna(v)})
    if action == "supprimer":
        return df.drop(columns=col)
    if action == "renommer":
        nouveau = p.get("valeur", "").strip()
        if not nouveau or nouveau in df.columns:
            raise Erreur("Donne un nouveau nom qui n'existe pas encore.")
        return df.rename(columns={col: nouveau})
    if action == "trier":
        return df.sort_values(col)
    if action == "filtrer":
        op, v = p.get("operateur"), p.get("valeur", "").strip()
        s = df[col]
        if op == "contient":
            return df[s.astype(str).str.contains(v, case=False, regex=False)]
        if genre_de(s) == "nombre":
            v = nombre(v, "Valeur du filtre")
        else:
            s = s.astype(str)
        ops = {"=": s.eq, "≠": s.ne, ">": s.gt, "<": s.lt, "≥": s.ge, "≤": s.le}
        if op not in ops:
            raise Erreur("Opérateur inconnu.")
        return df[ops[op](v)]
    if action == "calculer":
        _col(df, col, True)
        autre = _col(df, p.get("colonne2"), True, "la seconde colonne")
        nouveau = p.get("valeur", "").strip() or f"{col} {p.get('operation')} {autre}"
        ops = {"+": np.add, "−": np.subtract, "×": np.multiply, "÷": np.divide}
        if p.get("operation") not in ops:
            raise Erreur("Opération inconnue.")
        if nouveau in df.columns:
            raise Erreur("Ce nom de colonne existe déjà.")
        with np.errstate(divide="ignore", invalid="ignore"):
            return df.assign(**{nouveau: ops[p["operation"]](df[col], df[autre])})
    raise Erreur("Action inconnue.")


def analyser(df, p):
    r = Resultat()
    genre = p.get("analyse")
    num = df.select_dtypes("number")
    if genre == "resume":
        if num.shape[1] == 0:
            raise Erreur("Aucune colonne numérique.")
        noms = list(num.columns)
        stats_ = [("Effectif", num.count()), ("Moyenne", num.mean()), ("Médiane", num.median()),
                  ("Écart-type (n)", num.std(ddof=0)), ("Variance (n)", num.var(ddof=0)),
                  ("Minimum", num.min()), ("Maximum", num.max()), ("Étendue", num.max() - num.min())]
        r.tableau("Résumé des colonnes numériques", [[t] + list(s) for t, s in stats_], ["Mesure"] + noms)
        r.tableau("Valeurs manquantes", [[c, int(df[c].isna().sum())] for c in df.columns], ["Colonne", "Manquantes"])
    elif genre == "groupes":
        g = _col(df, p.get("colonne"), label="la colonne de groupement")
        v = _col(df, p.get("colonne2"), True, "la colonne à résumer")
        if g == v:
            raise Erreur("Choisis deux colonnes différentes.")
        t = df.groupby(g)[v].agg(["count", "sum", "mean", "min", "max"])
        r.tableau(f"{v} par {g}", [[str(i)] + list(l) for i, l in zip(t.index[:200], t.values[:200])],
                  [g, "Effectif", "Somme", "Moyenne", "Min", "Max"])
    elif genre == "correlation":
        if num.shape[1] < 2:
            raise Erreur("Il faut au moins deux colonnes numériques.")
        c = num.corr()
        r.tableau("Matrice de corrélation", [[n] + list(c.loc[n]) for n in c.columns], [""] + list(c.columns))
    else:
        raise Erreur("Analyse inconnue.")
    return r


# Graphique : (nom, colonnes nécessaires à la saisie)
GRAPHIQUES = {
    "histogramme": ("Histogramme", [("valeur", "nombre")]),
    "boite": ("Boîte à moustaches", [("valeur", "nombre")]),
    "comptage": ("Comptage par catégorie", [("catégorie", "texte")]),
    "secteurs": ("Diagramme circulaire", [("catégorie", "texte")]),
    "barres": ("Barres (moyenne par catégorie)", [("catégorie", "texte"), ("valeur", "nombre")]),
    "nuage": ("Nuage de points", [("x", "nombre"), ("y", "nombre")]),
    "courbe": ("Courbe", [("x", "nombre"), ("y", "nombre")]),
    "chaleur": ("Carte de corrélation", [("a", "nombre"), ("b", "nombre"), ("c", "nombre")]),
}


def graphique(df, p):
    genre = p.get("graphique")
    if genre not in GRAPHIQUES:
        raise Erreur("Choisis un graphique.")
    x, y = p.get("x"), p.get("y")
    if genre == "chaleur":
        num = df.select_dtypes("number")
        if num.shape[1] < 2:
            raise Erreur("Il faut au moins deux colonnes numériques.")
    else:
        _col(df, x, genre in ("histogramme", "boite", "nuage"), "la colonne X")
        if genre in ("nuage", "courbe", "barres"):
            _col(df, y, True, "la colonne Y")
        if genre in ("comptage", "barres", "secteurs") and df[x].nunique() > 30:
            raise Erreur("Plus de 30 catégories : le graphique serait illisible.")
        if df[x].dropna().empty:
            raise Erreur("La colonne est vide.")

    def trace(ax):
        if genre == "histogramme":
            sns.histplot(data=df, x=x, ax=ax, color=VERT, alpha=.6, edgecolor="none")
            ax.set_ylabel("Effectif")
        elif genre == "boite":
            sns.boxplot(x=df[x], ax=ax, color=VERT, linecolor=CLAIR, width=.4)
        elif genre == "comptage":
            sns.countplot(x=df[x].astype(str), ax=ax, color=VERT)
            ax.set_ylabel("Effectif")
        elif genre == "secteurs":
            c = df[x].astype(str).value_counts()
            ax.pie(c, labels=c.index, autopct="%1.0f %%", colors=sns.light_palette(VERT, len(c) + 2)[2:],
                   textprops={"color": CLAIR}, pctdistance=.75,
                   wedgeprops={"width": .5, "edgecolor": "#10241d"})
            for t in ax.texts[1::2]:
                t.set_color("#06140f")
        elif genre == "barres":
            sns.barplot(x=df[x].astype(str), y=df[y], ax=ax, color=VERT, errorbar=None)
        elif genre == "nuage":
            sns.scatterplot(data=df, x=x, y=y, ax=ax, color=VERT)
        elif genre == "courbe":
            d = df.dropna(subset=[x, y]).sort_values(x)
            ax.plot(d[x], d[y], color=VERT, lw=2)
            ax.set_xlabel(x)
            ax.set_ylabel(y)
        else:
            sns.heatmap(num.corr(), annot=num.shape[1] <= 10, fmt=".2f", cmap="BrBG", vmin=-1, vmax=1, ax=ax)
            ax.grid(False)
        if genre in ("comptage", "barres") and df[x].nunique() > 6:
            ax.tick_params(axis="x", rotation=40)
    r = Resultat()
    r.graphique = dessiner(trace, (7, 4))
    return r


def _sur(v):
    """Empêche un tableur d'exécuter une cellule comme une formule."""
    return "'" + v if isinstance(v, str) and v.startswith(("=", "+", "-", "@", "\t", "\r")) else v


def neutraliser(df):
    df = df.copy()
    for c in df.columns:
        if genre_de(df[c]) == "texte":
            df[c] = df[c].map(_sur)
    df.columns = [_sur(c) for c in df.columns]
    return df


def ecrire_csv(sortie, lignes):
    w = csv.writer(sortie, delimiter=";")
    for l in lignes:
        w.writerow([_sur(v) for v in l])
