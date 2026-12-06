import streamlit as st
from common import entete, appel

entete("Accueil", "À propos")
st.subheader("À propos du modèle")
st.warning("Outil d'aide au dépistage, pas un diagnostic. La décision revient au professionnel de santé.")

m, err = appel("GET", "/modele")
st.markdown("**Données d'entraînement**")
if err:
    st.error(err)
else:
    st.write(f"Jeu de données Pima (diabète) : **{m['exemples']} exemples**, **{m['variables']} variables** "
             "(grossesses, glycémie, tension, pli cutané, insuline, IMC, antécédents familiaux, âge). "
             "Les deux classes sont équilibrées dans l'apprentissage (400 diabétiques / 400 non diabétiques) ; "
             "le test (20 % des données) n'est pas modifié.")
    st.write(f"Modèle utilisé : **{m['modele']}**.")

    st.markdown("**Performances sur le jeu de test**")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Exactitude", f"{m['exactitude']:.0%}")
    c2.metric("Précision", f"{m['precision']:.0%}")
    c3.metric("Rappel", f"{m['rappel']:.0%}")
    c4.metric("F1", f"{m['f1']:.2f}")

    st.markdown("**Limites**")
    st.write(f"- **{m['faux_negatifs']} patientes diabétiques sur {m['diabetiques_test']}** n'ont pas été détectées "
             "(faux négatifs) : un résultat « Faible » ne permet pas d'écarter un diabète.")
    st.write("- Les valeurs 0 de glycémie, tension, pli cutané, insuline et IMC sont traitées comme manquantes.")
    st.write("- Le modèle est appris sur un seul jeu de données : il ne remplace ni un examen clinique ni un dosage biologique.")
