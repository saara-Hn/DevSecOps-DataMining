# 🛡️ Agent 2: Security Agent (Vulnerability Detection)

This module implements the automated vulnerability detection security agent using a fine-tuned CodeBERT transformer model.

---

## 📁 Project Structure


DevSecOps-DataMining/
├── agents/
│   ├── __init__.py
│   └── security_agent.py          # Core security analysis agent
├── data/
│   └── diversevul_20230702.json   # [External] Training dataset (Download required)
├── models/
│   └── security_model/      # Fine-tuned model directory
│       ├── config.json
│       ├── model.safetensors      # [External] Model weights (Download required)
│       ├── tokenizer.json
│       └── tokenizer_config.json
├── notebooks/
│   └── security_training_pipeline 1.ipynb    # Model training & evaluation notebook
├── .gitignore
├── README.md
├── requirements.txt               # Project dependencies
├── security_result.json           # Sample standardized JSON output
├── security_result.schema.json    # Output validation schema
├── test_security_agent.py         # Unit tests
└── train_security_model.py        # Training script


---

## 📥 Étape 1 : Téléchargement des fichiers volumineux requis

Pour maintenir ce dépôt GitHub léger, les poids du modèle binaire et l'ensemble de données sont hébergés sur Google Drive. **Avant d'exécuter le code, veuillez télécharger ces deux fichiers et les placer dans leurs dossiers respectifs :**

1. **Poids du modèle (`model.safetensors` ~476 Mo) :**
* **Lien de téléchargement :** [Télécharger model.safetensors depuis Google Drive](https://drive.google.com/file/d/1LWREos7gpUDQlgzK8q5qdgr9ypxhOZ_J/view?usp=sharing)
* **Emplacement cible :** Placez-le à l'intérieur de `models/security_model/` (aux côtés de `config.json` et `tokenizer.json`).


2. Dataset (`diversevul_20230702.json`) *(Optionnel — requis uniquement pour le réentraînement)* :**
* **Lien de téléchargement :** [Télécharger le jeu de données depuis Google Drive](https://drive.google.com/file/d/1m_Vs4Uy4PUSAnO1ZdBjDdd5Dmk3Svpqv/view?usp=sharing)
* **Emplacement cible :** Placez-le à l'intérieur du dossier `data/`.



---

## ⚙️ Étape 2 : Configuration et Installation

1. **Cloner le dépôt et basculer sur la branche :**
```bash
git clone <your-repo-url>
cd DevSecOps-DataMining
git checkout feature/security-agent

```


2. **Créer et activer un environnement virtuel (Windows PowerShell) :**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1

```


3. **Installer les dépendances :**
```bash
pip install -r requirements.txt

```



---

## 🚀 Étape 3 : Vérification et Utilisation

* **Exécuter les tests unitaires (Pour vérifier que tout fonctionne) :**
```bash
python test_security_agent.py

```


