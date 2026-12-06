import os

import requests
import streamlit as st

API = os.getenv("API_URL", "http://localhost:8000")

# Ordre du dossier patiente : (clé API, libellé, unité, aide, min, max, pas, requis)
CHAMPS = [
    ("Pregnancies", "Nombre de grossesses", "", "Nombre total, 0 si aucune.", 0, 20, 1, False),
    ("Glucose", "Glycémie", "mg/dL", "Glycémie à jeun, par exemple 117.", 40, 500, 1, True),
    ("BloodPressure", "Tension diastolique", "mmHg", "Le deuxième chiffre de la tension.", 30, 200, 1, False),
    ("SkinThickness", "Pli cutané (triceps)", "mm", "Laisser vide si non mesuré.", 5, 100, 1, False),
    ("Insulin", "Insuline", "µU/mL", "Laisser vide si non dosée.", 10, 900, 1, False),
    ("BMI", "IMC", "kg/m²", "Poids (kg) divisé par taille (m) au carré.", 10.0, 70.0, 0.1, True),
    ("DiabetesPedigreeFunction", "Antécédents familiaux (indice)", "", "Indice du dossier, entre 0,05 et 2,5.", 0.05, 2.5, 0.01, False),
    ("Age", "Âge", "ans", "Âge en années.", 15, 100, 1, True),
]
STYLE_NIVEAU = {
    "Faible": ("#1E7B45", "✅", "Pas d'orientation systématique ; conseil de prévention possible."),
    "Moyen": ("#B45309", "⚠️", "À surveiller ; avis du médecin à envisager selon le contexte."),
    "Élevé": ("#B3261E", "🔴", "Envisager une orientation vers le médecin pour un bilan."),
}

st.set_page_config(page_title="Aide au dépistage du diabète", page_icon="🩺", layout="wide")
st.markdown("""
<style>
.bandeau{background:#1F3A5F;color:#fff;padding:.7rem 1rem;border-radius:8px;margin-bottom:.5rem}
.avert{background:#fff;border-left:6px solid #B45309;padding:.6rem 1rem;border-radius:4px;color:#1B1B1B}
.resultat{background:#fff;border:3px solid var(--c);border-radius:10px;padding:1rem;color:#1B1B1B}
.resultat h2{color:var(--c);margin:0 0 .3rem 0}
.stButton>button,.stFormSubmitButton>button{min-height:3rem;font-size:1.05rem}
</style>""", unsafe_allow_html=True)

st.session_state.setdefault("n", 0)
st.session_state.setdefault("resultat", None)
st.session_state.setdefault("valeurs", None)
st.session_state.setdefault("ident", "")
st.session_state.setdefault("message", None)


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


with st.sidebar:
    st.header("Réglages")
    expert = st.toggle("Mode expert (sans aides)", value=False, help="Masque les aides sous les champs.")
    st.caption("Le thème clair ou sombre se choisit dans le menu ⋮ en haut à droite.")

st.markdown("<div class='bandeau'><b>Aide au dépistage du diabète</b></div>", unsafe_allow_html=True)
st.markdown("<div class='avert'>ℹ️ Outil d'aide au dépistage, pas un diagnostic. "
            "La décision revient au professionnel de santé.</div>", unsafe_allow_html=True)
st.write("")

col_saisie, col_resultat = st.columns(2, gap="large")

with col_saisie:
    st.subheader("1. Données de la patiente")
    with st.form("saisie"):
        ident = st.text_input("Identifiant de la patiente (facultatif)", key=f"ident_{st.session_state.n}")
        saisies = {}
        for cle, lib, unite, aide, mini, maxi, pas, requis in CHAMPS:
            etiquette = f"{lib} ({unite})" if unite else lib
            if requis:
                etiquette += " *"
            saisies[cle] = st.number_input(
                etiquette, min_value=float(mini), max_value=float(maxi), step=float(pas),
                value=None, key=f"{cle}_{st.session_state.n}")
            if not expert:
                st.caption(aide)
        st.caption("Champ marqué d'une étoile (*) : obligatoire. Un champ vide est traité comme « inconnu ».")
        c1, c2 = st.columns([2, 1])
        analyser = c1.form_submit_button("Analyser", type="primary", use_container_width=True)
        reinit = c2.form_submit_button("Réinitialiser", use_container_width=True)

if reinit:
    st.session_state.update(n=st.session_state.n + 1, resultat=None, valeurs=None, message=None)
    st.rerun()

if analyser:
    manquants = [c[1] for c in CHAMPS if c[7] and saisies[c[0]] is None]
    if manquants:
        st.session_state.resultat = None
        st.session_state.message = ("error", "Il manque : " + ", ".join(manquants) + ".")
    else:
        with st.spinner("Analyse en cours…"):
            rep, err = appel("POST", "/predict", json=saisies)
        if err:
            st.session_state.resultat = None
            st.session_state.message = ("error", err)
        else:
            st.session_state.update(resultat=rep, valeurs=saisies, ident=ident,
                                    message=("success", "Analyse terminée."))

with col_resultat:
    st.subheader("2. Résultat")
    res = st.session_state.resultat
    if res is None:
        st.info("En attente d'analyse.")
    else:
        couleur, icone, phrase = STYLE_NIVEAU[res["niveau"]]
        pct = round(res["confiance"] * 100)
        st.markdown(
            f"<div class='resultat' style='--c:{couleur}'>"
            f"<h2>{icone} Risque estimé : {pct} % — {res['niveau']}</h2>"
            f"<p>{phrase}</p>"
            f"<p><small>Estimation incertaine : le modèle laisse passer environ 3 patientes "
            f"diabétiques sur 10 et déclenche environ 4 fausses alertes sur 10. "
            f"Calculé en {res['duree_ms']} ms.</small></p></div>", unsafe_allow_html=True)
        st.write("")
        st.markdown("**Valeurs saisies**")
        lignes = []
        for cle, lib, unite, *_ in CHAMPS:
            v = st.session_state.valeurs.get(cle)
            lignes.append({"Mesure": lib, "Valeur": "inconnue" if v is None else f"{v:g} {unite}".strip()})
        st.dataframe(lignes, hide_index=True, use_container_width=True)

        st.markdown("**3. Décision**")
        d1, d2 = st.columns(2)
        decision = None
        if d1.button("Orienter vers le médecin", use_container_width=True):
            decision = "Orienter vers le médecin"
        if d2.button("Conseil de prévention", use_container_width=True):
            decision = "Conseil de prévention"
        if decision:
            rep, err = appel("POST", "/historique", json={
                "identifiant": st.session_state.ident, "valeurs": st.session_state.valeurs,
                "probabilite": res["confiance"], "niveau": res["niveau"], "decision": decision})
            if err:
                st.session_state.message = ("error", err)
            else:
                st.session_state.update(resultat=None, valeurs=None, message=("success", rep["message"]))
            st.rerun()
        if st.button("Annuler cette analyse"):
            st.session_state.update(resultat=None, valeurs=None,
                                    message=("info", "Analyse annulée, rien n'a été enregistré."))
            st.rerun()

st.divider()
if st.session_state.message:
    genre, texte = st.session_state.message
    getattr(st, genre)(texte)


@st.dialog("Supprimer cette analyse ?")
def confirmer_suppression(analyse_id):
    st.write("Cette action est définitive.")
    a, b = st.columns(2)
    if a.button("Supprimer", type="primary", use_container_width=True):
        _, err = appel("DELETE", f"/historique/{analyse_id}")
        st.session_state.message = ("error", err) if err else ("success", "Analyse supprimée.")
        st.rerun()
    if b.button("Garder", use_container_width=True):
        st.rerun()


st.subheader("Historique des analyses")
f1, f2 = st.columns([2, 1])
recherche = f1.text_input("Rechercher une patiente (identifiant)")
tri = f2.selectbox("Trier par", ["Plus récentes", "Risque décroissant"])

hist, err = appel("GET", "/historique")
if err:
    st.error(err)
elif not hist:
    st.caption("Aucune analyse enregistrée pour le moment.")
else:
    if recherche:
        hist = [h for h in hist if recherche.lower() in h["identifiant"].lower()]
    if tri == "Risque décroissant":
        hist = sorted(hist, key=lambda h: h["probabilite"], reverse=True)
    for h in hist[:20]:
        icone = STYLE_NIVEAU[h["niveau"]][1]
        c = st.columns([2, 2, 2, 3, 1])
        c[0].write(h["date"])
        c[1].write(h["identifiant"] or "—")
        c[2].write(f"{icone} {round(h['probabilite'] * 100)} % — {h['niveau']}")
        c[3].write(h["decision"])
        if c[4].button("🗑 Supprimer", key=f"sup{h['id']}"):
            confirmer_suppression(h["id"])
