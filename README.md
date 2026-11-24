# Agent 2: Security Agent (DevSecOps-DataMining)

This module implements the automated vulnerability detection security agent using a fine-tuned CodeBERT transformer model.

## 📂 Project Structure
- `agents/security_agent.py`: Main implementation of the `SecurityAgent` class and inference logic.
- `train_security_model.py`: Script used to train and fine-tune the CodeBERT model.
- `test_security_agent.py`: Unit tests verifying safe code, vulnerable code (e.g., `strcpy`), and error handling.
- `requirements.txt`: Required Python dependencies.

## ⚙️ Setup & Installation
1. Create and activate a virtual environment:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1