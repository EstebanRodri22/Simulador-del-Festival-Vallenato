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
# DATOS SIMULADOS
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
procedencias = ["Cesar", "Atlántico", "Santander", "Bogotá"]
generos = ["Hombre", "Mujer"]

registros = []
for anio in anios:
    for nodo in nodos:
        for _ in range(100):
            genero = np.random.choice(generos, p=[0.52, 0.48])
            # Ligera diferencia en ingresos por género para que los filtros sean informativos
            ingreso_base = 200 + (anio - 2021) * 20
            ingreso_mod = ingreso_base + (10 if genero == "Mujer" else -5)
            ingreso = np.random.normal(ingreso_mod, 50)
            empleo = np.random.normal(50 + (anio - 2021) * 5, 10)
            procedencia = np.random.choice(procedencias)
            registros.append([anio, nodo, ingreso, empleo, procedencia, genero])

df = pd.DataFrame(registros, columns=["Año", "Nodo", "Ingreso", "Empleo", "Procedencia", "Género"])

# =========================
# SIDEBAR — CONTROLES
# =========================
st.sidebar.header("🎛️ Controles")

anio_sel = st.sidebar.selectbox("Seleccione año", anios, index=len(anios) - 1)
nodo_sel = st.sidebar.selectbox("Seleccione nodo", nodos)

st.sidebar.markdown("---")
st.sidebar.subheader("👤 Filtro de Género")
genero_sel = st.sidebar.radio(
    "Mostrar participantes:",
    options=["Todos", "Hombres", "Mujeres"],
    index=0
)

st.sidebar.markdown("---")
st.sidebar.subheader("📍 Filtro de Nodo")
nodo_comparacion = st.sidebar.selectbox(
    "Comparar con nodo:",
    options=["Todos los nodos"] + nodos,
    index=0,
    help="Seleccione un nodo específico o vea el total de todos los nodos"
)

# =========================
# MAPA INTERACTIVO
# =========================
st.subheader("🗺️ Mapa interactivo de Valledupar")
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
# APLICAR FILTROS
# =========================
# Si se elige "Todos los nodos", no filtramos por nodo_sel
if nodo_comparacion == "Todos los nodos":
    subset = df[df["Año"] == anio_sel].copy()
else:
    subset = df[(df["Año"] == anio_sel) & (df["Nodo"] == nodo_comparacion)].copy()

if genero_sel == "Hombres":
    subset = subset[subset["Género"] == "Hombre"]
elif genero_sel == "Mujeres":
    subset = subset[subset["Género"] == "Mujer"]

nodo_label = nodo_comparacion if nodo_comparacion != "Todos los nodos" else "Todos los nodos"
filtro_desc = f"📍 {nodo_label} | 📅 {anio_sel} | 👤 {genero_sel}"
st.info(f"**Filtro activo:** {filtro_desc}  —  {len(subset)} registros encontrados")

# =========================
# ESTADÍSTICAS
# =========================
st.subheader("📊 Análisis Estadístico")

if subset.empty:
    st.warning("No hay datos para la combinación de filtros seleccionada.")
else:
    media = subset["Ingreso"].mean()
    mediana = subset["Ingreso"].median()
    moda_val = mode(subset["Procedencia"])
    desv = subset["Empleo"].std()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Media de Ingreso", f"${media:,.2f}")
    c2.metric("Mediana de Ingreso", f"${mediana:,.2f}")
    c3.metric("Región más frecuente", moda_val)
    c4.metric("Desv. Estándar Empleo", f"{desv:.2f}")

    # =========================
    # GRÁFICA DINÁMICA — DISTRIBUCIÓN DE INGRESOS
    # Responde a todos los filtros seleccionados
    # =========================
    st.subheader("📈 Distribución de Ingresos según filtros activos")

    fig, axes = plt.subplots(1, 2, figsize=(14, 4))
    fig.suptitle(
        f"Distribución — {nodo_label} | {anio_sel} | {genero_sel}",
        fontsize=11, fontweight="bold"
    )

    # --- Panel izquierdo: histograma con curva normal ajustada ---
    ax1 = axes[0]
    data_ingreso = subset["Ingreso"].dropna()
    mu_fit = data_ingreso.mean()
    sigma_fit = data_ingreso.std()

    ax1.hist(data_ingreso, bins=20, density=True, alpha=0.6, color="#1a7abf", edgecolor="white", label="Ingresos observados")
    x_range = np.linspace(data_ingreso.min(), data_ingreso.max(), 300)
    ax1.plot(x_range, norm.pdf(x_range, mu_fit, sigma_fit), color="#e84545", linewidth=2, label=f"Normal ajustada\nμ={mu_fit:.1f}, σ={sigma_fit:.1f}")
    ax1.axvline(mu_fit, color="#e84545", linestyle="--", alpha=0.7, label="Media")
    ax1.set_xlabel("Ingreso (miles COP)")
    ax1.set_ylabel("Densidad")
    ax1.set_title("Histograma + Curva Normal")
    ax1.legend(fontsize=8)

    # --- Panel derecho: lógica según filtros activos ---
    ax2 = axes[1]

    if genero_sel == "Todos" and nodo_comparacion == "Todos los nodos":
        # Sin filtro específico → comparar hombres vs mujeres en todos los nodos del año
        base = df[df["Año"] == anio_sel]
        for g, color in zip(["Hombre", "Mujer"], ["#1a7abf", "#e84545"]):
            vals = base[base["Género"] == g]["Ingreso"].dropna()
            ax2.hist(vals, bins=20, density=True, alpha=0.5, color=color, label=g)
        ax2.set_title("Hombres vs Mujeres — Todos los nodos")
        ax2.legend()

    elif genero_sel != "Todos" and nodo_comparacion == "Todos los nodos":
        # Género fijo → comparar distribución por cada nodo
        gen_val = "Hombre" if genero_sel == "Hombres" else "Mujer"
        base = df[(df["Año"] == anio_sel) & (df["Género"] == gen_val)]
        colores = ["#1a7abf", "#e84545", "#27ae60", "#f39c12", "#8e44ad"]
        for i, nd in enumerate(nodos):
            vals = base[base["Nodo"] == nd]["Ingreso"].dropna()
            if not vals.empty:
                ax2.hist(vals, bins=15, density=True, alpha=0.5, color=colores[i % len(colores)], label=nd)
        ax2.set_title(f"Ingreso por nodo — {genero_sel}")
        ax2.legend(fontsize=7)

    elif genero_sel == "Todos" and nodo_comparacion != "Todos los nodos":
        # Nodo fijo → comparar hombres vs mujeres en ese nodo
        base = df[(df["Año"] == anio_sel) & (df["Nodo"] == nodo_comparacion)]
        for g, color in zip(["Hombre", "Mujer"], ["#1a7abf", "#e84545"]):
            vals = base[base["Género"] == g]["Ingreso"].dropna()
            ax2.hist(vals, bins=15, density=True, alpha=0.5, color=color, label=g)
        ax2.set_title(f"Hombres vs Mujeres — {nodo_comparacion}")
        ax2.legend()

    else:
        # Género y nodo fijos → evolución temporal año a año
        gen_val = "Hombre" if genero_sel == "Hombres" else "Mujer"
        evolucion = []
        for a in anios:
            v = df[(df["Año"] == a) & (df["Nodo"] == nodo_comparacion) & (df["Género"] == gen_val)]["Ingreso"].mean()
            evolucion.append(v)
        ax2.plot(anios, evolucion, marker="o", color="#1a7abf", linewidth=2, markersize=6)
        ax2.axvline(anio_sel, color="#e84545", linestyle="--", label=f"Año selec. ({anio_sel})")
        ax2.set_xlabel("Año")
        ax2.set_ylabel("Ingreso promedio")
        ax2.set_title(f"Evolución temporal — {genero_sel}, {nodo_comparacion}")
        ax2.legend(fontsize=8)

    ax2.set_xlabel("Ingreso (miles COP)")
    ax2.set_ylabel("Densidad")
    plt.tight_layout()
    st.pyplot(fig)

    # =========================
    # DESGLOSE POR NODO (tabla)
    # =========================
    st.subheader("📍 Ingreso promedio por nodo")

    base_nodos = df[df["Año"] == anio_sel].copy()
    if genero_sel == "Hombres":
        base_nodos = base_nodos[base_nodos["Género"] == "Hombre"]
    elif genero_sel == "Mujeres":
        base_nodos = base_nodos[base_nodos["Género"] == "Mujer"]

    tabla_nodos = base_nodos.groupby("Nodo")["Ingreso"].agg(
        Promedio="mean", Mínimo="min", Máximo="max", Registros="count"
    ).reset_index()
    total_row = pd.DataFrame([{
        "Nodo": "TOTAL",
        "Promedio": base_nodos["Ingreso"].mean(),
        "Mínimo": base_nodos["Ingreso"].min(),
        "Máximo": base_nodos["Ingreso"].max(),
        "Registros": len(base_nodos)
    }])
    tabla_nodos = pd.concat([tabla_nodos, total_row], ignore_index=True)
    # Usar .map() en lugar de .applymap() (compatible con pandas >= 2.1)
    for col in ["Promedio", "Mínimo", "Máximo"]:
        tabla_nodos[col] = tabla_nodos[col].map(lambda x: f"${x:,.2f}")
    st.dataframe(tabla_nodos, use_container_width=True)

# =========================
# CAMPANA DE GAUSS FIJA — Parque de la Leyenda 2026
# =========================
st.subheader("🔔 Campana de Gauss — Parque de la Leyenda 2026")

mu = 8800
sigma = 750
meta = 10000
z = (meta - mu) / sigma
prob = 1 - norm.cdf(z)

st.write(f"Probabilidad de superar $10,000 millones: **{prob*100:.2f}%**")

x = np.linspace(6000, 11000, 1000)
y = norm.pdf(x, mu, sigma)

fig2, ax = plt.subplots(figsize=(10, 4))
ax.plot(x, y, color="#1a7abf", linewidth=2, label="Distribución Normal")
ax.fill_between(x, y, where=(x >= meta), alpha=0.4, color="#e84545", label=f"P(X > {meta:,})")
ax.axvline(meta, linestyle="--", color="#e84545", label="Meta $10,000M")
ax.set_title("P(X > 10,000 millones) — Referencia fija")
ax.legend()
st.pyplot(fig2)

# =========================
# AIRBNB VS HOTEL
# =========================
st.subheader("🏨 Punto Extra: Airbnb vs Hotelería")

airbnb = np.array([150, 170, 220, 260, 300, 420])
hotel = np.array([180, 185, 190, 200, 215, 230])

std_airbnb = np.std(airbnb)
std_hotel = np.std(hotel)

extra = pd.DataFrame({"Año": anios, "Airbnb": airbnb, "Hotel": hotel})
st.dataframe(extra, use_container_width=True)
st.write(f"Desviación Airbnb: **{std_airbnb:.2f}** | Desviación Hoteles: **{std_hotel:.2f}**")

if std_airbnb > std_hotel:
    st.success("Airbnb presentó mayor volatilidad (más ruido estadístico).")
else:
    st.success("Hotelería presentó mayor volatilidad.")

st.caption("Proyecto académico - Modelos y Simulación")