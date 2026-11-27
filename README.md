# Agent 2: Security Agent (Vulnerability Detection)

This module implements the automated vulnerability detection security agent using a fine-tuned CodeBERT transformer model.

## 📂 Project Structure

```text
DevSecOps-DataMining/
├── agents/
│   ├── __init__.py
│   └── security_agent.py          # Core security analysis agent
├── data/
│   └── diversevul_20230702.json     # [External] Training dataset (Download required)
├── models/
│   └── security_model/
│       ├── config.json
│       ├── model.safetensors        # [External] Model weights (Download required)
│       ├── tokenizer.json
│       └── tokenizer_config.json
├── notebooks/
│   └── security_training_pipeline 1.ipynb  # Model training & evaluation notebook
├── .gitignore
├── README.md
├── requirements.txt               # Project dependencies
├── security_result.json           # Sample standardized JSON output
├── security_result.schema.json    # Output validation schema
├── test_security_agent.py         # Unit tests
└── train_security_model.py        # Training script

```

##  Étape 1 : Téléchargement des fichiers volumineux requis

Pour maintenir ce dépôt GitHub léger, les poids du modèle binaire et l'ensemble de données sont hébergés sur Google Drive. Avant d'exécuter le code, veuillez télécharger ces deux fichiers et les placer dans leurs dossiers respectifs :

1. **Poids du modèle (`model.safetensors` ~476 Mo)** :
* **Lien de téléchargement** : [Télécharger model.safetensors depuis Google Drive](https://drive.google.com/file/d/1LWREos7gpUDQlgzK8q5qdgr9ypxhOZ_J/view?usp=sharing)
* **Emplacement cible** : Placez-le à l'intérieur de `models/security_model/` (aux côtés de `config.json`).


2. **Dataset (`diversevul_20230702.json`)** *(Optionnel - requis uniquement pour le réentraînement)* :
* **Lien de téléchargement** : [Télécharger le jeu de données depuis Google Drive](https://drive.google.com/file/d/1m_Vs4Uy4PUSAnO1ZdBjDdd5Dmk3Svpqv/view?usp=sharing)
* **Emplacement cible** : Placez-le à l'intérieur du dossier `data/`.



##  Étape 2 : Configuration et Installation

1. **Cloner le dépôt et basculer sur la branche** :
```bash
git clone <your-repo-url>
cd DevSecOps-DataMining
git checkout feature/security-agent

```


2. **Créer et activer un environnement virtuel (Windows PowerShell)** :
```bash
python -m venv .venv
.\.venv\Scripts\Activate.ps1

```


3. **Installer les dépendances** :
```bash
pip install -r requirements.txt

```



## 🚀 Étape 3 : Vérification et Utilisation

* **Exécuter les tests unitaires (Pour vérifier que tout fonctionne)** :
```bash
python test_security_agent.py

```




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
