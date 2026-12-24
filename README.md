# Statlab : application web de statistiques, de probabilités et d'algèbre linéaire

**Rapport de projet, module d'Intelligence Artificielle (Fondements mathématiques de l'IA)**

| | |
|---|---|
| Réalisé par | Yasmine Ghissassi |
| Établissement | Université Mundiapolis, cycle génie informatique, 2ᵉ année |
| Encadrant | Pr. CHADI |
| Année universitaire | 2026 / 2027 |

![Page d'accueil de Statlab](docs/screenshots/03-home.png)

## Sommaire

1. [Introduction](#1-introduction)
2. [Cahier des charges](#2-cahier-des-charges)
3. [Technologies](#3-technologies)
4. [Conception](#4-conception)
5. [Installation et lancement](#5-installation-et-lancement)
6. [Comptes utilisateurs](#6-comptes-utilisateurs)
7. [Mes données](#7-mes-données)
8. [Chapitre 1 : statistiques et probabilités](#8-chapitre-1--statistiques-et-probabilités)
9. [Chapitre 2 : statistique inférentielle](#9-chapitre-2--statistique-inférentielle)
10. [Chapitre 3 : algèbre linéaire](#10-chapitre-3--algèbre-linéaire)
11. [Historique et administration](#11-historique-et-administration)
12. [Sécurité](#12-sécurité)
13. [Tests et validation](#13-tests-et-validation)
14. [Limites et perspectives](#14-limites-et-perspectives)
15. [Conclusion](#15-conclusion)

## 1. Introduction

Les cours de fondements mathématiques de l'IA couvrent des notions variées : mesures statistiques, dénombrement, probabilités, tests d'hypothèses et calcul matriciel. Étudiées séparément, elles restent souvent théoriques. L'objectif de ce projet est de les réunir dans une seule application web, où l'on peut saisir ou importer des données, leur appliquer les outils vus en cours et comprendre le résultat obtenu.

L'application s'appelle **Statlab**. Chaque calcul affiche ses résultats, les formules utilisées et, lorsque c'est utile, la démarche et un graphique. L'interface est entièrement en français et adopte un style « glassmorphisme » sombre et vert, choisi pour rester lisible.

## 2. Cahier des charges

| Besoin | Réponse dans l'application |
|---|---|
| Charger des données | Import CSV, TXT, TSV, Excel, ou saisie manuelle |
| Transformer les données | Étapes importer, nettoyer, analyser, visualiser, exporter |
| Regrouper les cours | Cinq modules correspondant aux trois chapitres |
| Comptes utilisateurs | Inscription, connexion, déconnexion, réinitialisation du mot de passe |
| Données personnelles | Jeux de données et historique propres à chaque utilisateur |
| Administration | Admin Django personnalisé et tableau de bord d'usage |

## 3. Technologies

| Technologie | Rôle |
|---|---|
| Python | Langage principal |
| Django 5.2 | Modèles, vues, authentification, administration |
| pandas | Lecture, nettoyage et regroupement des données |
| NumPy | Calcul numérique et matriciel |
| SciPy | Lois de probabilité et tests statistiques |
| Matplotlib et Seaborn | Graphiques au format SVG |
| Bootstrap 5 et HTMX | Mise en page et affichage des résultats sans recharger la page |
| SQLite (PostgreSQL possible) | Base de données |
| pytest | Tests automatisés |

## 4. Conception

### 4.1 Architecture

```mermaid
flowchart LR
    U[Navigateur] --> V[Vues Django]
    V --> C[calculations : formules des cours]
    V --> S[datasets/services : pandas]
    V --> DB[(Base de données)]
    C --> G[Graphiques SVG]
    S --> G
    G --> V
```

Les formules sont isolées dans le dossier `calculations`, qui ne dépend pas de Django. Elles peuvent ainsi être testées seules. Chaque outil est décrit dans un catalogue (`calculations/tools.py`) qui indique son formulaire et sa fonction : une seule vue et un seul gabarit suffisent pour tous les outils, et en ajouter un nouveau demande quelques lignes.

```
projet-ia/
├── accounts/        inscription
├── calculations/    formules des trois chapitres
├── config/          réglages et URL
├── datasets/        modèles, traitement pandas, vues, admin
├── templates/       pages HTML
├── static/          style, JavaScript, bibliothèques
├── tests/           tests automatisés
├── examples/        jeu de données d'essai
├── run.py           préparation de la base et lancement
└── start.bat        lancement sous Windows
```

### 4.2 Modèle de données

```mermaid
erDiagram
    User ||--o{ Dataset : possede
    User ||--o{ Analysis : realise
    Dataset ||--o{ Column : contient
    Dataset |o--o{ Analysis : concerne
    Dataset {
        string nom
        json lignes
        json original
    }
    Column {
        string nom
        string genre
        int position
    }
    Analysis {
        string outil
        json saisie
        json resultat
        date cree_le
    }
```

Le champ `original` conserve les données telles qu'elles ont été importées, ce qui permet d'annuler tous les nettoyages.

## 5. Installation et lancement

**Prérequis :** Python 3.10 ou plus récent et une connexion Internet pour la première installation.

**Windows**

```powershell
git clone https://github.com/juanito-y/statlab.git
cd statlab
.\start.bat
```

Le script crée un environnement virtuel, installe les bibliothèques, prépare la base et propose de créer le compte administrateur. Le site s'ouvre ensuite sur http://127.0.0.1:8000.

**Autres systèmes**

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

**PostgreSQL (facultatif) :** créer une base vide, installer `psycopg[binary]`, puis ajouter dans le fichier `.env` les variables `DB_NAME`, `DB_USER` et `DB_PASSWORD`.

## 6. Comptes utilisateurs

L'accès à l'application demande un compte. L'authentification repose sur `django.contrib.auth`.

| Connexion | Inscription |
|---|---|
| ![Connexion](docs/screenshots/01-login.png) | ![Inscription](docs/screenshots/02-signup.png) |

La réinitialisation du mot de passe fonctionne avec un lien à usage unique. En local, aucun e-mail n'est envoyé : le message est écrit dans le dossier `sent_emails`.

## 7. Mes données

### 7.1 Importer ou saisir

![Mes données](docs/screenshots/04-my-data.png)

Un fichier importé peut contenir jusqu'à 5 000 lignes et 40 colonnes (5 Mo). Le type de chaque colonne (nombre ou texte) est détecté automatiquement.

![Aperçu après import](docs/screenshots/05-import.png)

Pour la saisie manuelle, l'utilisateur choisit d'abord le graphique souhaité puis le nombre de valeurs (de 2 à 200). La grille proposée contient les colonnes adaptées, et une colonne copiée depuis Excel peut y être collée.

![Saisie manuelle](docs/screenshots/11-manual-entry.png)

### 7.2 Nettoyer

Les actions disponibles sont le remplacement des valeurs manquantes (moyenne, médiane, mode), le filtrage, le tri, le renommage, la suppression de colonnes, de doublons ou de lignes incomplètes, et la création d'une colonne calculée.

![Nettoyage](docs/screenshots/06-cleaning.png)

### 7.3 Analyser

Trois analyses sont proposées : résumé statistique, regroupement (`groupby`) et matrice de corrélation. L'exemple ci-dessous présente le chiffre d'affaires par ville.

![Regroupement par ville](docs/screenshots/07-analysis.png)

### 7.4 Visualiser

Huit graphiques sont disponibles : histogramme, boîte à moustaches, comptage, diagramme circulaire, barres, nuage de points, courbe et carte de corrélation.

| Nuage de points | Carte de corrélation |
|---|---|
| ![Nuage de points](docs/screenshots/08-visualization.png) | ![Corrélation](docs/screenshots/09-correlation.png) |

### 7.5 Exporter

Les données nettoyées se téléchargent en CSV ou en Excel.

![Export](docs/screenshots/10-export.png)

Le fichier `examples/test_data.csv` contient des ventes fictives, avec volontairement des cases vides et des doublons, pour essayer toutes ces étapes.

## 8. Chapitre 1 : statistiques et probabilités

Dans les modules de cours, les valeurs peuvent être tapées ou reprises d'une colonne numérique importée.

### 8.1 Mesures de base et tendances

| Mesure | Formule |
|---|---|
| Moyenne | x̄ = Σxᵢ / n |
| Variance | Σ(xᵢ − x̄)² / n |
| Écart-type | √variance |
| Étendue | max − min |
| Tendance linéaire | y = a·x + b, avec a = cov(x, y) / var(x) |

La médiane, le mode, les quartiles et la moyenne mobile complètent ces mesures.

![Mesures de base](docs/screenshots/12-descriptive.png)

![Tendance linéaire](docs/screenshots/13-trend.png)

### 8.2 Analyse combinatoire

| Cas | Ordre | Répétition | Formule |
|---|---|---|---|
| Énumération | Oui | Oui | nᵖ |
| Arrangement | Oui | Non | n! / (n − p)! |
| Permutation | Oui | Non | n! |
| Combinaison | Non | Non | n! / (p! (n − p)!) |

Lorsque les éléments sont fournis, l'application liste aussi les résultats (200 au maximum).

![Combinaisons](docs/screenshots/14-combinatorics.png)

### 8.3 Probabilités

Le module traite le cas équiprobable, la probabilité conditionnelle, l'indépendance, la probabilité totale et le théorème de Bayes : P(Bᵢ|A) = P(A|Bᵢ)·P(Bᵢ) / P(A).

![Théorème de Bayes](docs/screenshots/15-bayes.png)

### 8.4 Lois de probabilité

Les lois discrètes (Bernoulli, binomiale, uniforme, Poisson) et continues (uniforme, exponentielle, normale) sont disponibles, avec espérance, variance, probabilités et graphique.

![Loi binomiale](docs/screenshots/16-distributions.png)

## 9. Chapitre 2 : statistique inférentielle

| Outil | Utilisation |
|---|---|
| Test z | σ connu ou grand échantillon (n ≥ 30) |
| Test t de Student | σ inconnu et petit échantillon |
| χ² d'indépendance | Lien entre deux variables qualitatives |
| χ² d'adéquation | Répartition observée contre répartition théorique |
| Intervalle de confiance | x̄ ± coefficient × s / √n |

Chaque test énonce les hypothèses, calcule la statistique, la valeur critique et la p-value, puis conclut. La zone de rejet est tracée en rouge.

![Test z](docs/screenshots/17-z-test.png)

![Test du khi-deux](docs/screenshots/18-chi2.png)

## 10. Chapitre 3 : algèbre linéaire

Le module couvre la résolution de systèmes par la méthode de Gauss, le produit matriciel, le produit scalaire, le déterminant, l'inverse et les valeurs propres. Les matrices vont jusqu'à 10 × 10.

La méthode de Gauss affiche chaque opération sur les lignes :

![Méthode de Gauss](docs/screenshots/19-gauss.png)

Pour une matrice 2 × 2, la transformation du carré unité est dessinée, ce qui illustre le sens géométrique du déterminant :

![Déterminant et inverse](docs/screenshots/20-determinant.png)

## 11. Historique et administration

Chaque calcul lancé est enregistré. L'utilisateur peut le revoir, l'exporter en CSV ou le supprimer.

![Historique](docs/screenshots/21-history.png)

L'administration Django (`/admin/`) propose pour les jeux de données des colonnes d'information, des filtres, une recherche, l'affichage des colonnes en « inline », un aperçu en lecture seule des premières lignes et l'action « Exporter la sélection en CSV ».

![Liste des jeux de données](docs/screenshots/22-admin.png)

![Détail d'un jeu de données](docs/screenshots/23-admin-dataset.png)

Le tableau de bord présente les analyses par jour et les outils les plus utilisés, obtenus avec des requêtes d'agrégation (`annotate`, `Count`, `TruncDate`).

![Tableau de bord](docs/screenshots/24-dashboard.png)

## 12. Sécurité

- Les pages de l'application exigent une connexion, et chaque requête est filtrée par propriétaire : ouvrir les données d'un autre utilisateur renvoie une erreur 404.
- La protection CSRF de Django s'applique aux formulaires.
- La taille des fichiers et des calculs est limitée.
- Les exports neutralisent les cellules qu'un tableur pourrait exécuter comme des formules.
- La clé secrète et les réglages locaux restent dans `.env`, exclu du dépôt Git.

La configuration fournie est destinée à un usage local (`DEBUG=1`) et devrait être durcie avant toute mise en ligne.

## 13. Tests et validation

```bash
python -m pytest
```

Les 42 tests vérifient les calculs et les parcours principaux : comptes, import, nettoyage, graphiques, cloisonnement des données et administration. Les résultats sont notamment comparés aux exemples des cours.

| Exemple | Résultat obtenu |
|---|---|
| Urne : 5 boules rouges sur 8 | P = 0,625 |
| Machine à bouteilles (test z) | z = −2,5 ; p ≈ 0,0124 ; rejet à 5 % |
| Diamètre de pièces (test t) | t ≈ 2,37 ; valeur critique 2,262 |
| Mode d'étude et réussite (χ²) | χ² ≈ 8,08 ; rejet |
| Intervalle de confiance à 95 % | [491,08 ; 498,92] |

## 14. Limites et perspectives

La variance descriptive divise par n, comme au chapitre 1, avec une option n − 1 ; les tests utilisent n − 1, comme au chapitre 2. La configuration PostgreSQL est prévue mais n'a pas été testée. Parmi les évolutions possibles figurent l'analyse factorielle des correspondances, la régression multiple, l'export des résultats en PDF et le déploiement en ligne.

## 15. Conclusion

Statlab rassemble dans une même application les notions des trois chapitres et les relie à des données réelles ou saisies à la main. Le projet montre comment les bibliothèques Python du calcul scientifique s'intègrent à une application Django complète, avec des comptes, une administration et des tests. En affichant les formules et la démarche à côté des résultats, l'application sert aussi de support de révision.
