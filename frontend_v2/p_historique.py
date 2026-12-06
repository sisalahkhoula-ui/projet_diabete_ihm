import streamlit as st
import pandas as pd
from common import entete, appel, journal

entete("Accueil", "Historique")

@st.dialog("Confirmer la suppression")
def confirmer():
    st.write("Supprimer tout l'historique ? Cette action est définitive.")
    a, b = st.columns(2)
    if a.button("Oui, supprimer", type="primary"):
        appel("DELETE", "/historique")
        journal("suppression historique", "web")
        st.rerun()
    if b.button("Annuler"):
        journal("annulation", "web")
        st.rerun()

rep, err = appel("GET", "/historique")
if err:
    st.error(err)
    st.stop()

lignes = rep if isinstance(rep, list) else (rep.get("historique") or rep.get("items") or [])
if not lignes:
    st.info("Aucune analyse enregistrée pour le moment.")
    st.stop()

df = pd.DataFrame(lignes)
c1, c2 = st.columns([2, 1])
q = c1.text_input("Rechercher une patiente (identifiant)")
tri = c2.selectbox("Trier par", ["Plus récentes", "Plus anciennes", "Risque décroissant", "Risque croissant"])

if q:
    df = df[df["identifiant"].astype(str).str.contains(q, case=False, na=False)]
if tri == "Plus récentes":
    df = df.sort_values("id", ascending=False)
elif tri == "Plus anciennes":
    df = df.sort_values("id", ascending=True)
elif tri == "Risque décroissant":
    df = df.sort_values("probabilite", ascending=False)
else:
    df = df.sort_values("probabilite", ascending=True)

if df.empty:
    st.info("Aucune patiente ne correspond à cette recherche.")
else:
    st.dataframe(df, hide_index=True, use_container_width=True)
if st.button("Supprimer l'historique"):
    confirmer()
