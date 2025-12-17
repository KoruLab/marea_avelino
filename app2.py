import streamlit as st
import requests
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

# --- CONFIGURACIÓN DE PÁGINA ---
st.set_page_config(page_title="Mareas - Avelino", page_icon="ico.png", layout="centered")

# --- LISTA DE PUERTOS ---
puertos_data = [
    ("1", "Pasajes"), ("2", "Bilbao"), ("3", "Santander"), ("4", "Llanes"),
    ("5", "Ribadesella"), ("6", "Gijón"), ("7", "Avilés"), ("8", "Cudillero"),
    ("9", "Navia"), ("10", "Tapia"), ("11", "Ribadeo"), ("12", "Foz"),
    ("13", "Burela"), ("14", "San Cibrao"), ("15", "Cillero"), ("16", "Cariño"),
    ("17", "Cedeira"), ("18", "Ferrol"), ("19", "Sada"), ("20", "A Coruña"),
    ("21", "Malpica"), ("22", "Camariñas"), ("23", "Fisterra"), ("24", "Portosín"),
    ("25", "Ribeíra"), ("26", "Vilagarcía"), ("27", "Sanxenxo"), ("28", "Marín"),
    ("29", "Vigo"), ("30", "Baiona"), ("31", "Lisboa"), ("32", "Ayamonte"),
    ("33", "Isla Canela"), ("34", "Isla Cristina"), ("35", "Punta Umbría"),
    ("36", "Mazagón"), ("37", "Bonanza"), ("38", "Sevilla"), ("39", "Chipiona"),
    ("40", "Rota"), ("41", "Pto Sta María"), ("42", "Cádiz"), ("43", "La Carraca"),
    ("44", "Gallineras"), ("45", "Sancti Petri"), ("46", "Conil"), ("47", "Barbate"),
    ("48", "Tarifa"), ("49", "Algeciras"), ("50", "Sotogrande"), ("51", "Ceuta"),
    ("52", "Tánger"), ("53", "Arrecife"), ("54", "Pto Rosario"), ("55", "Morro Jable"),
    ("56", "Pto de la Luz"), ("57", "Arinaga"), ("58", "Pasito Blanco"),
    ("59", "Pto Nieves"), ("60", "St Cruz Tenerife"), ("61", "Los Gigantes"),
    ("62", "Pto Cruz"), ("63", "Los Cristianos"), ("64", "Granadilla"),
    ("65", "San Sebastián Gomera"), ("66", "St Cruz Palma"), ("67", "Pto Estaca"),
    ("70", "Langosteira"), ("71", "A Guarda"), ("72", "Bermeo")
]
dict_nombres_a_id = {nombre: idx for idx, nombre in puertos_data}
lista_nombres_limpios = [nombre for idx, nombre in puertos_data]

def obtener_desfase_espana(fecha):
    mes, dia = fecha.month, fecha.day
    if 3 < mes < 10: return 2
    if mes < 3 or mes > 10: return 1
    if mes == 3:
        u_dom = 31 - (datetime(fecha.year, 3, 31).weekday() + 1) % 7
        return 2 if dia >= u_dom else 1
    if mes == 10:
        u_dom = 31 - (datetime(fecha.year, 10, 31).weekday() + 1) % 7
        return 1 if dia >= u_dom else 2
    return 1

def get_mareas_dia(fecha, id_puerto):
    url = "https://ideihm.covam.es/api-ihm/getmarea"
    params = {"request": "gettide", "id": id_puerto, "format": "json", "date": fecha.strftime("%Y%m%d")}
    try:
        r = requests.get(url, params=params, timeout=10).json()
        return r["mareas"]["datos"]["marea"]
    except:
        return []

# --- INTERFAZ ---
col1, col2 = st.columns([1, 5]) # Ajusta el número para el tamaño
with col1:
    st.image("ico.png", width=380) # Aquí pones tu imagen
with col2:
    st.title("Avelino el Marino dice que está la marea")

col_a, col_b, col_c = st.columns([1, 2, 1])
with col_b:
    nombre_sel = st.selectbox("Selecciona puerto de referencia", lista_nombres_limpios, index=5)
    fecha_sel = st.date_input("Fecha", datetime.now())
    ajuste_local = st.toggle("Ver en Hora Local", value=True)

desfase = obtener_desfase_espana(fecha_sel) if ajuste_local else 0
id_p = dict_nombres_a_id[nombre_sel]

# --- OBTENCIÓN DE DATOS ---
with st.spinner('Consultando al IHM...'):
    m_ayer = get_mareas_dia(fecha_sel - timedelta(days=1), id_p)
    m_hoy = get_mareas_dia(fecha_sel, id_p)
    m_manana = get_mareas_dia(fecha_sel + timedelta(days=1), id_p)

if m_hoy:
    all_pts = []
    for lista, fecha_ref in [(m_ayer, fecha_sel-timedelta(days=1)), (m_hoy, fecha_sel), (m_manana, fecha_sel+timedelta(days=1))]:
        for m in lista:
            h, mn = map(int, m["hora"].split(':'))
            dt = datetime(fecha_ref.year, fecha_ref.month, fecha_ref.day, h, mn) + timedelta(hours=desfase)
            all_pts.append({"dt": dt, "alt": float(m["altura"]), "tipo": m["tipo"]})
    
    all_pts = sorted(all_pts, key=lambda x: x["dt"])

    # --- LÓGICA DE ESTADO ACTUAL ---
    # Forzamos la hora UTC y le sumamos el desfase de España
    hora_utc = datetime.utcnow() 
    desfase_actual = obtener_desfase_espana(hora_utc)
    hora_comparar = hora_utc + timedelta(hours=desfase_actual)

    if not ajuste_local:
         hora_comparar -= timedelta(hours=desfase_actual)

    antes = [p for p in all_pts if p["dt"] <= hora_comparar]
    despues = [p for p in all_pts if p["dt"] > hora_comparar]

    if antes and despues:
        p_previa, p_siguiente = antes[-1], despues[0]
        dif_previa = (hora_comparar - p_previa["dt"]).total_seconds() / 60
        dif_siguiente = (p_siguiente["dt"] - hora_comparar).total_seconds() / 60
        
        if dif_previa <= 15 or dif_siguiente <= 15:
            punto = p_previa if dif_previa <= 15 else p_siguiente
            estado = "ARRIBA DEL TODO" if punto["tipo"] == "pleamar" else "ABAJO DEL TODO"
        else:
            estado = "SUBIENDO" if p_siguiente["tipo"] == "pleamar" else "BAJANDO"
        
        st.title(estado)
        t_restante = p_siguiente["dt"] - hora_comparar
        h_q, m_q = t_restante.seconds // 3600, (t_restante.seconds // 60) % 60
        texto_t = f"{h_q} h y {m_q} minutos" if h_q > 0 else f"{m_q} minutos"
        st.subheader(f"Quedan {texto_t} para la {p_siguiente['tipo']} completa")
    
    st.divider()

    # --- TABLA ---
    pts_hoy = [p for p in all_pts if p["dt"].date() == fecha_sel]
    df_tabla = pd.DataFrame([{
        "Evento": p["tipo"].capitalize(), 
        "Hora": p["dt"].strftime("%H:%M"), 
        "Altura (m)": f"{p['alt']:.2f}"
    } for p in pts_hoy])
    st.table(df_tabla)

    # --- GRÁFICA CON BARRA DE "AHORA" ---
    t_inicio_g = datetime(fecha_sel.year, fecha_sel.month, fecha_sel.day, 0, 0) + timedelta(hours=desfase) - timedelta(hours=6)
    t_fin_g = datetime(fecha_sel.year, fecha_sel.month, fecha_sel.day, 23, 59) + timedelta(hours=desfase) + timedelta(hours=6)
    
    timeline = [t_inicio_g + timedelta(minutes=10*i) for i in range(int((t_fin_g - t_inicio_g).total_seconds()/60/10) + 1)]
    curva = []
    ahora_bar = []
    
    # Altura máxima para la barra (un poco más de la pleamar más alta)
    max_alt = max([p["alt"] for p in all_pts]) + 0.5

    for t in timeline:
        # Curva de marea
        a, d = [p for p in all_pts if p["dt"] <= t], [p for p in all_pts if p["dt"] > t]
        if a and d:
            p1, p2 = a[-1], d[0]
            dur = (p2["dt"] - p1["dt"]).total_seconds()
            prog = (t - p1["dt"]).total_seconds()
            v = (p1["alt"] + p2["alt"]) / 2 + (p1["alt"] - p2["alt"]) / 2 * np.cos(np.pi * prog / dur)
            curva.append(v)
        else: 
            curva.append(None)
        
        # Barra del momento actual (si la fecha es hoy)
        if fecha_sel == datetime.now().date():
            # Si 't' es el punto más cercano al 'ahora' (margen de 5 min)
            if abs((t - hora_comparar).total_seconds()) < 300: # 300 seg = 5 min
                ahora_bar.append(max_alt)
            else:
                ahora_bar.append(0)
        else:
            ahora_bar.append(0)

    # Preparamos los datos
    chart_data = pd.DataFrame({
        "Tiempo": timeline, 
        "Marea": curva,
        "Ahora": ahora_bar
    }).dropna(subset=["Marea"]).set_index("Tiempo")
    

    # Si es hoy, mostramos la barra en una gráfica de líneas superpuesta o mensaje
    if fecha_sel == datetime.now().date():
        st.write(f"📍 La marea a las {hora_comparar.strftime('%H:%M')}")
        # Para que se vea la barra vertical sobre la curva, usamos line_chart con ambas columnas
        # El color de 'Ahora' será distinto (usualmente Streamlit asigna colores automáticos)
        st.line_chart(chart_data, color=["#1f77b4", "#ff4b4b"]) # Azul para marea, Rojo para "Ahora"

else:
    st.error("No hay datos disponibles para esta seleccion.")

st.divider() # divisoria
st.caption("ℹ️ A partir de datos del Instituto Hidrográfico de la Marina")