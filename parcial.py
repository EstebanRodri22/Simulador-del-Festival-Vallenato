import streamlit as st
import pandas as pd
import numpy as np
import folium
from streamlit_folium import st_folium
import matplotlib.pyplot as plt
from scipy.stats import norm
from statistics import mode

# =========================
# CONFIGURACIÓN GENERAL
# =========================
st.set_page_config(page_title="Simulador Festival Vallenato", layout="wide")
st.title("Simulador Dinámico del Impacto Económico del Festival Vallenato (2021–2026)")
st.write("Análisis estadístico y georreferenciado del impacto económico en Valledupar.")

# =========================
# DATOS SIMULADOS (puedes reemplazarlos por datos reales)
# =========================
coordenadas = {
    "Parque de la Leyenda": [10.4769, -73.2506],
    "Plaza Alfonso López": [10.4631, -73.2532],
    "Balneario Hurtado": [10.5058, -73.2740],
    "Carrera 19": [10.4685, -73.2490],
    "Feria Ganadera": [10.4525, -73.2665]
}

np.random.seed(42)
anios = list(range(2021, 2027))
nodos = list(coordenadas.keys())

registros = []
for anio in anios:
    for nodo in nodos:
        for _ in range(100):
            ingreso = np.random.normal(200 + (anio-2021)*20, 50)
            empleo = np.random.normal(50 + (anio-2021)*5, 10)
            procedencia = np.random.choice(["Cesar", "Atlántico", "Santander", "Bogotá"])
            registros.append([anio, nodo, ingreso, empleo, procedencia])

df = pd.DataFrame(registros, columns=["Año", "Nodo", "Ingreso", "Empleo", "Procedencia"])

# =========================
# SIDEBAR
# =========================
st.sidebar.header("Controles")
anio_sel = st.sidebar.selectbox("Seleccione año", anios, index=len(anios)-1)
nodo_sel = st.sidebar.selectbox("Seleccione nodo", nodos)

# =========================
# MAPA INTERACTIVO
# =========================
st.subheader("Mapa interactivo de Valledupar")
m = folium.Map(location=[10.4631, -73.2532], zoom_start=13)

for nodo, coord in coordenadas.items():
    color = "red" if nodo == nodo_sel else "blue"
    folium.Marker(
        coord,
        popup=nodo,
        tooltip=nodo,
        icon=folium.Icon(color=color)
    ).add_to(m)

st_folium(m, width=900, height=500)

# =========================
# FILTRO DE DATOS
# =========================
subset = df[(df["Año"] == anio_sel) & (df["Nodo"] == nodo_sel)]

# =========================
# ESTADÍSTICAS
# =========================
media = subset["Ingreso"].mean()
mediana = subset["Ingreso"].median()
moda = mode(subset["Procedencia"])
desv = subset["Empleo"].std()

st.subheader("Análisis Estadístico")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Media", f"${media:,.2f}")
c2.metric("Mediana", f"${mediana:,.2f}")
c3.metric("Moda", moda)
c4.metric("Desv. Estándar", f"{desv:.2f}")

# =========================
# CAMPANA DE GAUSS
# =========================
st.subheader("Campana de Gauss — Parque de la Leyenda 2026")

mu = 8800
sigma = 750
meta = 10000

z = (meta - mu) / sigma
prob = 1 - norm.cdf(z)

st.write(f"Probabilidad de superar $10,000 millones: **{prob*100:.2f}%**")

x = np.linspace(6000, 11000, 1000)
y = norm.pdf(x, mu, sigma)

fig, ax = plt.subplots(figsize=(10, 4))
ax.plot(x, y, label="Distribución Normal")
ax.fill_between(x, y, where=(x >= meta), alpha=0.4)
ax.axvline(meta, linestyle='--', label='Meta')
ax.set_title("P(X > 10,000)")
ax.legend()
st.pyplot(fig)

# =========================
# PUNTO EXTRA AIRBNB VS HOTEL
# =========================
st.subheader("Punto Extra: Airbnb vs Hotelería")

airbnb = np.array([150,170,220,260,300,420])
hotel = np.array([180,185,190,200,215,230])

std_airbnb = np.std(airbnb)
std_hotel = np.std(hotel)

extra = pd.DataFrame({
    "Año": anios,
    "Airbnb": airbnb,
    "Hotel": hotel
})

st.dataframe(extra)
st.write(f"Desviación Airbnb: **{std_airbnb:.2f}**")
st.write(f"Desviación Hoteles: **{std_hotel:.2f}**")

if std_airbnb > std_hotel:
    st.success("Airbnb presentó mayor volatilidad (más ruido estadístico).")
else:
    st.success("Hotelería presentó mayor volatilidad.")

st.caption("Proyecto académico - Modelos y Simulación")