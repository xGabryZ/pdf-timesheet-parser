from fastapi import FastAPI, UploadFile, File
import fitz  # PyMuPDF
import tabula
import pandas as pd
import tempfile
import logging
import re
from datetime import datetime
import uvicorn
from config import app_config

# ================== CONFIGURAZIONE ==================
logging.basicConfig(level=app_config["log_level"])
app = FastAPI()

# ================== FUNZIONI UTILI ==================
def estrai_giorno_e_codice(token):
    match = re.match(r'^(\d{1,2})([A-Z]{1,3}\d*)$', token)
    if match:
        giorno = match.group(1).zfill(2)
        codice = match.group(2)
        return giorno, codice
    return None, token

def formatta_ore(val):
    try:
        val_float = float(val.replace(',', '.'))
        return f"{val_float:.2f}".replace('.', ',')
    except:
        return ""

def correggi_ore_iniziali(val):
    return val if not val.startswith(',') else '0' + val

def pulisci_tokens(tokens):
    result = []
    for t in tokens:
        t = t.strip()
        if not t:
            continue
        if t.startswith(','):
            t = '0' + t
        result.append(t)
    return result

# ================== LOGICA PRINCIPALE ==================
def analizza_riga(tokens, anno_mese, giorni_gia_usati=None):
    if not tokens:
        return None

    tokens = pulisci_tokens(tokens)

    if giorni_gia_usati is None:
        giorni_gia_usati = set()

    giorno, codice = estrai_giorno_e_codice(tokens[0])
    if not giorno:
        return None

    data_completa = f"{anno_mese}-{giorno}"
    if data_completa in giorni_gia_usati:
        return None
    giorni_gia_usati.add(data_completa)

    valori = tokens[1:]
    numerici = [v for v in valori if re.match(r'^\d+[,.]?\d*$', v)]
    testuali = [v for v in valori if not re.match(r'^\d+[,.]?\d*$', v)]

    ore_giornaliere = ""
    assenze_lista = []

    if numerici:
        ore_giornaliere = formatta_ore(correggi_ore_iniziali(numerici[0]))

    for i, motiv in enumerate(testuali):
        ore_ass = ""
        if len(numerici) > i + 1:
            ore_ass = formatta_ore(correggi_ore_iniziali(numerici[i + 1]))
        assenze_lista.append({
            "motivazione": motiv,
            "ore": ore_ass
        })

    return {
        "giorno": data_completa,
        "ore": ore_giornaliere,
        "assenze": assenze_lista
    }

# ================== ESTRAZIONE PDF ==================
def estrai_anno_e_mese_da_pagina(percorso_pdf, numero_pagina):
    doc = fitz.open(percorso_pdf)
    pagina = doc[numero_pagina]
    rettangolo = fitz.Rect(0, 100, 200, 130)
    testo = pagina.get_text("text", clip=rettangolo)

    pattern = r"(GENNAIO|FEBBRAIO|MARZO|APRILE|MAGGIO|GIUGNO|LUGLIO|AGOSTO|SETTEMBRE|OTTOBRE|NOVEMBRE|DICEMBRE)\s+(\d{4})"
    match = re.search(pattern, testo, re.IGNORECASE)

    mesi_map = {
        "GENNAIO": "01", "FEBBRAIO": "02", "MARZO": "03",
        "APRILE": "04", "MAGGIO": "05", "GIUGNO": "06",
        "LUGLIO": "07", "AGOSTO": "08", "SETTEMBRE": "09",
        "OTTOBRE": "10", "NOVEMBRE": "11", "DICEMBRE": "12"
    }

    if match:
        mese = mesi_map[match.group(1).upper()]
        anno = match.group(2)
        return f"{anno}-{mese}"

    return datetime.now().strftime("%Y-%m")

def estrai_tabelle_pdf(percorso_pdf):
    doc = fitz.open(percorso_pdf)
    risultati_finali = []
    giorni_gia_usati = set()

    for i in range(doc.page_count):
        anno_mese = estrai_anno_e_mese_da_pagina(percorso_pdf, i)
        area_tabella = (242, 409, 615, 475)

        tabelle = tabula.read_pdf(
            percorso_pdf,
            pages=i + 1,
            multiple_tables=True,
            area=area_tabella
        )

        for df in tabelle or []:
            if df.empty:
                continue
            for _, riga in df.iterrows():
                riga_testo = ' '.join(str(c) for c in riga if pd.notnull(c))
                tokens = re.split(r'\s+', riga_testo)
                risultato = analizza_riga(tokens, anno_mese, giorni_gia_usati)
                if risultato:
                    risultati_finali.append(risultato)

    return risultati_finali

# ================== API ==================
@app.post("/upload")
async def upload_pdf_endpoint(file: UploadFile = File(...)):
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp_file:
        tmp_file.write(await file.read())
        percorso_tmp = tmp_file.name

    dati = estrai_tabelle_pdf(percorso_tmp)
    return {"giorni": dati}

# ================== AVVIO SERVER ==================
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
