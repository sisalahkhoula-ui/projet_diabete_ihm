import streamlit as st
from common import entete, carte_resultat, tableau_valeurs, enregistrer, journal

entete("Accueil", "Nouvelle analyse", "Résultat")

if not st.session_state.get("resultat"):
    st.info("Aucun résultat pour le moment. Lancez d'abord une analyse.")
    st.page_link("p_formulaire.py", label="Aller au formulaire", icon="📝")
    st.stop()

carte_resultat(st.session_state.resultat)
st.write("")
st.markdown("**Valeurs saisies**")
tableau_valeurs(st.session_state.valeurs)

st.write("")
st.markdown("**Décision du professionnel de santé**")
decision = st.radio("Décision",
                    ["Orienter vers le médecin", "Conseil de prévention"],
                    label_visibility="collapsed")

c1, c2 = st.columns(2)
if c1.button("Enregistrer dans l'historique", type="primary"):
    rep, err = enregistrer(decision)
    if err:
        st.error(err)
    else:
        journal("enregistrement", "web")
        st.success(rep.get("message", "Enregistré."))
if c2.button("Nouvelle analyse"):
    st.session_state.update(n=st.session_state.get("n", 0) + 1, resultat=None, valeurs=None)
    st.switch_page("p_formulaire.py")
