
# DevSecOps - Automated Software Vulnerability Audit

Projet de Data Mining et DevSecOps : analyse de la qualité logicielle et détection des défauts à l'aide du Machine Learning.

## 1. Présentation du projet

L'objectif de ce projet est de développer un système intelligent capable d'analyser des projets logiciels, d'identifier les risques et de contribuer à une décision automatisée concernant leur déploiement.

Le système repose sur trois agents :

- **Agent 1 – Quality Agent :** prédiction des défauts logiciels avec Random Forest.
- **Agent 2 – Security Agent :** détection des vulnérabilités dans le code source avec un Transformer.
- **Agent 3 – Decision Agent :** décision finale concernant le déploiement avec Decision Tree.

## 2. Agent 1 – Software Quality Agent

L'Agent 1 est responsable de l'analyse de la qualité logicielle et de la prédiction des défauts.

Il utilise l'algorithme Random Forest entraîné sur le dataset NASA/PROMISE KC1.

### Fonctionnalités

- Chargement et exploration du dataset.
- Préparation des données.
- Sélection des caractéristiques numériques.
- Entraînement du modèle Random Forest.
- Évaluation des performances.
- Sauvegarde du modèle entraîné.
- Prédiction des défauts à partir de métriques logicielles.

## 3. Dataset

**Nom :** NASA/PROMISE KC1

- Nombre d'exemples : 2109
- Nombre de caractéristiques : 21
- Variable cible : `defects`
- Classes :
  - `False` : Sans défaut
  - `True` : Avec défaut

Le dataset contient 1783 exemples sans défaut et 326 exemples avec défaut.

## 4. Algorithme utilisé

Random Forest Classifier avec les paramètres suivants :

- `n_estimators = 300`
- `random_state = 42`
- `class_weight = balanced`
- `n_jobs = -1`

La séparation des données est effectuée avec :

- 80 % pour l'entraînement.
- 20 % pour le test.
- `stratify = y` pour conserver la distribution des classes.

## 5. Résultats de l'évaluation

Résultats obtenus sur l'ensemble de test :

| Métrique | Résultat |
|---|---:|
| Accuracy | 82.23 % |
| ROC-AUC | 82.58 % |
| Precision (défauts) | 44 % |
| Recall (défauts) | 55 % |
| F1-score (défauts) | 49 % |

### Matrice de confusion

Ordre des classes : False, True.

```text
[[311, 46],
 [ 29, 36]]
```

Le modèle présente une bonne capacité générale de classification, mais il ne détecte pas tous les exemples contenant des défauts. Cette limite doit être prise en compte dans la décision finale de déploiement.

## 6. Structure du projet

```text
DevSecOps-DataMining/
│
├── agents/
│   └── quality_agent.py
│
├── data/
│   ├── kc1.csv
│   └── README.md
│
├── models/
│   ├── quality_random_forest.joblib
│   ├── feature_importance.csv
│   └── confusion_matrix.png
│
├── reports/
│   ├── quality_evaluation.json
│   └── repository_analysis.json
│
├── explore_dataset.py
├── train_model.py
├── test_quality_agent.py
├── repository_analyzer.py
├── test_repository_analyzer.py
├── requirements.txt
└── README.md
```

## 7. Installation

Cloner le dépôt :

```bash
git clone https://github.com/saara-Hn/DevSecOps-DataMining.git
cd DevSecOps-DataMining
```

Créer un environnement virtuel :

```bash
python -m venv .venv
```

Activer l'environnement sous Windows :

```powershell
.venv\Scripts\Activate.ps1
```

Installer les dépendances :

```bash
pip install -r requirements.txt
```

Placer le dataset `kc1.csv` dans le dossier `data/`.

## 8. Entraînement du modèle

Exécuter :

```bash
python train_model.py
```

Cette commande entraîne le modèle et génère :

- `models/quality_random_forest.joblib`
- `models/feature_importance.csv`
- `reports/quality_evaluation.json`

## 9. Tester l'Agent 1

Exécuter :

```bash
python test_quality_agent.py
```

Les tests vérifient les prédictions, les probabilités, les entrées incomplètes et les valeurs invalides.

## 10. Utilisation de QualityAgent

Exemple d'utilisation :

```python
from agents.quality_agent import QualityAgent

agent = QualityAgent()

# Exemple : fournir les 21 métriques attendues
metrics = {
    # Ajouter ici les 21 caractéristiques du modèle
}

result = agent.analyze(metrics)

print(result)
```

La fonction retourne un résultat structuré contenant :

- `agent`
- `prediction`
- `label`
- `defect_probability`
- `model`

**Important :** les métriques produites par Lizard dans `repository_analyzer.py` ne correspondent pas directement aux 21 caractéristiques du dataset KC1. Une étape de compatibilité est nécessaire avant leur utilisation conjointe.

## 11. État actuel

L'Agent 1 dispose d'un modèle Random Forest entraîné, d'une fonction de prédiction, de scripts de test et de fichiers d'évaluation.

L'intégration avec les Agents 2 et 3 ainsi que l'application finale restent des étapes du projet.
