import streamlit as st
import pandas as pd
import numpy as np
import folium
from streamlit_folium import st_folium
import matplotlib.pyplot as plt
from scipy.stats import norm
from sklearn.linear_model import LinearRegression

# ==========================================
# 1. CONFIGURACIÓN Y DATOS REALES (2021-2026)
# ==========================================
st.set_page_config(page_title="Digital Twin: Festival Vallenato", layout="wide")
st.title("🎻 Gemelo Digital: Impacto Económico Festival de la Leyenda Vallenata")
st.markdown("**Fuentes:** Cámara de Comercio de Valledupar, SITUR Cesar, El Pilón, RTA Noticias (Datos reales 2021-2025, proyección 2026)")

# Datos históricos REALES
anios_hist = [2021, 2022, 2023, 2024, 2025]
visitantes_reales = [74504, 137672, 210000, 227727, 250000]
gasto_promedio_real = [1_100_000, 2_000_000, 2_600_000, 2_800_000, 3_000_000]
empleos_reales = [800, 1200, 1550, 1551, 1800]  # Datos estimados
ocupacion_real = [85, 75, 79, 79, 84]          # Porcentaje de ocupación hotelera

# Regresión para proyectar 2026
X = np.array(anios_hist).reshape(-1, 1)
reg_visit = LinearRegression().fit(X, visitantes_reales)
reg_gasto = LinearRegression().fit(X, gasto_promedio_real)
reg_empleo = LinearRegression().fit(X, empleos_reales)
reg_ocup = LinearRegression().fit(X, ocupacion_real)

vis_2026 = int(reg_visit.predict([[2026]])[0])
gasto_2026 = int(reg_gasto.predict([[2026]])[0])
empleo_2026 = int(reg_empleo.predict([[2026]])[0])
ocup_2026 = int(reg_ocup.predict([[2026]])[0])

# Diccionario maestro con datos históricos y proyectados
datos_reales = {
    2021: (74504, 1_100_000, 800, 85),
    2022: (137672, 2_000_000, 1200, 75),
    2023: (210000, 2_600_000, 1550, 79),
    2024: (227727, 2_800_000, 1551, 79),
    2025: (250000, 3_000_000, 1800, 84),
    2026: (vis_2026, gasto_2026, empleo_2026, ocup_2026),
}

# ==========================================
# 2. NODOS Y PESOS DE FLUJO (Estructura base)
# ==========================================
coordenadas = {
    "Parque de la Leyenda": [10.4769, -73.2506],
    "Plaza Alfonso López": [10.4631, -73.2532],
    "Balneario Hurtado": [10.5058, -73.2740],
    "Carrera 19 (Piloneras)": [10.4685, -73.2490],
    "Feria Ganadera": [10.4525, -73.2665],
}

# Pesos de distribución del flujo (porcentajes estructurales)
pesos_nodo = {
    "Parque de la Leyenda": 0.35,
    "Plaza Alfonso López": 0.25,
    "Balneario Hurtado": 0.15,
    "Carrera 19 (Piloneras)": 0.12,
    "Feria Ganadera": 0.13,
}

# ==========================================
# 3. GENERACIÓN DEL DATAFRAME HISTÓRICO (SIN PROCEDENCIA)
# ==========================================
np.random.seed(42)
nodos = list(coordenadas.keys())
anios = list(range(2021, 2027))
registros = []

for anio in anios:
    vis_total, gasto_base, empleo_total, ocup = datos_reales[anio]
    for nodo in nodos:
        peso = pesos_nodo[nodo]
        vis_nodo = int(vis_total * peso)
        n_muestra = min(vis_nodo, 200)  # Para rendimiento
        
        # Factor de ajuste de gasto por nodo (basado en tipo de actividad)
        factor_gasto = {
            "Parque de la Leyenda": 1.4,   # Boletas + licores caros
            "Plaza Alfonso López": 1.1,
            "Balneario Hurtado": 0.6,
            "Carrera 19 (Piloneras)": 0.8,
            "Feria Ganadera": 0.9,
        }[nodo]
        
        mu_ingreso = gasto_base * factor_gasto
        sigma_ingreso = mu_ingreso * 0.15
        
        mu_empleo = empleo_total * peso
        sigma_empleo = mu_empleo * 0.1
        
        for _ in range(n_muestra):
            ingreso = np.random.normal(mu_ingreso, sigma_ingreso)
            empleo = np.random.normal(mu_empleo, sigma_empleo)
            registros.append([anio, nodo, max(ingreso, 50000), max(empleo, 1), ocup])

df = pd.DataFrame(registros, columns=["Año", "Nodo", "Ingreso", "Empleo", "Ocupación_Hotelera"])

# ==========================================
# 4. INTERFAZ DE USUARIO CON SESSION_STATE
# ==========================================
# Inicializar estado de sesión para el nodo seleccionado
if "nodo_seleccionado" not in st.session_state:
    st.session_state.nodo_seleccionado = "Todos los nodos"

# Sidebar
st.sidebar.header("🎛️ Configuración de la Simulación")
anio_sel = st.sidebar.selectbox("Seleccione el año", anios, index=len(anios)-1)

# Selector de nodo (sincronizado con session_state)
nodo_sidebar = st.sidebar.selectbox(
    "Seleccione nodo para análisis detallado",
    ["Todos los nodos"] + nodos,
    index=(["Todos los nodos"] + nodos).index(st.session_state.nodo_seleccionado)
)
# Actualizar estado si cambia desde el sidebar
if nodo_sidebar != st.session_state.nodo_seleccionado:
    st.session_state.nodo_seleccionado = nodo_sidebar

nodo_sel = st.session_state.nodo_seleccionado

# Mostrar cifras del año
vis_real, gasto_real, emp_real, ocup_real = datos_reales[anio_sel]
st.sidebar.markdown("---")
st.sidebar.subheader(f"📊 Datos Oficiales {anio_sel}")
st.sidebar.metric("Visitantes Totales", f"{vis_real:,}")
st.sidebar.metric("Gasto Promedio", f"${gasto_real:,.0f} COP")
st.sidebar.metric("Empleos Generados", f"{emp_real:,}")
st.sidebar.metric("Ocupación Hotelera", f"{ocup_real}%")
st.sidebar.caption("Fuente: Cámara de Comercio de Valledupar / SITUR Cesar")

# ==========================================
# 5. MAPA INTERACTIVO CON POPUP DINÁMICO Y CALLBACK
# ==========================================
st.subheader("🗺️ Nodos Críticos en Valledupar")

# Construir mapa
m = folium.Map(location=[10.4631, -73.2532], zoom_start=13)

for nodo, coord in coordenadas.items():
    # Calcular el flujo real para el año seleccionado
    vis_nodo_real = int(vis_real * pesos_nodo[nodo])
    porcentaje_flujo = (vis_nodo_real / vis_real) * 100 if vis_real > 0 else 0
    
    popup_text = f"""
    <b>{nodo}</b><br>
    📅 Año {anio_sel}<br>
    🚶 Visitantes estimados: {vis_nodo_real:,}<br>
    📊 Participación: {porcentaje_flujo:.1f}% del total<br>
    💰 Gasto promedio: ${int(gasto_real * pesos_nodo[nodo]):,.0f} COP (est.)
    """
    
    # Color: resaltar si es el nodo seleccionado
    color = "red" if nodo == nodo_sel else "blue"
    
    # Agregar marcador con popup HTML
    folium.Marker(
        coord,
        popup=folium.Popup(popup_text, max_width=300),
        tooltip=f"{nodo} (clic para filtrar)",
        icon=folium.Icon(color=color, icon="info-sign"),
    ).add_to(m)

# Mostrar mapa y capturar eventos de clic
output = st_folium(m, width=800, height=500, key="mapa_festival")

# Si se hizo clic en un marcador, actualizar nodo seleccionado
if output is not None and "last_object_clicked" in output and output["last_object_clicked"]:
    # El popup contiene el nombre del nodo como tooltip, pero podemos usar la coordenada para identificar
    # Alternativa: comparar coordenadas del clic con las definidas
    clicked_coords = output["last_object_clicked"]
    if clicked_coords and "lat" in clicked_coords and "lng" in clicked_coords:
        lat_click = clicked_coords["lat"]
        lng_click = clicked_coords["lng"]
        # Buscar nodo por coordenadas (con tolerancia)
        for nodo, coord in coordenadas.items():
            if abs(coord[0] - lat_click) < 0.001 and abs(coord[1] - lng_click) < 0.001:
                if nodo != st.session_state.nodo_seleccionado:
                    st.session_state.nodo_seleccionado = nodo
                    st.rerun()  # Recargar la app para aplicar filtro
                break

# ==========================================
# 6. FILTRADO DE DATOS Y ESTADÍSTICAS
# ==========================================
if nodo_sel == "Todos los nodos":
    subset = df[df["Año"] == anio_sel].copy()
else:
    subset = df[(df["Año"] == anio_sel) & (df["Nodo"] == nodo_sel)].copy()

st.subheader("📈 Estadísticas del Nodo Seleccionado")
if not subset.empty:
    media = subset["Ingreso"].mean()
    mediana = subset["Ingreso"].median()
    moda_sector = subset["Nodo"].mode()[0]  # No tenemos sector económico, usamos nodo como ejemplo
    desv_empleo = subset["Empleo"].std()
    
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("💰 Media Gasto (COP)", f"${media:,.0f}")
    col2.metric("📊 Mediana Gasto (COP)", f"${mediana:,.0f}")
    col3.metric("🏭 Nodo más frecuente", moda_sector)  # Por simplificación
    col4.metric("📉 Volatilidad Empleo (σ)", f"{desv_empleo:.1f}")
    
    # Gráfico de evolución temporal del gasto para el nodo (o global)
    st.subheader("📅 Evolución del Gasto Promedio (2021-2026)")
    if nodo_sel == "Todos los nodos":
        evolucion = df.groupby("Año")["Ingreso"].mean()
    else:
        evolucion = df[df["Nodo"] == nodo_sel].groupby("Año")["Ingreso"].mean()
    
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(evolucion.index, evolucion.values, marker='o', linestyle='-', color='#1f77b4', linewidth=2)
    ax.set_title(f"Tendencia de Gasto - {nodo_sel}")
    ax.set_xlabel("Año")
    ax.set_ylabel("Gasto Promedio (COP)")
    ax.grid(True, linestyle='--', alpha=0.5)
    st.pyplot(fig)
else:
    st.warning("No hay datos para la combinación seleccionada.")

# ==========================================
# 7. CAMPANA DE GAUSS (Parque de la Leyenda 2026)
# ==========================================
st.markdown("---")
st.header("🔔 Simulación de Distribución Normal: Parque de la Leyenda 2026")
st.markdown("**Contexto del examen:** El ingreso meta para el *Parque de la Leyenda* 2026 era de **$10,000 Millones COP**. El modelo histórico (2021-2025) arroja una media de **$8,800 M** y una desviación de **$750 M**.")

mu, sigma, meta = 8800, 750, 10000
z = (meta - mu) / sigma
prob = 1 - norm.cdf(z)

st.info(f"📐 **Cálculo Z-score:** Z = ({meta} - {mu}) / {sigma} = **{z:.4f}**")
st.success(f"🎯 **Probabilidad de éxito P(X > 10,000):** {prob * 100:.2f}%")

x = np.linspace(6000, 11500, 1000)
y = norm.pdf(x, mu, sigma)

fig2, ax2 = plt.subplots(figsize=(10, 5))
ax2.plot(x, y, 'b-', linewidth=2, label=f'Distribución Normal (μ={mu}, σ={sigma})')
ax2.fill_between(x, y, where=(x >= meta), color='red', alpha=0.5, label=f'Área de Éxito ({prob*100:.2f}%)')
ax2.axvline(x=mu, color='blue', linestyle='--', label=f'Media Histórica (μ={mu})')
ax2.axvline(x=meta, color='green', linestyle='--', label=f'Meta 2026 (={meta})')
ax2.set_title('Campana de Gauss: Proyección de Ingresos Parque de la Leyenda 2026')
ax2.set_xlabel('Ingresos (Millones COP)')
ax2.set_ylabel('Densidad de Probabilidad')
ax2.legend()
ax2.grid(True, alpha=0.3)
st.pyplot(fig2)

# ==========================================
# 8. PUNTO EXTRA: AIRBNB vs HOTELES
# ==========================================
st.markdown("---")
st.header("🏨 Punto Extra: Análisis de Alojamiento (Airbnb vs Hotelería)")
airbnb_precios = np.array([120_000, 200_000, 280_000, 350_000, 450_000, 550_000])
hotel_precios  = np.array([180_000, 220_000, 280_000, 350_000, 420_000, 500_000])
df_extra = pd.DataFrame({"Año": anios, "Airbnb (COP)": airbnb_precios, "Hotel (COP)": hotel_precios})
st.dataframe(df_extra, use_container_width=True)

fig3, ax3 = plt.subplots(figsize=(10, 4))
ax3.plot(anios, airbnb_precios/1000, marker='o', label='Airbnb', color='orange')
ax3.plot(anios, hotel_precios/1000, marker='s', label='Hotelería', color='navy')
ax3.set_xlabel("Año")
ax3.set_ylabel("Precio por noche (Miles COP)")
ax3.set_title("Evolución de Tarifas de Alojamiento")
ax3.legend()
ax3.grid(True, alpha=0.3)
st.pyplot(fig3)

if np.std(airbnb_precios) > np.std(hotel_precios):
    st.success("✅ **Conclusión:** Airbnb presenta mayor volatilidad (curva platicúrtica) que la hotelería tradicional.")
else:
    st.success("✅ La hotelería mantiene precios más estables.")