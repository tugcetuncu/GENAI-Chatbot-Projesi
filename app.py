import streamlit as st
from agents import run_agent

st.title("AI Proje Asistanı")

password = st.text_input("Şifrenizi girin:", type="password")

if password == "1234":
    st.success("Hoş geldin PM! Sorularını sorabilirsin.")
    # Chat arayüzü
    query = st.text_input("Ne öğrenmek istersin?")
    if query:
        with st.spinner("Ajanım çalışıyor..."):
            cevap = run_agent(query)
            st.write(cevap)
elif password:
    st.warning("Erişim yetkin yok.")