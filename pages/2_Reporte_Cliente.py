import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import re
import io
import os
import tempfile  # Librería para manejo de archivos temporales
from fpdf import FPDF
from conexion import load_data, get_gspread_client, SHEET_ID, MAIN_WORKSHEET_NAME

# 1. CONFIGURACIÓN DE PÁGINA
st.set_page_config(
    page_title="Reporte SmartFarm - Conci",
    layout="wide",
    page_icon="sf1.png"
)

# --- DICCIONARIO DE EVALUACIÓN CON CRITERIOS 25/26 ---
# (Se mantiene igual que el anterior, lo omito aquí para no hacer el bloque gigante,
# pero mantené el tuyo con todas las descripciones)
EVALUATION_MAP = {
    "Granos": {
        "worksheet": "Granos",
        "items": [
            ("Item 1: Organización y estandarización de lotes.", 5,
             "Debe cumplir con más del 80% de lotes bien organizados y con límites."),
            ("Item 2: Línea de guiado.", 5,
             "Más del 70% de los campos deben contar con líneas de guiado."),
            ("Item 3: Organización altamente conectada.", 5, "Al menos un campo con tres tipos de labores cargadas."),
            ("Item 4: Uso de prescripción en el planificador de trabajo.", 10,
             "Enviar una prescripción en un plan de trabajo y contar con el 70% o más de avance."),
            ("Item 5: Uso de Motivos Ociosos.", 10,
             "Acumular 30 hs registrando al menos dos motivos ociosos del 1/6/2026 al 1/6/2027."),
            ("Item 6: Envío remoto. Mezcla de tanque.", 5,
             "Mezcla generada y enviada mediante plan de trabajo."),
            ("Item 7: % uso de autotrac en Tractor.", 10,
             "Promedio igual o mayor a 60% del 1/6/2026 al 1/6/2027."),
            ("Item 8: % uso autotrac Cosecha.", 10,
             "Promedio igual o mayor a 70% de1 1/6/2026 al 1/6/2027."),
            ("Item 9: % uso autotrac Pulverización.", 10, "Promedio igual o mayor a 70% del 1/6/2026 al 1/6/2027."),
            ("Item 10: Uso de funcionalidades avanzadas.", 20,
             "Uso superior a 23% en algún equipo de Autopath, ATTA, Guiado Pasivo o Machine Sync, del 1/6/2026 al 1/6/2027."),
            ("Item 11: Uso de tecnologías integradas de cosecha.", 10,
             "Uso superior a 65% en algún equipo para PGSA, PSA, ATA, Combine Advisor o Active Yield, del 1/6/2026 al 1/6/2027."),
            ("Item 12: Uso de tecnologías integradas de pulverización.", 10,
             "Uso superior a 65% en algún equipo de corte por sección, pulsación o see&spray, del 1/6/2026 al 1/6/2027."),
            ("Item 13: Señal de corrección StarFire.", 5,
             "SF-RTK con uso superior al 80% en al menos un equipo, del 1/6/2026 al 1/6/2027."),
            ("Item 14: El cliente tiene paquete CSC.", 5, "Factura del paquete contratado vigente."),
            ("Item 15: Protocolo en Agronomy Analyzer.", 15, "Dentro del año 2026 o 2027."),
            ("Item 16: Servicio de conectividad JDLink activado en al menos una máquina de otra marca/utilitarios.", 15, "Equipos de otras marcas visibles en OC (PLA no cuenta)."),
        ]
    },
    "Ganadería": {
        "worksheet": "Ganadería",
        "items": [
            ("Item 1: Organización y estandarización de lotes.", 10,
             "80% de campos bien nombrados y con límites."),
            ("Item 2: Labor Digitalizada", 15, "Capa de siembra y cosecha (mapa de picado)."),
            ("Item 3: Manejo Variable.", 10,
             "Mapa de siembra o fertilización variable del mismo lote del punto anterior."),
            ("Item 4: Uso del planificador de trabajo.", 20,
             "Al menos un plan completado con una labor de ganadería, del 1/6/2026 al 1/6/2027."),
            ("Item 5: Equipos registrados en el Centro de Operaciones.", 10,
             "Al menos un apero asociado a la ganadería. Ej: cargador frontal, segadora, etc."),
            ("Item 6: Conectividad JDLink en tractores John Deere.", 10,
             "Tractores JD con conectividad JDLink."),
            ("Item 7: Planes de mantenimiento en tractores.", 10,
             "Contar con planes de mantenimiento de fábrica y personalizados."),
            ("Item 8: Mapeo de constiuyentes.", 20,
             "Al menos un mapa que evidencie el mapeo de los consitutyentes (FDA, FDN, Proteína, etc.)."),
            ("Item 9: Mapeo de corte o henificación.", 20,
             "Contar con un mapa de picado de corte o henificación."),
            ("Item 10: Alertas personalizables.", 15,
             "Contar con alguna alerta en algun equipo anterior al 31/1/2027."),
            ("Item 11: Paquete contratado con el concesionario (CSC).", 5, "-"),
            ("Item 12: Conectividad en rotoenfardadoras o megaenfardadoras John Deere.", 5,
             "Al menos un apero con conectividad."),
        ]
    },
    "Cultivos de Alto Valor": {
        "worksheet": "Cultivos de Alto Valor",
        "items": [
            ("Item 1: Organización y estandarización de lotes.", 5,
             "60% de campos bien nombrados y con límites."),
            ("Item 2: Labor Digitalizada.", 20, "Informe en PDF del Analizador de Trabajo de cualquier operación hecha con un tractor de menos de 100 hp."),
            ("Item 3: Conectividad JDLink activado en tractores John Deere.", 10, "+ 50% de los tractores de menos de 100 hp con conectividad."),
            ("Item 4: Lineas de Guiado.", 5,
             "El 20% o más de los lotes deben contar con guiado."),
            ("Item 5: % Autotrac en Tractor", 20, "Promedio de al menos 30% de uso de Autotrac en tractores de menos de 100 hp."),
            ("Item 6: Uso de Funcionalidades Avanzadas.", 20, "Demostrar uso de ATTA, Autopath o Implement Guidance en al menos un tractor de menos de 100 hp."),
            ("Item 7: Señal de corrección StarFire", 10,
             "SF2/SF3/SF-RTK/RTK en al menos una etapa del ciclo productivo."),
            ("Item 8: Paquete contratado con el concesionario (CSC).", 5, "-"),
            ("Item 9: Conectividad JDLink en otra marca/utilitario.", 15, "Al menos un equipo."),
            ("Item 10: Operadores Registrados en Operations Center.", 5, "Al menos un empleado añadido."),
            ("Item 11: Planes de mantenimiento tractores.", 5, "Contar con planes de mantenimiento de fábrica y personalizados en el 30% de los tractores."),
            ("Item 12: Alertas Personalizables.", 15, "Contar con alguna alerta en algun equipo anterior al 31/1/2027."),
            ("Item 13: Uso del planificador de trabajo para alguna operacion.", 15, "Del 1/6/2026 al 1/6/2027. Se considera plan de trabajo válido aquellas operaciones asociadas a HVC."),
        ]
    }
}


# --- FUNCIÓN PARA CREAR GRÁFICO DE RADAR ---
def crear_radar_chart(items_cfg, detalle):
    labels = [item[0].split(":")[0] for item in items_cfg]
    valores = []
    for item in items_cfg:
        val = pd.to_numeric(detalle.get(item[0].upper(), 0), errors='coerce')
        valores.append((val / item[1] * 100) if item[1] > 0 else 0)

    fig = go.Figure(data=go.Scatterpolar(
        r=valores + [valores[0]],
        theta=labels + [labels[0]],
        fill='toself',
        fillcolor='rgba(40, 167, 69, 0.3)',
        line=dict(color='#28a745', width=2)
    ))

    fig.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
        showlegend=False,
        paper_bgcolor='white',
        plot_bgcolor='white',
        margin=dict(l=40, r=40, t=20, b=20)
    )
    return fig


# --- FUNCIÓN GENERADORA DE PDF (CON ARCHIVO TEMPORAL) ---
def generar_pdf(nombre_cliente, categoria, score, score_max, tabla_data, recomendaciones, items_glosario, radar_fig):
    pdf = FPDF()
    pdf.add_page()

    # Logos
    try:
        pdf.image("logo_conci.png", x=10, y=8, w=40)
        pdf.image("logo_desafio.png", x=175, y=10, w=15)
    except:
        pass

    pdf.ln(25)
    pdf.set_font("Arial", 'B', 16);
    pdf.set_text_color(40, 167, 69)
    pdf.cell(190, 10, "Reporte de Certificacion SmartFarm", 0, 1, 'C');
    pdf.ln(5)

    # Datos Generales
    pdf.set_text_color(0, 0, 0);
    pdf.set_font("Arial", 'B', 11)
    pdf.cell(95, 8, f"Cliente: {nombre_cliente}", 0, 0)
    pdf.cell(95, 8, f"Categoria: {categoria}", 0, 1)
    pdf.set_font("Arial", '', 11)
    pdf.cell(95, 8, f"Puntaje: {score:.0f} / {score_max:.0f}", 0, 0)
    perc = (score / score_max * 100) if score_max > 0 else 0
    pdf.cell(95, 8, f"Avance: {perc:.1f}%", 0, 1);
    pdf.ln(4)

    # Bloque Certificación
    pdf.set_font("Arial", 'B', 12)
    if score >= 105:
        pdf.set_fill_color(40, 167, 69);
        pdf.set_text_color(255, 255, 255)
        txt = "ESTADO: CLIENTE CERTIFICADO SMARTFARM"
    else:
        pdf.set_fill_color(230, 230, 230);
        pdf.set_text_color(100, 100, 100)
        txt = "ESTADO: EN PROCESO DE CERTIFICACION"
    pdf.cell(190, 10, txt, 0, 1, 'C', True)
    pdf.set_text_color(0, 0, 0);
    pdf.ln(5)

    # --- INSERTAR GRÁFICO DE RADAR (VERSION COMPACTA) ---
    try:
        # Generamos la imagen un poco más pequeña en resolución para que no pese tanto
        img_bytes = radar_fig.to_image(format="png", width=700, height=450)

        with tempfile.NamedTemporaryFile(delete=False, suffix=".png") as tmp:
            tmp.write(img_bytes)
            tmp_path = tmp.name

        # Reducimos 'w' (ancho) a 85 y ajustamos la posición x para centrarlo (x=60 aprox)
        # Bajamos un poco el y para que no pise el bloque de certificación
        pdf.image(tmp_path, x=58, y=pdf.get_y() + 2, w=85)

        # Reducimos el salto de línea que sigue al gráfico (antes era 75)
        pdf.ln(65)

        os.unlink(tmp_path)

    except Exception as e:
        pdf.set_font("Arial", 'I', 8)
        pdf.cell(190, 10, f"(Gráfico no disponible: {e})", 0, 1, 'C')

    # Tabla
    pdf.set_font("Arial", 'B', 9);
    pdf.set_fill_color(240, 240, 240)
    pdf.cell(130, 8, "Punto Evaluado", 1, 0, 'C', True)
    pdf.cell(30, 8, "Pts", 1, 0, 'C', True)
    pdf.cell(30, 8, "Estado", 1, 1, 'C', True)

    pdf.set_font("Arial", '', 8)
    for row in tabla_data:
        pdf.cell(130, 7, row["Punto Evaluado"][:75], 1)
        pdf.cell(30, 7, row["Puntaje"], 1, 0, 'C')
        pdf.cell(30, 7, row["Estado"].replace("✅ ", "").replace("⚠️ ", "").replace("❌ ", ""), 1, 1, 'C')

    if recomendaciones:
        pdf.ln(5);
        pdf.set_font("Arial", 'B', 10);
        pdf.set_text_color(40, 167, 69)
        pdf.cell(190, 7, "Plan de Accion:", 0, 1)
        pdf.set_font("Arial", '', 9);
        pdf.set_text_color(0, 0, 0)
        pdf.multi_cell(190, 5, recomendaciones)

    # NUEVA PÁGINA: GLOSARIO
    pdf.add_page()
    pdf.set_font("Arial", 'B', 14);
    pdf.set_text_color(40, 167, 69)
    pdf.cell(190, 10, "Glosario de Criterios de Evaluacion 25/26", 0, 1, 'C');
    pdf.ln(5)

    pdf.set_text_color(0, 0, 0)
    for name, max_s, desc in items_glosario:
        pdf.set_font("Arial", 'B', 9);
        pdf.multi_cell(190, 5, f"{name} (Max: {max_s} pts)")
        pdf.set_font("Arial", '', 8);
        pdf.set_text_color(80, 80, 80)
        pdf.multi_cell(185, 4, f"Criterio: {desc}")
        pdf.ln(2);
        pdf.line(10, pdf.get_y(), 200, pdf.get_y());
        pdf.ln(2)
        pdf.set_text_color(0, 0, 0)

    return pdf.output(dest='S').encode('latin-1', 'ignore')


# --- UI STREAMLIT Y CARGA ---
# (Mantené el resto de tu lógica de UI de búsqueda y carga que ya funcionaba)

def get_record_detailed(selected_id, selected_timestamp, category):
    try:
        df_cat = load_data(EVALUATION_MAP[category]["worksheet"])
        record = df_cat[(df_cat['ID CLIENTE'].astype(str) == str(selected_id)) &
                        (df_cat['FECHA Y HORA'].astype(str) == str(selected_timestamp))]
        return record.iloc[0] if not record.empty else None
    except:
        return None


st.title("📋 Generador de Reportes SmartFarm")
main_df = load_data(MAIN_WORKSHEET_NAME)

if not main_df.empty:
    main_df['Selector'] = main_df['ID CLIENTE'].astype(str) + " - " + main_df['CLIENTE'].astype(str) + " (" + main_df[
        'FECHA Y HORA'].astype(str) + ")"
    seleccion = st.selectbox("🔍 Seleccionar Cliente:", ["..."] + main_df['Selector'].tolist())

    if seleccion != "...":
        id_sel = seleccion.split(" - ")[0]
        ts_sel = re.search(r'\((.*?)\)', seleccion).group(1)
        datos_p = \
        main_df[(main_df['ID CLIENTE'].astype(str) == id_sel) & (main_df['FECHA Y HORA'].astype(str) == ts_sel)].iloc[0]

        cat_sel = datos_p['CATEGORÍA DE EVALUACIÓN']
        detalle = get_record_detailed(id_sel, ts_sel, cat_sel)

        if detalle is not None:
            items_cfg = EVALUATION_MAP[cat_sel]["items"]
            score_obt = pd.to_numeric(datos_p['PUNTAJE TOTAL SMARTFARM'], errors='coerce')
            score_max = sum(i[1] for i in items_cfg)

            st.divider()
            c1, c2, c3 = st.columns(3)
            c1.metric("Puntaje", f"{score_obt:.0f}")
            c2.metric("Meta", "105 pts")
            c3.metric("Avance", f"{(score_obt / score_max * 100):.1f}%")

            fig_radar = crear_radar_chart(items_cfg, detalle)
            st.plotly_chart(fig_radar, use_container_width=True)

            tabla_data = []
            for item in items_cfg:
                v = pd.to_numeric(detalle.get(item[0].upper(), 0), errors='coerce')
                est = "✅ Óptimo" if v == item[1] else "⚠️ Mejorable" if v > 0 else "❌ Pendiente"
                tabla_data.append({"Punto Evaluado": item[0], "Puntaje": f"{v:.0f}/{item[1]}", "Estado": est})

            st.table(pd.DataFrame(tabla_data))
            txt_reco = st.text_area("Comentarios y Plan de Acción:", height=150)

            if st.download_button(
                    "📥 Descargar PDF con Gráfico y Glosario",
                    data=generar_pdf(datos_p['CLIENTE'], cat_sel, score_obt, score_max, tabla_data, txt_reco, items_cfg,
                                     fig_radar),
                    file_name=f"Reporte_{datos_p['CLIENTE']}.pdf",
                    mime="application/pdf", use_container_width=True
            ):
                st.balloons()
else:
    st.info("No hay datos disponibles.")

