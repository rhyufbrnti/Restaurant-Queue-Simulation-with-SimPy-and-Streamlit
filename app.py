# app.py
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from simulation import run_simulation

st.set_page_config(page_title="Simulasi Antrean Restoran (SimPy)", layout="wide")

st.title("Simulasi Antrean Restoran (Kasir + Dapur) dengan SimPy")
st.write("Model: pelanggan datang → antre kasir → antre dapur (masak 10 menit) → selesai.")

with st.sidebar:
    st.header("Parameter Simulasi")
    sim_time = st.number_input("Durasi simulasi (menit)", min_value=100, value=1000, step=100)
    mean_iat = st.number_input("Mean interarrival (menit)", min_value=1.0, value=5.0, step=0.5)
    seed = st.number_input("Random seed", min_value=0, value=42, step=1)
    sample_every = st.number_input("Sampling antrean (menit)", min_value=1, value=1, step=1)

    st.divider()
    st.subheader("Skenario A (Baseline)")
    cashier_A = st.number_input("Kasir A", min_value=1, value=1, step=1)
    kitchen_A = st.number_input("Dapur A", min_value=1, value=1, step=1)

    st.subheader("Skenario B (Perbaikan)")
    cashier_B = st.number_input("Kasir B", min_value=1, value=1, step=1)
    kitchen_B = st.number_input("Dapur B", min_value=1, value=2, step=1)

run = st.button("Run Simulation", type="primary")

def plot_hist(df, col, title):
    fig = plt.figure()
    plt.hist(df[col], bins=30)
    plt.title(title)
    plt.xlabel(col + " (menit)")
    plt.ylabel("Frekuensi")
    st.pyplot(fig)

def plot_queue(qdf, title):
    fig = plt.figure()
    plt.plot(qdf["time"], qdf["cashier_queue"])
    plt.plot(qdf["time"], qdf["kitchen_queue"])
    plt.title(title)
    plt.xlabel("Waktu (menit)")
    plt.ylabel("Panjang antrean")
    plt.legend(["Antrean Kasir", "Antrean Dapur"])
    st.pyplot(fig)

if run:
    dfA, qA, sumA = run_simulation(sim_time=int(sim_time), cashier_cap=int(cashier_A), kitchen_cap=int(kitchen_A),
                                   mean_interarrival=float(mean_iat), sample_every=int(sample_every), seed=int(seed))
    dfB, qB, sumB = run_simulation(sim_time=int(sim_time), cashier_cap=int(cashier_B), kitchen_cap=int(kitchen_B),
                                   mean_interarrival=float(mean_iat), sample_every=int(sample_every), seed=int(seed))

    comp = pd.DataFrame([sumA, sumB], index=["Scenario A", "Scenario B"])
    st.subheader("Tabel Perbandingan")
    st.dataframe(comp, use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Histogram Total Waiting Time - Scenario A")
        plot_hist(dfA, "total_wait", "Scenario A: Total Waiting Time")
        st.subheader("Queue Length Over Time - Scenario A")
        plot_queue(qA, "Scenario A: Panjang Antrean vs Waktu")

    with c2:
        st.subheader("Histogram Total Waiting Time - Scenario B")
        plot_hist(dfB, "total_wait", "Scenario B: Total Waiting Time")
        st.subheader("Queue Length Over Time - Scenario B")
        plot_queue(qB, "Scenario B: Panjang Antrean vs Waktu")

    st.subheader("Download Data")
    st.download_button("Download log pelanggan (A) CSV", dfA.to_csv(index=False), file_name="customers_A.csv")
    st.download_button("Download log pelanggan (B) CSV", dfB.to_csv(index=False), file_name="customers_B.csv")
