import streamlit as st
import pandas as pd
import common
from common import appel, journal, carte_resultat, tableau_valeurs, enregistrer, CHAMPS

st.set_page_config(page_title="Dépistage diabète", page_icon="🩺", layout="centered")
common.init()
st.session_state.setdefault("testeur", st.query_params.get("testeur", ""))
if not st.session_state.get("ouvert"):
    st.session_state["ouvert"] = True
    common.journal("chargement", "mobile")
if "<style" in common.CSS:
    st.markdown(common.CSS, unsafe_allow_html=True)

# Boutons et zones tactiles plus grands (règles mobile : cibles >= 48 px)
st.markdown("""
<style>
.stButton > button, .stFormSubmitButton > button { min-height: 56px; width: 100%; font-size: 1.1rem; }
div[role="radiogroup"] { gap: 14px; justify-content: space-between; }
div[role="radiogroup"] label { flex: 1; text-align: center; padding: 10px 4px; border-radius: 10px;
    border: 1px solid #c9d3e3; background: #FFFFFF; }
.block-container { padding: 1rem 0.8rem 5rem 0.8rem; }
</style>""", unsafe_allow_html=True)

st.markdown("<div class='bandeau'><b>🩺 Dépistage du diabète</b></div>", unsafe_allow_html=True)
st.markdown("<div class='avert'>ℹ️ Outil d'aide au dépistage, pas un diagnostic.</div>", unsafe_allow_html=True)

ECRANS = ["📝 Analyse", "📊 Résultat", "🗂️ Historique"]
st.session_state.setdefault("n", 0)
st.session_state.setdefault("resultat", None)
st.session_state.setdefault("valeurs", None)
st.session_state.setdefault("ident", "")
if st.session_state.get("aller"):
    st.session_state["ecran"] = st.session_state.pop("aller")
ecran = st.radio("Navigation", ECRANS, key="ecran", horizontal=True, label_visibility="collapsed")

st.header(ecran.split(" ", 1)[1])   # titre de page toujours visible

# (min, max, défaut, pas) dans l'ordre de CHAMPS
PLAGES = [(0, 17, 0, 1), (40, 500, 100, 1), (20, 130, 70, 1), (5, 100, 20, 1),
          (10, 900, 80, 1), (10.0, 70.0, 28.0, 0.1), (0.05, 2.5, 0.4, 0.01), (18, 90, 35, 1)]
OBLIG = ("glucose", "bmi", "age")

def etiquette(champ):
    cle, lib, unite = champ[0], champ[1], champ[2]
    t = f"{lib} ({unite})" if unite else lib
    return t + (" *" if cle.lower() in OBLIG else "")

# ------------------------------------------------------------- Écran 1 : saisie
if ecran == ECRANS[0]:
    st.subheader("Mesures de la patiente")
    st.caption("Champ marqué d'une étoile (\\*) : obligatoire.")
    n = st.session_state.n
    ident = st.text_input("Identifiant (facultatif)", key=f"id_{n}")
    saisies = {}
    for champ, (mn, mx, df, pas) in zip(CHAMPS, PLAGES):
        if champ[0].lower() in OBLIG:
            saisies[champ[0]] = st.slider(etiquette(champ), mn, mx, df, pas, key=f"{champ[0]}_{n}")
    with st.expander("Mesures facultatives"):
        if st.checkbox("Renseigner ces mesures", key=f"opt_{n}"):
            for champ, (mn, mx, df, pas) in zip(CHAMPS, PLAGES):
                if champ[0].lower() not in OBLIG:
                    saisies[champ[0]] = st.slider(etiquette(champ), mn, mx, df, pas, key=f"{champ[0]}_{n}")
        else:
            st.caption("Non renseignées : traitées comme « inconnues ».")
    for champ in CHAMPS:
        saisies.setdefault(champ[0], None)

    if st.button("Analyser", type="primary"):
        rep, err = appel("POST", "/predict", json=saisies)
        if err:
            st.error(err)
        else:
            st.session_state.update(resultat=rep, valeurs=saisies, ident=ident)
            journal("analyse", "mobile")
            st.session_state["aller"] = ECRANS[1]
            st.rerun()

# ----------------------------------------------------------- Écran 2 : résultat
elif ecran == ECRANS[1]:
    if not st.session_state.resultat:
        st.info("Aucun résultat. Lancez d'abord une analyse.")
    else:
        carte_resultat(st.session_state.resultat)
        with st.expander("Valeurs saisies"):
            tableau_valeurs(st.session_state.valeurs)
        decision = st.selectbox("Décision du professionnel",
                                ["Orienter vers le médecin", "Conseil de prévention"])
        if st.button("Enregistrer", type="primary"):
            rep, err = enregistrer(decision)
            if err:
                st.error(err)
            else:
                journal("enregistrement", "mobile")
                st.success(rep.get("message", "Enregistré."))
        if st.button("Nouvelle analyse"):
            st.session_state.update(n=st.session_state.n + 1, resultat=None, valeurs=None)
            st.session_state["aller"] = ECRANS[0]
            st.rerun()

# --------------------------------------------------------- Écran 3 : historique
else:
    rep, err = appel("GET", "/historique")
    if err:
        st.error(err)
    else:
        lignes = rep if isinstance(rep, list) else (rep.get("historique") or rep.get("items") or [])
        if not lignes:
            st.info("L'historique est vide.")
        else:
            st.dataframe(pd.DataFrame(lignes), hide_index=True, use_container_width=True)
