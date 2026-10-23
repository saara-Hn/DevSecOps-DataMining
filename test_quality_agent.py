
import pandas as pd
from agents.quality_agent import QualityAgent

# Lire le dataset
df = pd.read_csv("data/kc1.csv")

# Récupérer les métriques de la première ligne
features = [
    column for column in df.columns
    if column != "defects"
]

sample = df.iloc[0][features].to_dict()

# Tester l'agent
agent = QualityAgent()
result = agent.analyze(sample)

print("--- Résultat de Quality Agent ---")
print(result)
