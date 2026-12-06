import streamlit as st
from common import entete, CONTACT

entete("Accueil")
st.subheader("Bienvenue")
st.write("Cet outil estime le risque de diabète à partir de quelques mesures cliniques. "
         "Il aide le professionnel de santé, il ne remplace pas son jugement.")

c1, c2, c3 = st.columns(3)
c1.markdown("**1. Saisir**  \nRenseigner les mesures de la patiente (3 champs obligatoires).")
c2.markdown("**2. Analyser**  \nLe niveau de risque s'affiche : faible, moyen ou élevé.")
c3.markdown("**3. Décider**  \nLe professionnel enregistre sa décision dans l'historique.")

st.write("")
st.markdown("**Accès aux domaines**")
st.page_link("p_formulaire.py", label="Nouvelle analyse", icon="📝")
st.page_link("p_historique.py", label="Historique des analyses", icon="🗂️")
st.page_link("p_apropos.py", label="À propos du modèle", icon="ℹ️")

st.write("")
st.caption("Dernière mise à jour : 06/12/2026")
st.caption(str(CONTACT))
