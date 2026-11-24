import os
import json
import shutil
import gc
import torch
import torch.nn.functional as F
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_recall_fscore_support, confusion_matrix
from torch.utils.data import Dataset, DataLoader
from torch.optim import AdamW
from transformers import RobertaTokenizer, RobertaForSequenceClassification, Trainer, TrainingArguments

# تنظيف الذاكرة
gc.collect()
torch.cuda.empty_cache()

torch.manual_seed(42)
np.random.seed(42)
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print(f"🚀 Appareil utilisé : {device}")

# قراءة الملف بطريقة مبسطة وآمنة تماماً
file_path = 'diversevul_20230702.json'
if not os.path.exists(file_path):
    raise FileNotFoundError(f"❌ Le fichier {file_path} est introuvable ! Veuillez le téléverser sur Colab.")

print("⏳ Lecture des données en cours...")
data = []
with open(file_path, 'r', encoding='utf-8') as f:
    for line in f:
        line = line.strip()
        if line:
            try:
                item = json.loads(line)
                code = item.get('func') or item.get('code') or item.get('text')
                
                # استخراج التصنيف بدقة لضمان قراءة الفئتين 0 و 1
                target = None
                for key in ['target', 'label', 'vuln', 'vulnerable', 'is_vulnerable']:
                    if key in item and item[key] is not None:
                        val = item[key]
                        if isinstance(val, bool):
                            target = 1 if val else 0
                        else:
                            try:
                                target = int(val)
                            except:
                                pass
                        break

                if code is not None and target is not None:
                    code_str = str(code).strip()
                    if len(code_str) > 5 and target in [0, 1]:
                        data.append({'code': code_str, 'label': target})
            except:
                continue

df = pd.DataFrame(data)
print(f"✅ Nombre total d'enregistrements lus : {len(df)}")

# ==========================================
# التعديل هنا: أخذ عينة متوازنة تماماً لمنع الانحياز
# ==========================================
print("\n📊 Distribution originale des classes :")
print(df['label'].value_counts().sort_index())

class_counts = df['label'].value_counts()
if not {0, 1}.issubset(set(class_counts.index)):
    raise ValueError("❌ Le dataset doit contenir les deux classes 0 et 1.")

class_0_count = int(class_counts[0])
class_1_count = int(class_counts[1])

# تحديد العدد لكل فئة (بحد أقصى 2500 لكل فئة ليصبح المجموع الكلي 5000 عينة متوازنة)
n_per_class = min(2500, class_0_count, class_1_count)

df_class_0 = df[df['label'] == 0].sample(n=n_per_class, random_state=42)
df_class_1 = df[df['label'] == 1].sample(n=n_per_class, random_state=42)

df = pd.concat([df_class_0, df_class_1], ignore_index=True)
df = df.sample(frac=1, random_state=42).reset_index(drop=True)

print(f"\n⚡ Échantillon utilisé : {len(df)}")
print("\n✅ Distribution équilibrée des classes :")
print(df['label'].value_counts().sort_index())

texts = df['code'].tolist()
labels = df['label'].tolist()
del df
gc.collect()

# التقسيم الطبقي الدقيق (Stratified Split) بالنسب: 80% تدريب، 10% تحقق، 10% اختبار
use_stratify = labels if len(set(labels)) > 1 else None
train_texts, temp_texts, train_labels, temp_labels = train_test_split(
    texts, labels, test_size=0.20, random_state=42, stratify=use_stratify
)

use_stratify_temp = temp_labels if len(set(temp_labels)) > 1 else None
val_texts, test_texts, val_labels, test_texts_labels = train_test_split(
    temp_texts, temp_labels, test_size=0.50, random_state=42, stratify=use_stratify_temp
)

print(f"📊 Distribution des échantillons : Entraînement = {len(train_texts)} | Validation = {len(val_texts)} | Test = {len(test_texts)}")

model_name = "microsoft/codebert-base"
tokenizer = RobertaTokenizer.from_pretrained(model_name)

class VulnerabilityDataset(Dataset):
    def __init__(self, encodings, labels):
        self.encodings = encodings
        self.labels = labels
    def __getitem__(self, idx):
        item = {key: val[idx].clone().detach() for key, val in self.encodings.items()}
        item['labels'] = torch.tensor(self.labels[idx], dtype=torch.long)
        return item
    def __len__(self):
        return len(self.labels)

# رفع الحد الأقصى لطول الكود إلى 256 لتجنب الاقتطاع
max_len = 256
train_encodings = tokenizer(train_texts, truncation=True, padding=True, max_length=max_len, return_tensors="pt")
val_encodings = tokenizer(val_texts, truncation=True, padding=True, max_length=max_len, return_tensors="pt")
test_encodings = tokenizer(test_texts, truncation=True, padding=True, max_length=max_len, return_tensors="pt")

train_dataset = VulnerabilityDataset(train_encodings, train_labels)
val_dataset = VulnerabilityDataset(val_encodings, val_labels)

# تم تصحيح الخطأ البرمجي هنا واستخدام test_texts_labels بدلاً من val_labels
test_dataset = VulnerabilityDataset(test_encodings, test_texts_labels)

model = RobertaForSequenceClassification.from_pretrained(model_name, num_labels=2)
model.to(device)

training_args = TrainingArguments(
    output_dir='./results',
    num_train_epochs=2,
    per_device_train_batch_size=8,
    per_device_eval_batch_size=8,
    eval_strategy="epoch",
    save_strategy="epoch",
    load_best_model_at_end=True,
    report_to="none"
)

optimizer = AdamW(model.parameters(), lr=2e-5)
trainer = Trainer(model=model, args=training_args, train_dataset=train_dataset, eval_dataset=val_dataset, optimizers=(optimizer, None))

print("🚀 Début de l'entraînement en cours...")
trainer.train()

save_path = "./security_model_saved"
model.save_pretrained(save_path)
tokenizer.save_pretrained(save_path)

# التقييم والاستدلال لإخراج المتغيرات لـ Agent 3
test_loader = DataLoader(test_dataset, batch_size=8, shuffle=False)
model.eval()
all_preds = []
all_probs = []
all_true_labels = []

with torch.no_grad():
    for batch in test_loader:
        input_ids = batch['input_ids'].to(device)
        attention_mask = batch['attention_mask'].to(device)
        outputs = model(input_ids, attention_mask=attention_mask)

        probs = F.softmax(outputs.logits, dim=1)[:, 1].cpu().tolist()
        preds = torch.argmax(outputs.logits, dim=1).cpu().tolist()

        all_probs.extend(probs)
        all_preds.extend(preds)
        all_true_labels.extend(batch['labels'].tolist())

accuracy = accuracy_score(all_true_labels, all_preds)
precision, recall, f1, _ = precision_recall_fscore_support(all_true_labels, all_preds, average='binary', zero_division=0)
cm = confusion_matrix(all_true_labels, all_preds).tolist()

vulnerable_count = int(sum(1 for p in all_preds if p == 1))
avg_vuln_prob = round(float(np.mean(all_probs)), 4)

# توليد ملف النتائج المتوافق مع Agent 3
result_data = {
    "agent": "security",
    "status": "completed",
    "repository": "saara-Hn/DevSecOps-DataMining",
    "vulnerable": bool(vulnerable_count > 0),
    "vulnerability_probability": avg_vuln_prob,
    "metrics": {
        "total_samples_analyzed": len(test_texts),
        "evaluation": {
            "accuracy": round(accuracy, 4),
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1_score": round(f1, 4),
            "confusion_matrix": cm
        }
    }
}

with open('security_result.json', 'w', encoding='utf-8') as f:
    json.dump(result_data, f, indent=4, ensure_ascii=False)

# توليد Schema محسن واحترافي
schema_data = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "title": "SecurityAgentResult",
    "type": "object",
    "required": ["agent", "status", "repository", "vulnerable", "vulnerability_probability", "metrics"],
    "properties": {
        "agent": {"type": "string", "const": "security"},
        "status": {"type": "string", "enum": ["completed", "partial", "failed"]},
        "repository": {"type": "string"},
        "vulnerable": {"type": "boolean"},
        "vulnerability_probability": {
            "type": "number",
            "minimum": 0.0,
            "maximum": 1.0
        },
        "metrics": {"type": "object"}
    }
}

with open('security_result.schema.json', 'w', encoding='utf-8') as f:
    json.dump(schema_data, f, indent=4, ensure_ascii=False)

shutil.make_archive('security_model_saved', 'zip', './security_model_saved')

print("\n🎉 Exécution terminée avec succès et tous les fichiers de sortie ont été générés !")
print(f"📊 Accuracy: {accuracy:.4f} | Precision: {precision:.4f} | Recall: {recall:.4f} | F1: {f1:.4f}")
print("📉 Confusion Matrix:")
for row in cm:
    print(row)