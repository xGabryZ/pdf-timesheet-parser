# PDF Timesheet Parser – FastAPI

API FastAPI per l’estrazione e normalizzazione di fogli presenze da PDF.
Il progetto analizza tabelle(Buste paga) PDF e restituisce giorni lavorativi, ore lavorate
e **più assenze/motivazioni per lo stesso giorno** in modo dinamico.

## 🚀 Funzionalità

- Upload PDF tramite API REST
- Estrazione automatica di:
  - Giorno
  - Ore lavorate
  - Assenze multiple (permessi, malattia, ferie, ecc.)
- Supporto a PDF complessi (tabelle spezzate)
- Output JSON pronto per frontend o database
- Parsing robusto con correzione errori tipici OCR

## 🛠️ Tecnologie

- Python 3.10+
- FastAPI
- PyMuPDF (fitz)
- Tabula-py
- Pandas
- Uvicorn

## 📦 Installazione

```bash
git clone https://github.com/tuo-username/pdf-timesheet-parser.git
cd pdf-timesheet-parser
python -m venv venv
source venv/bin/activate   # Linux/Mac
venv\Scripts\activate      # Windows
pip install -r requirements.txt
