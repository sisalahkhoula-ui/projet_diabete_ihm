import streamlit as st
from common import entete, appel, journal, CHAMPS

entete("Accueil", "Nouvelle analyse")
st.session_state.setdefault("n", 0)
st.session_state.setdefault("message", None)

st.subheader("Données de la patiente")
st.caption("Champ marqué d'une étoile (*) : obligatoire. Un champ vide est traité comme « inconnu ».")

if st.session_state.message:
    genre, texte = st.session_state.message
    getattr(st, genre)(texte)
    st.session_state.message = None

n = st.session_state.n
with st.form("formulaire_patiente"):
    ident = st.text_input("Identifiant de la patiente (facultatif)", key=f"ident_{n}")
    saisies = {}
    cols = st.columns(2)
    for i, champ in enumerate(CHAMPS):
        cle, lib = champ[0], champ[1]
        with cols[i % 2]:
            unite = champ[2]
            etiquette = f"{lib} ({unite})" if unite else lib
            if cle.lower() in ("glucose", "bmi", "age"):
                etiquette += " *"
            saisies[cle] = st.number_input(etiquette, value=None, key=f"{cle}_{n}")
    analyser = st.form_submit_button("Analyser", type="primary")

if analyser:
    if all(v is None for v in saisies.values()):
        st.error("Veuillez renseigner au moins les champs obligatoires (*).")
    else:
        rep, err = appel("POST", "/predict", json=saisies)
        if err:
            st.error(err)
        else:
            st.session_state.update(resultat=rep, valeurs=saisies, ident=ident)
            journal("analyse", "web")
            st.switch_page("p_resultat.py")
