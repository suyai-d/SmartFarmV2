import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime
from conexion import (
    load_data,
    get_gspread_client,
    SHEET_ID,
    MAIN_WORKSHEET_NAME,
    COL_PUNTAJE
)

# -----------------------------------------------------------
# CONFIGURACIÓN DE PÁGINA
# -----------------------------------------------------------
st.set_page_config(
    page_title="Gestión de Clientes - SmartFarm",
    layout="wide",
    page_icon="sf1.png"
)

# --- CONSTANTES ---
EVALUATION_CATEGORIES = ["Granos", "Ganadería", "Cultivos de Alto Valor"]
BRANCHES = ["Córdoba", "Pilar", "Sinsacate", "Arroyito", "Santa Rosa"]
CLIENT_TYPES = ["Tipo 1", "Tipo 2", "Tipo 3"]
META_CERTIFICACION = 105

# EVALUATION_MAP se mantiene igual (es tu configuración de entrada)
EVALUATION_MAP = {
    "Granos": {
        "worksheet": "Granos",
        "items": [
            ("Item 1: Organización y estandarización de lotes.", 5, "Campos con límites / Campos totales  **-> Consideraciones:** En el caso de organizaciones con menos del 80% fuera del estándar, la puntuación de este ítem se restablece a cero."),
            ("Item 2: Línea de guiado.", 5, "Campos con guiado / Campos totales **-> Consideraciones:** Será requisito que al menos 70% de los lotes cuenten con guiado, caso contrario la puntuación de reestablece a cero"),
            ("Item 3: Organización altamente conectada.", 5, "Al menos un campo con tres tipos de labores cargadas."),
            ("Item 4: Uso de prescripción en el planificador de trabajo.", 10,
             "Captura de pantalla del Planificador de Trabajo con al menos una prescripción Variable (Rx) y un mínimo del 70% de avance. Luego hacer clieck en este plan y evidenciar que está vinculado a un archivo Rx, demostrando que ambas evidencias corresponden al mismo lote y a la misma operación. Se consideran válidos planes de trabajo entre 1 de junio 2026 y 1 de junio 2027."),
            ("Item 5: Uso de Motivos Ociosos.", 10, "Comprobar al menos 1 equipo que acumulen 30 horas de Motivos Ociosos, registradas en al menos 2 motivos ociosos. Capturar una imagen en el Analizadro de Máquinas utilizando el informe 'Motivos Ociosos - Horas del Motor', que muestre dos motivos cualesquiera que acumulen 30 horas o más. No se tendrán en cuenta los motivos ociosos 'Cancelado', 'Ignorado' o 'Indefinido'. Solo se otorgará puntuación si se cumplen todos los requisitos anteriores. Filtro de fechas entre 1 junio 2026 a 1 junio 2027."),
            ("Item 6: Envío remoto. Mezcla de tanque.", 5, "Captura de pantalla desde Operations Center donde se vea una mezcla de tanque generada con fecha actualizada anterior a febrero de 2026; o Captura de pantalla desde SIA evidenciando uso de ordenes de trabajo. **-> Consideraciones:** Para el caso de SIA los puntajes impactarán según se detalla a continuación: 20 a 30% 1 puntos | 30 a 40% 2 puntos | 40 a 50 % 3 puntos | más de 50% 5 puntos."),
            ("Item 7: % uso de autotrac en Tractor.", 10, "Captura de pantalla en analizador de máquina/ uso de tecnología donde se muestren todos los equipos de la organización. Filtro de fecha del 1 jun 2026 a 1 de jun 2027. **-> Consideraciones:** Se solicitará en promedio, un 60% de uso de autotrac en tractores de mas de 140 hp."),
            ("Item 8: % uso autotrac Cosecha.", 10, "Captura de pantalla en analizador de máquina/ uso de tecnología donde se muestren todos los equipos de la organización. Filtro de fecha del 1 jun 2026 a 1 de jun 2027. **-> Consideraciones:** Se solicitará en promedio, un 70% de uso de autotrac en cosechadoras."),
            ("Item 9: % uso autotrac Pulverización.", 10, "Captura de pantalla en analizador de máquina/ uso de tecnología donde se muestren todos los equipos de la organización. Filtro de fecha del 1 de jun 2026 a 1 de jun 2027 **-> Consideraciones:** Se solicitará en promedio, un 70% de uso de autotrac en pulverizadoras."),
            ("Item 10: Uso de funcionalidades avanzadas.", 20, "Autopath, ATTA, Guiado Pasivo y Machine Sync. Analizador de máquina - vista guiado - filtro del 1 de jun 2026 a 1 de jun 2027. **-> Consideraciones:** Se solicitará uso superior a 23% en algún equipo para alguna de las funciones mencionadas"),
            ("Item 11: Uso de tecnologías integradas de cosecha.", 10, "PGSA, PSA, ATA, Combine Advisor, Active Yield. Analizador de máquina - filtro de fecha del 1 jun 2026 al 1 jun 2027. **-> Consideraciones:** Se solicitrá un uso superior a 65% en algún equipo para alguna de las funcionalidades mencionadas."),
            ("Item 12: Uso de tecnologías integradas de pulverización.", 10, "Captura de pantalla desde Operations Center en Analizador de máquina/Tecnología de pulverizador. **-> Consideraciones:** Se solicitará un uso superior a 65% en algún equipo para alguna de las tecnologías mencionadas."),
            ("Item 13: Señal de corrección StarFire.", 5, "Captura de pantalla desde el Op Center en Analizador de máquina con filtro de fecha 1 jun 2026 a 1 jun 2027 | 'Uso de Tecnología - Metricas de StarFire'. **->Consideraciones:** Se solicitará señal de corrección SF-RTK con uso superior al 80% en al menos un equipo."),
            ("Item 14: El cliente tiene paquete CSC.", 5, "Factura del paquete contratado"),
            ("Item 15: Protocolo en Agronomy Analyzer.", 15, "Captura de pantalla desde <Agronomy Analyzer> donde se evidencie el nombre de la organizacióon, el año y el estado."),
            ("Item 16: Servicio de conectividad JDLink activado en al menos una máquina de otra marca/utilitarios.", 15, "Captura de pantalla desde Configuración/Equipos en Operations Center (PLA no se considera otra marca)."),
        ]
    },
    "Ganadería": {
        "worksheet": "Ganadería",
        "items": [
            ("Item 1: Organización y estandarización de lotes.", 10, "Campos con límites / Campos totales  **-> Consideraciones:** En el caso de organizaciones con menos del 80% fuera del estándar, la puntuación de este ítem se restablece a cero."),
            ("Item 2: Labor Digitalizada.", 15,"En al menos un lote tener digitalizada la capa de siembra y cosecha (mapa picado). **-> Consideraciones:** Sicuenta con las dos capas 15 puntos, sino el ítem se considera cero."),
            ("Item 3: Manejo Variable.", 10, "Desde el analizador de trabajo captura de pantalla que evidencia Siembra o Fertilización variable durante la campaña 2026/2027 eh el lote presentado en el criterio anterior (Labor digitalizada)."),
            ("Item 4: Uso del planificador de trabajo.", 20, "Captura de pantalla en la secció Planificador de Trabajo con al menos un trabajo entre el 1 jun de 2026 a 1 jun de 2027. **-> Consideraciones:** Se considera como plan válido aquellas operaciones asociadas a ganadería, evidenciándose con el tipo de cultivo que incluyan operador y producto asociado."),
            ("Item 5: Equipos registrados en Operations Center.", 10,
             "Captura de pantalla: Configuración -> Equipo -> Pestaña Apero con al menos un implemento asociado a ganadería, Ej: cargador frontal, segadora, etc."),
            ("Item 6: Conectividad JDLink en tractores John Deere.", 10, "Captura de pantalla: Configuración -> Equipo: captura sin filtro doende se visualice el total de tractores."),
            ("Item 7: Planes de mantenimiento en tractores.", 10, "Mantenimiento -> Mantenimiento -> Pestaña Todos los Equipos: exportar excel. El cálculo se realizará tomando las columnas <Estado de Plan de mantenimiento de fábrica> y <Estado de Plan de mantenimiento personalizado>". **-> Consideraciones:** será requisito para obtener los 10 puntos, que el 30% o más de los tractores cuenten con planes de mantenimiento."),
            ("Item 8: Mapeo de constituyentes.", 20, "Captura de pantalla desde el Analizador de campos, con las capas de un mapa de pocado donde se evidencia el sensado de constituyentes, en la temporada 2026 y/o 2027."),
            ("Item 9: Mapeo de corte o henificación.", 20, "Captura de pantalla desde el Analizador de campos, con el mapa de corte o henificación registrados, en la temporada 2026 y/o 2027."),
            ("Item 10: Alertas personalizables.", 15, "Captura de pantalla desde la vista Mapa -> Equipos, seleccionar un equipo que muestre alguna alerta personalizable (ralentí, velocidad, nivel de combustible. La fecha debe ser anterior o igual al 31/01/2027."),
            ("Item 11: El cliente tiene paquete CSC.", 5,"Factura del paquete contratado."),
            ("Item 12: Conectividad JDLink en rotoenfardadoras y megaenfardadores John Deere.", 5, "Captura de pantalla desde Configuración -> Equipos -> Aperos que demuestre el servicio de conectividad JDLinks en rotoenfardadoras y/o megaenfardadoras."),
        ]
    },
    "Cultivos de Alto Valor": {
        "worksheet": "Cultivos de Alto Valor",
        "items": [
            ("Item 1: Organización y estandarización de lotes.", 5, "Campos con  límites / Campos totales **-> Consideraciones:** En el caso de organizaciones con menos del 60% fuera del estándar, la puntuación de este ítem se restablece a cero."),
            ("Item 2: Labor Digitalizada.", 20, "Tener una operación digitalizada. Presentar el pdf del informe del Analizador de Trabajo de cualquier operación, ya sea preparación de suelo, siembra, pulverización o cosecha que se haya realizado. El equipo que haya realizado la labor tiene que ser una tractor de menos de 100 hp."),
            ("Item 3: Servicio de conectividad JDLink activado en tractores John Deere.", 10, "Captura de pantalla Configuración -> Equipo, que demuestre la conectividad JDLink en tractores de menos de 100 hp. **-> Consideraciones:** Si la organización posee menos del 50% de máquinas con servicio de conectividad activado, la puntuación se reestablece a cero."),
            ("Item 4: Lineas de Guiado.", 5, "Campos sin guiado / Campos totales. Para obtener los 5 puntos, el 20% o más de los lotes deben contar con guiado."),
            ("Item 5: % Uso Autotrac Tractor.", 20, "Captura de pantalla desde Analizador de máquina -> Utilización de tecnología -> Guiado donde se muestren todos los equipos de la organización. Filtro del 1 jun 26 al 1 jun 27. Se colicitará en promedio un 30% de uso de Autotrac en tractores de menos de 100 hp."),
            ("Item 6: Uso de funcionalidades avanzadas.", 20, "Exportar PDF desde el analizador de máquina, vista guiado, con filtro desde el 1 jun 26 al 1 jun 27. Debe mostrar uso en tractores de menos de 100 hp."),
            ("Item 7: Señal de corrección StarFire.", 10, "Captura de pantalla desde Analizador de máquina -> Métricas de StarFire, filtro de fecha desde 1 jun 26 a 1 jun 27. **-> Consideraciones:** SF2/SF3/SF-RTK/RTK en al menos una etapa del ciclo productivo."),
            ("Item 8: Paquete contratado con el concesionario (CSC).", 5, "Factura del paquete contratado."),
            ("Item 9: Servicio de conectividad JDLink en al menos una máquina de otra marca/utilitario.", 15, "Captura desde Configurción -> Equipo, demostrando al menos un equipo no JD con conectividad."),
            ("Item 10: Operadores Registrados en Operations Center.", 5, "Captura de pantalla desde Configuración -> Gestor de equipo -> operadores, debe verse al menos un empleado añadido."),
            ("Item 11: Planes de mantenimiento en tractores.", 5, "Mantenimiento -> Mantenimiento -> Pestaña Todos los Equipos: exportar excel. El cálculo se realizará tomando las columnas "Estado de Plan de mantenimiento de fábrica" y "Estado de Plan de mantenimiento personalizado". **-> Consideraciones:** será requisito para obtener los 10 puntos, que el 30% o más de los tractores cuenten con planes de mantenimiento."),
            ("Item 12: Alertas personalizables.", 15, "Captura de pantalla desde la vista Mapa -> Equipos, seleccionar un equipo que muestre alguna alerta personalizable (ralentí, velocidad, nivel de combustible. La fecha debe ser anterior o igual al 31/01/2027."),
            ("Item 13: Uso del planificador de trabajo para alguna operación.", 15, "Captura de pantalla: Planificador de Trabajo con al menos un trabajo entre el 1 jun 26 y 1 jun 27. Se considera plan de trabajo válido aquillas operaciones asociadas a HVC, evidenciandose con el tipo de cultivo o realización con tractor de baja potencia."),
        ]
    }
}


# --- FUNCIONES AUXILIARES ---
def get_row_index(worksheet, id_cliente, timestamp):
    data = worksheet.get_all_values()
    if not data: return None
    df_idx = pd.DataFrame(data[1:], columns=data[0])
    # Normalizamos columnas para búsqueda segura: 'ID CLIENTE' y 'FECHA DE REGISTRO'
    df_idx.columns = [c.strip().upper() for c in df_idx.columns]

    # IMPORTANTE: Usamos los nombres normalizados en mayúsculas
    match = df_idx[
        (df_idx['ID CLIENTE'].astype(str) == str(id_cliente)) &
        (df_idx['FECHA Y HORA'].astype(str) == str(timestamp))
        ]
    return match.index[0] + 2 if not match.empty else None


# -----------------------------------------------------------
# INTERFAZ PRINCIPAL CON 4 PESTAÑAS
# -----------------------------------------------------------
st.title("🚜 Gestión de Clientes SmartFarm")

t1, t2, t3, t4 = st.tabs(["➕ Registro", "✏️ Modificar", "📊 Análisis General", "🎯 Análisis de Ítems"])

# --- TAB 1: REGISTRO (Misma lógica) ---
with t1:
    st.header("Nuevo Registro")
    cat_seleccionada = st.selectbox("Categoría de Evaluación", EVALUATION_CATEGORIES, key="cat_reg")

    with st.form("f_reg_cliente", clear_on_submit=True):
        c1, c2 = st.columns(2)
        id_c = c1.text_input("ID Cliente (7 dígitos)", max_chars=7)
        nom = c2.text_input("Razón Social")

        c3, c4 = st.columns(2)
        suc = c3.selectbox("Sucursal", BRANCHES)
        tip = c4.selectbox("Tipo de Cliente", CLIENT_TYPES)

        st.divider()
        scores = {}
        items_list = EVALUATION_MAP[cat_seleccionada]["items"]
        cols = st.columns(2)

        for i, (name, max_s, desc) in enumerate(items_list):
            with cols[i % 2]:
                scores[name] = st.slider(f"{name}", 0, max_s, 0, key=f"s_{cat_seleccionada}_{i}")
                with st.expander("Ayuda"): st.write(desc)

        if st.form_submit_button("✅ Guardar"):
            if len(id_c) == 7 and nom:
                try:
                    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    total = sum(scores.values())
                    client = get_gspread_client()
                    sh = client.open_by_key(SHEET_ID)

                    # Guardar en Hoja Principal
                    sh.worksheet(MAIN_WORKSHEET_NAME).append_row([now, cat_seleccionada, id_c, nom, suc, tip, total])
                    # Guardar en Hoja Detalle
                    sh.worksheet(EVALUATION_MAP[cat_seleccionada]["worksheet"]).append_row(
                        [now, id_c] + list(scores.values()))

                    st.success("¡Cliente registrado!")
                    st.cache_data.clear()
                except Exception as e:
                    st.error(f"Error: {e}")
            else:
                st.warning("Complete ID (7 dígitos) y Nombre.")
    st.link_button("📂 Acceder a Carpeta de Evidencias (Drive)",
                   "https://drive.google.com/drive/folders/1ojOeFXuiPof9R0qTL9BPeipig9pwOdzW?usp=sharing")

# --- TAB 2: MODIFICAR ---
with t2:
    df_m = load_data(MAIN_WORKSHEET_NAME)
    if not df_m.empty:
        df_m['LABEL'] = df_m['ID CLIENTE'].astype(str) + " - " + df_m['CLIENTE'].astype(str)
        choice = st.selectbox("Seleccione para editar", ["..."] + df_m['LABEL'].tolist())

        if choice != "...":
            sel_row = df_m[df_m['LABEL'] == choice].iloc[0]
            cat = sel_row['CATEGORÍA DE EVALUACIÓN']

            # Cargar datos de la hoja específica
            df_detail = load_data(EVALUATION_MAP[cat]["worksheet"])

            detail_match = df_detail[
                (df_detail['ID CLIENTE'].astype(str) == str(sel_row['ID CLIENTE'])) &
                (df_detail['FECHA Y HORA'].astype(str) == str(sel_row['FECHA Y HORA']))
                ]

            if not detail_match.empty:
                ev_row = detail_match.iloc[0]
                with st.form("f_mod_cliente"):
                    st.subheader(f"Editando: {sel_row['CLIENTE']}")
                    c1, c2 = st.columns(2)
                    new_nom = c1.text_input("Nombre", sel_row['CLIENTE'])
                    new_suc = c2.selectbox("Sucursal", BRANCHES, index=BRANCHES.index(sel_row['SUCURSAL']))

                    st.divider()
                    new_scores = {}
                    cols_ed = st.columns(2)

                    # AQUÍ ESTÁ LA CORRECCIÓN:
                    # Traemos nombre, puntaje máximo Y la descripción (desc)
                    for i, (name, max_s, desc) in enumerate(EVALUATION_MAP[cat]["items"]):
                        col_name = name.strip().upper()
                        val = int(ev_row.get(col_name, 0))

                        with cols_ed[i % 2]:
                            # Mostramos el Slider
                            new_scores[name] = st.slider(name, 0, max_s, val, key=f"mod_{i}")
                            # Agregamos el expander de ayuda igual que en el Registro
                            with st.expander("Ayuda"):
                                st.write(desc)

                    if st.form_submit_button("💾 Actualizar"):
                        # ... (el resto del código de guardado se mantiene igual)
                        try:
                            client = get_gspread_client()
                            sh = client.open_by_key(SHEET_ID)

                            # Update Main
                            ws1 = sh.worksheet(MAIN_WORKSHEET_NAME)
                            idx1 = get_row_index(ws1, sel_row['ID CLIENTE'], sel_row['FECHA Y HORA'])
                            if idx1:
                                ws1.update_cell(idx1, 4, new_nom)
                                ws1.update_cell(idx1, 5, new_suc)
                                ws1.update_cell(idx1, 7, sum(new_scores.values()))

                            # Update Detail
                            ws2 = sh.worksheet(EVALUATION_MAP[cat]["worksheet"])
                            idx2 = get_row_index(ws2, sel_row['ID CLIENTE'], sel_row['FECHA Y HORA'])
                            if idx2:
                                headers = [h.strip().upper() for h in ws2.row_values(1)]
                                for k, v in new_scores.items():
                                    if k.strip().upper() in headers:
                                        col_idx = headers.index(k.strip().upper()) + 1
                                        ws2.update_cell(idx2, col_idx, v)

                            st.success("¡Datos actualizados!")
                            st.cache_data.clear()
                            st.rerun()
                        except Exception as e:
                            st.error(f"Error: {e}")

    st.link_button("📂 Acceder a los criterios de las evidencias",
                   "https://grupoconci-my.sharepoint.com/:b:/g/personal/sdagatti_conci_com_ar/IQB5BY2HD4prT4V8NbjZMc6GAbizqrM1VffpTaUpKicFAVg?e=XOBqJc")

# --- TAB 3: ANÁLISIS GENERAL (CON MÉTRICAS GLOBALES) ---
with t3:
    df_a = load_data(MAIN_WORKSHEET_NAME)
    if not df_a.empty:
        target = COL_PUNTAJE.upper()
        df_a[target] = pd.to_numeric(df_a[target], errors='coerce').fillna(0)
        df_a['CERTIFICA'] = df_a[target] >= META_CERTIFICACION

        st.header("📈 Estado General de la Red")

        # --- NUEVA SECCIÓN: MÉTRICAS GLOBALES ---
        total_clientes = len(df_a)
        total_certificados = df_a['CERTIFICA'].sum()
        cert_porcentaje_global = (total_certificados / total_clientes * 100) if total_clientes > 0 else 0
        promedio_global = df_a[target].mean()

        m1, m2, m3 = st.columns(3)
        m1.metric("Total Inscriptos", f"{total_clientes} Clientes")
        m2.metric("% Certificación Global", f"{cert_porcentaje_global:.1f}%",
                  help="Porcentaje de clientes en toda la red que superan los 105 puntos.")
        m3.metric("Promedio de Puntaje", f"{promedio_global:.1f} Pts")

        st.divider()

        # Filtros Rápidos
        c1, c2 = st.columns(2)
        f_cat = c1.multiselect("Filtrar por Categorías", EVALUATION_CATEGORIES, default=EVALUATION_CATEGORIES,
                               key="f_gen_cat")
        f_suc = c2.multiselect("Filtrar por Sucursales", BRANCHES, default=BRANCHES, key="f_gen_suc")

        df_f = df_a[df_a['CATEGORÍA DE EVALUACIÓN'].isin(f_cat) & df_a['SUCURSAL'].isin(f_suc)]

        if not df_f.empty:
            # Ranking Individual
            st.plotly_chart(
                px.bar(df_f.sort_values(target, ascending=True),
                       x=target, y='CLIENTE', color='CATEGORÍA DE EVALUACIÓN',
                       orientation='h', height=500,
                       title="🏆 Ranking Individual de Clientes"), use_container_width=True)

            st.divider()

            # Desempeño por Sucursal
            st.subheader("🏢 Desempeño y Certificación por Sucursal")

            stats_suc = df_f.groupby('SUCURSAL').agg(
                Inscriptos=(target, 'count'),
                Promedio=(target, 'mean'),
                Certificados=('CERTIFICA', 'sum')
            ).reset_index()

            stats_suc['% Certificación'] = (stats_suc['Certificados'] / stats_suc['Inscriptos'] * 100).round(1)

            st.dataframe(
                stats_suc.sort_values("% Certificación", ascending=False),
                column_config={
                    "% Certificación": st.column_config.ProgressColumn("% Certificación", min_value=0, max_value=100,
                                                                       format="%f%%"),
                    "Promedio": st.column_config.NumberColumn(format="%.1f")
                },
                use_container_width=True, hide_index=True
            )
        else:
            st.info("No hay datos para los filtros seleccionados.")
    else:
        st.info("No hay datos disponibles.")

# --- TAB 4: ANÁLISIS DE ÍTEMS (CORRECCIÓN DEFINITIVA DE FORMATO) ---
with t4:
    df_a = load_data(MAIN_WORKSHEET_NAME)
    if not df_a.empty:
        st.header("🎯 Oportunidades de Mejora por Ítem")

        # Filtros (Categoría, Sucursal, Clientes) se mantienen igual...
        cat_analizar = st.selectbox("Seleccionar Categoría", EVALUATION_CATEGORIES, key="cat_t4")
        df_cat_only = df_a[df_a['CATEGORÍA DE EVALUACIÓN'] == cat_analizar]

        suc_dispo = sorted(df_cat_only['SUCURSAL'].unique().tolist())
        suc_sel = st.selectbox("Filtrar por Sucursal", ["TODAS"] + suc_dispo, key="suc_t4")
        if suc_sel != "TODAS":
            df_cat_only = df_cat_only[df_cat_only['SUCURSAL'] == suc_sel]

        clientes_dispo = sorted(df_cat_only['CLIENTE'].unique().tolist())
        clientes_sel = st.multiselect("Seleccionar Clientes específicos", clientes_dispo, default=clientes_dispo,
                                      key="cli_t4")

        if clientes_sel:
            df_detalles = load_data(EVALUATION_MAP[cat_analizar]["worksheet"])
            ids_sel = df_cat_only[df_cat_only['CLIENTE'].isin(clientes_sel)]['ID CLIENTE'].astype(str).tolist()
            df_det_f = df_detalles[df_detalles['ID CLIENTE'].astype(str).isin(ids_sel)]

            if not df_det_f.empty:
                items_cfg = EVALUATION_MAP[cat_analizar]["items"]
                analisis_items = []

                for name, max_val, desc in items_cfg:
                    col_name = name.strip().upper()
                    if col_name in df_det_f.columns:
                        promedio = pd.to_numeric(df_det_f[col_name], errors='coerce').mean()
                        # Calculamos el porcentaje como valor de 0 a 100
                        perc_avance = (promedio / max_val * 100) if max_val > 0 else 0

                        analisis_items.append({
                            "Ítem": name,
                            "Máximo": max_val,
                            "Promedio": round(promedio, 2),
                            "% Avance": round(perc_avance, 1),  # Guardamos como 64.3 por ejemplo
                            "Estado": "⚠️ HACER FOCO" if perc_avance < 70 else "✅ Buen nivel"
                        })

                df_resumen = pd.DataFrame(analisis_items)

                # --- ORDENAMIENTO POR PRIORIDAD (De menor a mayor avance) ---
                # Ordenamos el DataFrame para que los que tienen menos % aparezcan arriba
                df_resumen_ordenado = df_resumen.sort_values(by="% Avance", ascending=True)
                
                # Ajuste de altura dinámica basado en la cantidad de ítems
                h_calc = (len(df_resumen_ordenado) + 1) * 38
                
                # 1. Tabla (mantenemos el orden original de los ítems para que sea fácil de leer)
                st.dataframe(
                    df_resumen.style.apply(lambda x: ['background-color: #ffe6e6' if v == "⚠️ HACER FOCO" else '' for v in x], subset=['Estado']),
                    column_config={
                        "Promedio": st.column_config.NumberColumn("Promedio", format="%.2f"),
                        "% Avance": st.column_config.ProgressColumn("% Avance", format="%d%%", min_value=0, max_value=100)
                    },
                    use_container_width=True, 
                    hide_index=True, 
                    height=h_calc
                )
                
                st.divider()
                
                # 2. Gráfico de Barras Priorizado
                # Nota: Plotly por defecto grafica de abajo hacia arriba, 
                # así que para que el menor % esté "arriba", usamos ascending=False en el gráfico
                fig_gap = px.bar(
                    df_resumen_ordenado, 
                    x="% Avance", 
                    y="Ítem", 
                    orientation='h',
                    title=f"🔥 Prioridades de Mejora - {cat_analizar}",
                    color="% Avance", 
                    color_continuous_scale='RdYlGn', 
                    range_x=[0,100],
                    height=600,
                    text_auto='.1f' # Esto agrega el numerito del % adentro de la barra
                )
                
                # Invertimos el eje Y para que el de menor puntaje sea el primero arriba
                fig_gap.update_yaxes(autorange="reversed")
                
                # Línea de meta
                fig_gap.add_vline(x=70, line_dash="dash", line_color="red", annotation_text="Meta 70%")
                
                st.plotly_chart(fig_gap, use_container_width=True)



