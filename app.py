import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import streamlit as st

# Configuración de la página
st.set_page_config(
    page_title="Coordinación de Protecciones",
    page_icon="⚡",
    layout="wide"
)

# Configuración del estilo gráfico
plt.style.use('seaborn-v0_8-whitegrid' if 'seaborn-v0_8-whitegrid' in plt.style.available else 'default')

# -----------------------------------------------------------------------------
# 1. CARGA DE DATOS DESDE GOOGLE SHEETS
# -----------------------------------------------------------------------------
SPREADSHEET_ID = '1_LvNpUQ5A8VojN3VdrO_41vQcpqHdzt0yk6tzfrsmNQ'
HOJA_CATALOGO = 'CATALOGO_EQUIPOS'

@st.cache_data(ttl=600)
def cargar_catalogo(spreadsheet_id, sheet_name):
    """Carga los datos de Google Sheets usando la exportación pública a CSV."""
    url = f"https://docs.google.com/spreadsheets/d/{spreadsheet_id}/gviz/tq?tqx=out:csv&sheet={sheet_name}"
    try:
        df = pd.read_csv(url)
        # Limpieza de nombres de columnas (eliminar espacios)
        df.columns = [str(col).strip() for col in df.columns]
        df = df.dropna(subset=['Modelo', 'Curva_X', 'Curva_Y']).copy()
        return df
    except Exception as e:
        st.error(f"⚠️ Error al cargar la hoja desde Google Sheets: {e}")
        return pd.DataFrame()

df_cat = cargar_catalogo(SPREADSHEET_ID, HOJA_CATALOGO)

if df_cat.empty:
    st.stop()

# -----------------------------------------------------------------------------
# 2. FUNCIÓN DE CONVERSIÓN Y ESCALAMIENTO DE CURVAS POR V_ref
# -----------------------------------------------------------------------------
def obtener_datos_curva(row, v_ref):
    """Parsea las cadenas 'Curva_X' y 'Curva_Y' y escala la corriente a V_ref."""
    x_vals = [float(x.strip()) for x in str(row['Curva_X']).split(',') if x.strip()]
    y_vals = [float(y.strip()) for y in str(row['Curva_Y']).split(',') if y.strip()]

    in_a = float(row['In_A'])
    v_base = float(row['V_base_cat'])
    tipo = str(row['Tipo_Unidad']).strip().capitalize()

    # Relación de transformación por nivel de voltaje
    k_v = v_base / v_ref if v_ref > 0 else 1.0

    if tipo == 'Relativa':
        # Múltiplos de In referidos a V_ref
        i_corriente = [x * in_a * k_v for x in x_vals]
    else:
        # Valores absolutos de corriente referidos a V_ref
        i_corriente = [x * k_v for x in x_vals]

    return i_corriente, y_vals

# -----------------------------------------------------------------------------
# 3. INTERFAZ GRÁFICA Y CONTROLES (BARRA LATERAL)
# -----------------------------------------------------------------------------
st.title("⚡ Coordinación General de Protecciones (3 Equipos)")
st.markdown("Ajuste los parámetros del sistema y seleccione los equipos a coordinar.")

modelos = sorted(df_cat['Modelo'].unique().tolist())

with st.sidebar:
    st.header("⚙️ Configuración del Sistema")
    v_ref = st.number_input("Voltaje de Referencia V_ref [V]:", min_value=1.0, value=220.0, step=10.0)
    
    st.divider()
    st.subheader("Protección 1 (Aguas abajo)")
    p1 = st.selectbox("Modelo 1:", options=modelos, index=0, key="p1")
    c1 = st.color_picker("Color 1:", "#D32F2F", key="c1")
    
    st.divider()
    st.subheader("Protección 2 (Intermedia)")
    p2 = st.selectbox("Modelo 2:", opciones=modelos, index=min(1, len(modelos)-1), key="p2")
    c2 = st.color_picker("Color 2:", "#1976D2", key="c2")
    
    st.divider()
    st.subheader("Protección 3 (Aguas arriba)")
    p3 = st.selectbox("Modelo 3:", opciones=modelos, index=min(2, len(modelos)-1), key="p3")
    c3 = st.color_picker("Color 3:", "#388E3C", key="c3")

# -----------------------------------------------------------------------------
# 4. GRAFICACIÓN DE LA COORDINACIÓN
# -----------------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(10, 6))

protecciones = [
    (p1, c1, 'Protección 1 (Aguas abajo)'),
    (p2, c2, 'Protección 2 (Intermedia)'),
    (p3, c3, 'Protección 3 (Aguas arriba)')
]

i_min_list, i_max_list = [], []

for modelo, color, label in protecciones:
    row = df_cat[df_cat['Modelo'] == modelo].iloc[0]
    i_arr, t_arr = obtener_datos_curva(row, v_ref)

    ax.loglog(i_arr, t_arr, label=f"{label}: {modelo} (In={row['In_A']}A)", color=color, linewidth=2.2)

    if i_arr:
        i_min_list.append(min(i_arr))
        i_max_list.append(max(i_arr))

ax.set_title(f"Coordinación General de 3 Protecciones (V_ref = {v_ref} V)", fontsize=13, fontweight='bold', pad=12)
ax.set_xlabel("Corriente [A]", fontsize=11, fontweight='bold')
ax.set_ylabel("Tiempo [s]", fontsize=11, fontweight='bold')

ax.grid(True, which="both", ls="--", alpha=0.5)
ax.legend(loc='upper right', frameon=True, facecolor='white', framealpha=0.9, fontsize=9)

if i_min_list and i_max_list:
    ax.set_xlim(max(1, min(i_min_list) * 0.5), max(i_max_list) * 2.0)
ax.set_ylim(0.01, 10000)

plt.tight_layout()

# Renderizar figura en Streamlit
st.pyplot(fig, use_container_width=True)
plt.close(fig)
