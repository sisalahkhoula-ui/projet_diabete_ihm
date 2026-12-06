import json
import sqlite3
import time
from datetime import datetime
from pathlib import Path
from typing import Literal, Optional

import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

BASE = Path(__file__).parent
MODELE = joblib.load(BASE / "modele_diabete.pkl")
DB = BASE / "historique.db"

COLONNES = ["Pregnancies", "Glucose", "BloodPressure", "SkinThickness",
            "Insulin", "BMI", "DiabetesPedigreeFunction", "Age"]

# champ: (libellé, unité, min, max)
LIMITES = {
    "Pregnancies": ("Nombre de grossesses", "", 0, 20),
    "Glucose": ("Glycémie", "mg/dL", 40, 500),
    "BloodPressure": ("Tension diastolique", "mmHg", 30, 200),
    "SkinThickness": ("Pli cutané", "mm", 5, 100),
    "Insulin": ("Insuline", "µU/mL", 10, 900),
    "BMI": ("IMC", "kg/m²", 10, 70),
    "DiabetesPedigreeFunction": ("Antécédents familiaux (indice)", "", 0.05, 2.5),
    "Age": ("Âge", "ans", 15, 100),
}
REQUIS = ["Glucose", "BMI", "Age"]
AVERTISSEMENT = "Outil d'aide au dépistage, pas un diagnostic. La décision revient au professionnel."


def _champ(nom):
    _, _, mini, maxi = LIMITES[nom]
    return Field(None, ge=mini, le=maxi)


class Mesures(BaseModel):
    Pregnancies: Optional[float] = _champ("Pregnancies")
    Glucose: Optional[float] = _champ("Glucose")
    BloodPressure: Optional[float] = _champ("BloodPressure")
    SkinThickness: Optional[float] = _champ("SkinThickness")
    Insulin: Optional[float] = _champ("Insulin")
    BMI: Optional[float] = _champ("BMI")
    DiabetesPedigreeFunction: Optional[float] = _champ("DiabetesPedigreeFunction")
    Age: Optional[float] = _champ("Age")


class Enregistrement(BaseModel):
    identifiant: str = ""
    valeurs: Mesures
    probabilite: float
    niveau: str
    decision: Literal["Orienter vers le médecin", "Conseil de prévention"]


app = FastAPI(title="API Aide au dépistage du diabète")


@app.exception_handler(RequestValidationError)
async def erreurs_lisibles(request: Request, exc: RequestValidationError):
    messages = []
    for err in exc.errors():
        nom = err["loc"][-1]
        if nom in LIMITES:
            lib, unite, mini, maxi = LIMITES[nom]
            u = f" {unite}" if unite else ""
            if err["type"] in ("greater_than_equal", "less_than_equal"):
                messages.append(f"{lib} : la valeur doit être comprise entre {mini} et {maxi}{u}.")
            else:
                messages.append(f"{lib} : saisissez un nombre.")
        else:
            messages.append("Les données envoyées sont incomplètes ou mal formées.")
    return JSONResponse(status_code=422, content={"detail": " ".join(messages)})


def _connexion():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    con.execute("""CREATE TABLE IF NOT EXISTS analyses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date TEXT, identifiant TEXT, valeurs TEXT,
        probabilite REAL, niveau TEXT, decision TEXT)""")
    return con


def _niveau(p: float) -> str:
    if p >= 0.5:
        return "Élevé"
    if p >= 0.3:
        return "Moyen"
    return "Faible"


@app.get("/sante")
def sante():
    return {"statut": "Le service fonctionne."}


@app.post("/predict")
def predict(m: Mesures):
    manquants = [LIMITES[c][0] for c in REQUIS if getattr(m, c) is None]
    if manquants:
        raise HTTPException(422, "Champs obligatoires manquants : " + ", ".join(manquants) + ".")
    ligne = {c: (np.nan if getattr(m, c) is None else getattr(m, c)) for c in COLONNES}
    X = pd.DataFrame([ligne], columns=COLONNES)
    debut = time.perf_counter()
    proba = float(MODELE.predict_proba(X)[0, 1])
    duree = (time.perf_counter() - debut) * 1000
    return {
        "classe": "Risque élevé" if proba >= 0.5 else "Risque non élevé",
        "confiance": round(proba, 3),
        "niveau": _niveau(proba),
        "duree_ms": round(duree, 1),
        "avertissement": AVERTISSEMENT,
    }


@app.post("/historique")
def enregistrer(e: Enregistrement):
    con = _connexion()
    con.execute(
        "INSERT INTO analyses (date, identifiant, valeurs, probabilite, niveau, decision) VALUES (?,?,?,?,?,?)",
        (datetime.now().strftime("%Y-%m-%d %H:%M"), e.identifiant.strip(),
         json.dumps(e.valeurs.model_dump()), e.probabilite, e.niveau, e.decision))
    con.commit()
    con.close()
    return {"message": "Analyse enregistrée dans l'historique."}


@app.get("/historique")
def historique(limite: int = 50):
    con = _connexion()
    lignes = con.execute("SELECT * FROM analyses ORDER BY id DESC LIMIT ?", (limite,)).fetchall()
    con.close()
    return [{**dict(l), "valeurs": json.loads(l["valeurs"])} for l in lignes]


@app.delete("/historique/{analyse_id}")
def supprimer(analyse_id: int):
    con = _connexion()
    cur = con.execute("DELETE FROM analyses WHERE id = ?", (analyse_id,))
    con.commit()
    con.close()
    if cur.rowcount == 0:
        raise HTTPException(404, "Cette analyse n'existe plus dans l'historique.")
    return {"message": "Analyse supprimée."}


@app.get("/modele")
def infos_modele():
    return json.loads((BASE / "metrics.json").read_text(encoding="utf-8"))


# ===================== TP 4 : journal (monitoring) =====================
import csv, threading
from datetime import datetime
from pathlib import Path

JOURNAL = Path(__file__).parent / "journal.csv"
_verrou = threading.Lock()

def ecrire_journal(action, canal="api", testeur="", detail=""):
    with _verrou:
        nouveau = not JOURNAL.exists()
        with open(JOURNAL, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if nouveau:
                w.writerow(["horodatage", "testeur", "canal", "action", "detail"])
            w.writerow([datetime.now().isoformat(timespec="seconds"), testeur, canal, action, detail])

class Evenement(BaseModel):
    action: str
    canal: str = "web"
    testeur: str = ""

@app.post("/journal")
def poster_journal(e: Evenement):
    ecrire_journal(e.action, e.canal, e.testeur)
    return {"message": "ok"}

@app.get("/journal")
def lire_journal():
    if not JOURNAL.exists():
        return []
    with open(JOURNAL, encoding="utf-8") as f:
        return list(csv.DictReader(f))

@app.middleware("http")
async def journaliser_erreurs(request, call_next):
    reponse = await call_next(request)
    if reponse.status_code >= 400 and request.url.path != "/journal":
        ecrire_journal("erreur", "api", "", f"{request.method} {request.url.path} -> {reponse.status_code}")
    return reponse
