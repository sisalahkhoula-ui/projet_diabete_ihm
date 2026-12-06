# Aide au dépistage du diabète (Thème 6) - Projet IHM + IA, version v3

Projet de groupe, module GB 722 IHM, Master 1 Informatique Biomédicale.
Application d'aide au dépistage du diabète (dataset Pima) : le résultat est une aide à la décision, il ne remplace pas le jugement du médecin.

## Contenu
- `backend/` : API FastAPI (`/predict`, `/historique`, `/modele`, `/sante`, `/journal`) et modèle entraîné (`modele_diabete.pkl`, `metrics.json`).
- `frontend_v2/` : interface web (Streamlit, 5 pages) et interface mobile (`mobile.py`, 3 écrans).
- `frontend/` : première version de l'interface (v1).
- `data/` : jeu de données, tableau des problèmes (v3), modèle de grille d'audit croisé.
- `docs/captures/` : captures d'écran.

## Modèle
Pipeline scikit-learn : zéros traités comme valeurs manquantes, imputation par la médiane, normalisation, régression logistique. Classes équilibrées sur l'entraînement (400/400), jeu de test non modifié.
Exactitude 0,734 ; précision 0,607 ; rappel 0,685 ; F1 0,643 ; faux négatifs 17 sur 54.

## Installation
```bash
pip install -r requirements.txt
```

## Lancement
Terminal 1 (API) :
```bash
cd backend
uvicorn main:app --port 8000
```
Terminal 2 (interface web) :
```bash
cd frontend_v2
API_URL=http://localhost:8000 streamlit run app.py --server.port 8501
```
Terminal 3 (interface mobile) :
```bash
cd frontend_v2
API_URL=http://localhost:8000 streamlit run mobile.py --server.port 8502
```
Documentation de l'API : http://localhost:8000/docs

## Captures d'écran
![Accueil web](docs/captures/web_accueil.png)
![Formulaire](docs/captures/web_formulaire.png)
![Résultat](docs/captures/web_resultat.png)
![Historique](docs/captures/web_historique.png)
![Mobile - Analyse](docs/captures/mobile_analyse.png)

## Auteurs
Si Salah Khaoula, Kadouri Nour El Houda.
