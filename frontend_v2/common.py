import os
import requests
import streamlit as st

API = os.getenv("API_URL", "http://localhost:8000")

# (clé API, libellé, unité, aide, min, max, pas, requis, valeur par défaut pour curseur mobile)
CHAMPS = [
    ("Pregnancies", "Nombre de grossesses", "", "Nombre total, 0 si aucune.", 0.0, 20.0, 1.0, False, 1.0),
    ("Glucose", "Glycémie", "mg/dL", "Glycémie à jeun, par exemple 117.", 40.0, 500.0, 1.0, True, 110.0),
    ("BloodPressure", "Tension diastolique", "mmHg", "Le deuxième chiffre de la tension.", 30.0, 200.0, 1.0, False, 72.0),
    ("SkinThickness", "Pli cutané (triceps)", "mm", "Laisser vide si non mesuré.", 5.0, 100.0, 1.0, False, 23.0),
    ("Insulin", "Insuline", "µU/mL", "Laisser vide si non dosée.", 10.0, 900.0, 1.0, False, 80.0),
    ("BMI", "IMC", "kg/m²", "Poids (kg) divisé par taille (m) au carré.", 10.0, 70.0, 0.1, True, 28.0),
    ("DiabetesPedigreeFunction", "Antécédents familiaux (indice)", "", "Indice du dossier, entre 0,05 et 2,5.", 0.05, 2.5, 0.01, False, 0.4),
    ("Age", "Âge", "ans", "Âge en années.", 15.0, 100.0, 1.0, True, 35.0),
]
STYLE_NIVEAU = {
    "Faible": ("#1E7B45", "✅", "Pas d'orientation systématique ; conseil de prévention possible."),
    "Moyen": ("#B45309", "⚠️", "À surveiller ; avis du médecin à envisager selon le contexte."),
    "Élevé": ("#B3261E", "🔴", "Envisager une orientation vers le médecin pour un bilan."),
}
MAJ = "30 novembre 2026"
CONTACT = "contact : sisalahkhoula@gmail.com"

CSS = """
<style>
.bandeau{background:#1F3A5F;color:#fff;padding:.7rem 1rem;border-radius:8px;margin-bottom:.5rem}
.avert{background:#fff;border-left:6px solid #B45309;padding:.6rem 1rem;border-radius:4px;color:#1B1B1B}
.resultat{background:#fff;border:3px solid var(--c);border-radius:10px;padding:1rem;color:#1B1B1B}
.resultat h2{color:var(--c);margin:0 0 .3rem 0}
.stButton>button,.stFormSubmitButton>button{min-height:3rem;font-size:1.05rem;margin-bottom:.3rem}
</style>
"""


def init():
    st.markdown(CSS, unsafe_allow_html=True)
    for k, v in {"n": 0, "resultat": None, "valeurs": None, "ident": "", "message": None}.items():
        st.session_state.setdefault(k, v)


def appel(methode, chemin, **kw):
    try:
        r = requests.request(methode, API + chemin, timeout=10, **kw)
    except requests.RequestException:
        return None, "Le service d'analyse ne répond pas. Vérifiez qu'il est lancé, puis réessayez."
    if r.status_code >= 400:
        try:
            return None, r.json().get("detail", "Une erreur est survenue.")
        except ValueError:
            return None, "Une erreur est survenue. Réessayez."
    return r.json(), None


def journal(action, canal="web"):
    """Envoie une action au journal du back-end (TP 4). Silencieux si l'endpoint n'existe pas encore."""
    try:
        requests.post(API + "/journal", json={"action": action, "canal": canal,
                                              "testeur": st.session_state.get("testeur", "")}, timeout=2)
    except requests.RequestException:
        pass


def entete(*fil):
    st.markdown("<div class='bandeau'><b>🩺 Aide au dépistage du diabète</b></div>", unsafe_allow_html=True)
    st.caption("📍 " + " › ".join(fil))  # fil d'Ariane
    st.markdown("<div class='avert'>ℹ️ Outil d'aide au dépistage, pas un diagnostic. "
                "La décision revient au professionnel de santé.</div>", unsafe_allow_html=True)
    st.write("")


def carte_resultat(res):
    couleur, icone, phrase = STYLE_NIVEAU[res["niveau"]]
    pct = round(res["confiance"] * 100)
    st.markdown(
        f"<div class='resultat' style='--c:{couleur}'>"
        f"<h2>{icone} Risque estimé : {pct} % — {res['niveau']}</h2>"
        f"<p>{phrase}</p>"
        f"<p><small>Estimation incertaine : le modèle laisse passer environ 3 patientes diabétiques "
        f"sur 10 et déclenche environ 4 fausses alertes sur 10. Calculé en {res['duree_ms']} ms.</small></p>"
        f"</div>", unsafe_allow_html=True)


def tableau_valeurs(valeurs):
    lignes = []
    for cle, lib, unite, *_ in CHAMPS:
        v = valeurs.get(cle)
        lignes.append({"Mesure": lib, "Valeur": "inconnue" if v is None else f"{v:g} {unite}".strip()})
    st.dataframe(lignes, hide_index=True, use_container_width=True)


def enregistrer(decision):
    rep, err = appel("POST", "/historique", json={
        "identifiant": st.session_state.ident, "valeurs": st.session_state.valeurs,
        "probabilite": st.session_state.resultat["confiance"],
        "niveau": st.session_state.resultat["niveau"], "decision": decision})
    return rep, err
