# Dataset KC1

Ce dossier contient le dataset NASA/PROMISE KC1 utilisé par le Quality Agent pour entraîner et évaluer le modèle Random Forest.

Le fichier `kc1.csv` est volontairement exclu du dépôt Git afin d'éviter de versionner directement les données.

Pour exécuter l'entraînement, placez le fichier `kc1.csv` dans ce dossier, puis lancez :

```powershell
python train_model.py
```
