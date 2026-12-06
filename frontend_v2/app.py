import streamlit as st
import common

st.set_page_config(page_title="Aide au dépistage du diabète", page_icon="🩺", layout="wide")
common.init()
st.session_state.setdefault("testeur", st.query_params.get("testeur", ""))
if not st.session_state.get("ouvert"):
    st.session_state["ouvert"] = True
    common.journal("chargement", "web")
if "<style" in common.CSS:
    st.markdown(common.CSS, unsafe_allow_html=True)

pages = [
    st.Page("p_accueil.py", title="Accueil", icon="🏠", default=True),
    st.Page("p_formulaire.py", title="Nouvelle analyse", icon="📝"),
    st.Page("p_resultat.py", title="Résultat", icon="📊"),
    st.Page("p_historique.py", title="Historique", icon="🗂️"),
    st.Page("p_apropos.py", title="À propos", icon="ℹ️"),
]
st.navigation(pages).run()
