# Audit automatisé de vulnérabilités logicielles (DevSecOps)

Projet 11 de Data Mining, 4ème année Ingéniorat. Le système analyse un dépôt de code
C/C++ et bloque automatiquement les déploiements à risque.

## Architecture

```text
            Dépôt C/C++ ou code collé dans l'interface
                              |
               analysis/ : extraction des fonctions
                    |                        |
     Agent 1 : Qualité              Agent 2 : Sécurité
     Random Forest (NASA KC1)       CodeBERT (DiverseVul)
     21 métriques par fonction      code source par fonction
                    |                        |
                    +-----------+------------+
                                |
                    Agent 3 : Décision
                    arbre de décision
                                |
              PASS / REVIEW / BLOCK / NOT_READY
```

| Verdict | Signification | Code de sortie |
|---|---|---|
| `PASS` | risque faible, déploiement autorisé | 0 |
| `BLOCK` | risque élevé, déploiement bloqué | 1 |
| `NOT_READY` | analyse incomplète ou erreur | 2 |
| `REVIEW` | risque incertain, revue humaine requise | 3 |

Seul `PASS` renvoie 0 : une chaîne CI/CD s'arrête dans tous les autres cas.

## Installation (Windows PowerShell, Python 3.13)

```powershell
git clone https://github.com/saara-Hn/DevSecOps-DataMining.git
cd DevSecOps-DataMining
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Téléchargez ensuite les poids de CodeBERT (environ 476 Mo) :
[model.safetensors](https://drive.google.com/file/d/1LWREos7gpUDQlgzK8q5qdgr9ypxhOZ_J/view?usp=sharing),
à placer dans `models/security_model/`. Les deux autres modèles sont dans le dépôt.

## Utilisation

Interface web, puis ouvrir http://127.0.0.1:8000 :

```powershell
python app.py
```

Ligne de commande :

```powershell
python orchestrator.py demo_repositories/3_code_dangereux
```

Tests :

```powershell
python -m unittest discover -s tests -t .
```

Chaque analyse écrit un fichier par agent dans `reports/results/`, conforme aux schémas
de `contracts/`. Les résultats d'entraînement sont dans `reports/evaluation/`.

## Organisation

| Dossier ou fichier | Contenu |
|---|---|
| `config.py` | tous les chemins et constantes |
| `orchestrator.py` | coordination des agents, code de sortie |
| `app.py`, `web/` | interface de démonstration |
| `agents/` | les trois agents |
| `analysis/` | extraction des fonctions, 21 métriques KC1 |
| `training/` | scripts d'entraînement et d'évaluation |
| `notebooks/` | entraînement d'origine de CodeBERT (Colab) |
| `models/` | modèles entraînés |
| `contracts/` | schémas JSON des résultats |
| `reports/evaluation/` | évaluation des modèles |
| `reports/results/` | résultats des analyses (non versionnés) |
| `demo_repositories/` | dépôts d'exemple |
| `tests/` | tests automatisés |

## Réentraînement (facultatif)

```powershell
python -m training.train_quality_model
python -m training.train_security_model
python -m training.build_decision_dataset
python -m training.train_decision_model
```

- La première commande recalcule l'évaluation d'Agent 1. Ajoutez `--save-model` pour
  remplacer le modèle.
- La deuxième demande un GPU et écrit dans `models/security_model_retrained/`. Pour
  adopter ce modèle, copiez ses fichiers dans `models/security_model/`.
- Les deux dernières sont à relancer après tout changement d'Agent 1 ou d'Agent 2.
- Les trois dernières demandent
  [DiverseVul](https://drive.google.com/file/d/1m_Vs4Uy4PUSAnO1ZdBjDdd5Dmk3Svpqv/view?usp=sharing)
  dans `data/`.

## Limites

Les résultats et leurs conditions de mesure sont dans `reports/evaluation/`. Le système
aide à la revue de code et ne la remplace pas.
