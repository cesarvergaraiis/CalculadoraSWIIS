import streamlit as st
import pandas as pd
from datetime import datetime, timedelta, time
import math
import random
import base64
from streamlit_gsheets import GSheetsConnection

# --- CONFIGURACIÓN DE LA PÁGINA ---
st.set_page_config(page_title="SW Calculator", layout="centered")

# --- CONSTANTES ---
URL_SHEET = "https://docs.google.com/spreadsheets/d/1phPfVZrXO3reP4xoeltILvOIRmNMqhS4aQz4-601_Pk/edit?usp=sharing"
START_NORMAL, END_NORMAL = time(9, 30), time(18, 30)
START_FRI, END_FRI = time(9, 0), time(15, 30)
LUNCH_START, LUNCH_END = time(13, 30), time(14, 30)

#homenaje a yisus#
reco_reco = [
    "RWwgZXF1aWxpYnJpbyBlbiBsYSBjYXJnYSBkZSB0cmFiYWpvIGVzIGxhIGJhc2UgZGUgdW4gZXF1aXBvIHNvc3RlbmlibGUu",
    "Y3VhbmRvIHR1IGPDs2RpZ28gbm8gY29tcGlsZSwgS2VlcCBjYWxtIGFuZCByZWNvcmVjby4=",
    "QXNpZ25hciBjb24gY3JpdGVyaW8gcG90ZW5jaWEgZWwgdGFsZW50byBkZWwgZXF1aXBvLg==",
    "VW4gYnVlbiBwbGFuaWZpY2Fkb3IgdmUgZWwgdG9kbyBzaW4gcGVyZGVyIGxvcyBkZXRhbGxlcy4=",
    "RWwgb3JkZW4gZW4gbG9zIHByb3llY3RvcyBjcmVhIGxpYmVydGFkIHBhcmEgaW5ub3Zhci4=",
    "RGlzdHJpYnVpciBiaWVuIGVsIHRyYWJham8gZXMgY3VpZGFyIGEgbGFzIHBlcnNvbmFzLg==",
    "Q2FkYSB0YXJlYSBhc2lnbmFkYSBjb3JyZWN0YW1lbnRlIGFjZXJjYSBhbCBlcXVpcG8gYWwgw6l4aXRvLg==",
    "TGEgY2xhcmlkYWQgZW4gbGEgcGxhbmlmaWNhY2nDs24gcmVkdWNlIGxhIGluY2VydGlkdW1icmUu",
    "VW4gZXF1aXBvIGVxdWlsaWJyYWRvIHJpbmRlIG3DoXMgeSBtZWpvci4=",
    "QW50aWNpcGFyc2UgZXMgbGEgbWVqb3IgZm9ybWEgZGUgbGlkZXJhciBwcm95ZWN0b3Mu",
    "R2VzdGlvbmFyIGJpZW4gbGEgY2FyZ2EgZXZpdGEgZWwgZGVzZ2FzdGUgZGVsIGVxdWlwby4=",
    "TGEgZWZpY2llbmNpYSBuYWNlIGRlIHVuYSBidWVuYSBvcmdhbml6YWNpw7NuLg==",
    "UGxhbmlmaWNhciBlcyB0cmFuc2Zvcm1hciBlbCBjYW9zIGVuIGVzdHJhdGVnaWEu",
    "QXNpZ25hciB0YXJlYXMgZXMgdGFtYmnDqW4gYXNpZ25hciBjb25maWFuemEu",
    "VW4gYnVlbiBlcXVpbGlicmlvIHBlcm1pdGUgcXVlIHRvZG9zIGJyaWxsZW4u",
    "Q29vcmRpbmFyIGJpZW4gZXMgbXVsdGlwbGljYXIgZWwgaW1wYWN0byBkZWwgZXF1aXBvLg==",
    "RWwgYmFsYW5jZSBjb3JyZWN0byBjb252aWVydGUgZXNmdWVyem8gZW4gcmVzdWx0YWRvcy4=",
    "TGEgb3JnYW5pemFjacOzbiBlcyBsYSBhcnF1aXRlY3R1cmEgZGVsIMOpeGl0by4=",
    "VW4gcGxhbiBjbGFybyBndcOtYSBpbmNsdXNvIGVuIGxhIGluY2VydGlkdW1icmUu"
]

def reco(txt_base64):
    return base64.b64decode(txt_base64).decode('utf-8')

def redondear_a_media_hora(dt):
    minutos = dt.minute
    if minutos < 15: return dt.replace(minute=0, second=0, microsecond=0)
    elif minutos < 45: return dt.replace(minute=30, second=0, microsecond=0)
    else: return (dt + timedelta(hours=1)).replace(minute=0, second=0, microsecond=0)

def normalizar_pais(p):
    val = str(p).strip().upper()
    mapa = {
        "CHILE": "CL",
        "ARGENTINA": "AR",
        "MEXICO": "MX",
        "MÉXICO": "MX",
        "TODOS": "ALL",
        "LATAM": "ALL"
    }
    return mapa.get(val, val)

def parsear_fecha(val):
    if pd.isna(val) or str(val).strip() == "":
        return None
    if isinstance(val, datetime):
        return val.date()
    if hasattr(val, "date"):
        return val.date()
    s = str(val).strip()
    if len(s) >= 10 and s[4] == "-" and s[:4].isdigit():
        return pd.to_datetime(s).date()
    return pd.to_datetime(s, dayfirst=True).date()

def normalizar_hora(t):
    if pd.isna(t) or str(t).strip() == "":
        return None
    if isinstance(t, time): return t
    if isinstance(t, datetime): return t.time()
    if isinstance(t, str):
        t_str = t.strip()
        for fmt in ("%H:%M:%S", "%H:%M"):
            try: return datetime.strptime(t_str, fmt).time()
            except ValueError: continue
    return None

@st.cache_data(ttl=60)
def cargar_datos():
    conn = st.connection("gsheets", type=GSheetsConnection)
    df = conn.read(spreadsheet=URL_SHEET, worksheet="1594771444")
    feriados = {
        'CL': pd.to_datetime(df.iloc[:, 0].dropna(), dayfirst=True).dt.date.tolist(),
        'MX': pd.to_datetime(df.iloc[:, 2].dropna(), dayfirst=True).dt.date.tolist(),
        'AR': pd.to_datetime(df.iloc[:, 1].dropna(), dayfirst=True).dt.date.tolist()
    }
    df_staff = df.iloc[:, [17, 19, 20, 21]].copy()
    df_staff.columns = ['Nombre', 'Rol', 'Pais', 'Estatus']
    df_activo = df_staff[df_staff['Estatus'].astype(str).str.upper() == 'YES'].dropna(subset=['Nombre'])

    df_idiomas = df.iloc[:, [4, 5, 6, 7, 8, 9]].copy()
    df_idiomas.columns = ['Nombre', 'H_Ini', 'H_Fin', 'Dias', 'F_Ini', 'F_Fin']
    df_idiomas = df_idiomas.dropna(subset=['Nombre', 'Dias'])

    # Columnas L a P: Fechas especiales sin cobertura | Fecha inicio2 | Fecha Fin2 | Hora inicio2 | Hora Fin2
    df_especiales = df.iloc[:, [11, 12, 13, 14, 15]].copy()
    df_especiales.columns = ['Pais', 'F_Ini', 'F_Fin', 'H_Ini', 'H_Fin']
    df_especiales = df_especiales.dropna(subset=['Pais', 'F_Ini'])

    placeholder = "Seleccione un colaborador"
    lista_sw = [placeholder] + sorted(df_activo[df_activo['Rol'].astype(str).str.upper() == 'SW']['Nombre'].tolist())
    lista_qa = [placeholder] + sorted(df_activo[df_activo['Rol'].astype(str).str.upper() == 'QA']['Nombre'].tolist())
    return lista_sw, lista_qa, feriados, df_activo, df_idiomas, df_especiales

def obtener_clase_hoy(fecha_dt, nombre, df_idiomas):
    if not nombre or nombre == "Seleccione un colaborador": return None, None
    clases = df_idiomas[df_idiomas['Nombre'] == nombre]
    dias_map = {"lunes": 0, "martes": 1, "miercoles": 2, "miércoles": 2, "jueves": 3, "viernes": 4}
    for _, clase in clases.iterrows():
        f_ini = parsear_fecha(clase['F_Ini'])
        f_fin = parsear_fecha(clase['F_Fin'])
        if f_ini and f_fin and (f_ini <= fecha_dt.date() <= f_fin):
            if any(d for d, n in dias_map.items() if d in str(clase['Dias']).lower() and n == fecha_dt.weekday()):
                return normalizar_hora(clase['H_Ini']), normalizar_hora(clase['H_Fin'])
    return None, None

def obtener_bloqueos_especiales_hoy(fecha_dt, pais, df_especiales):
    if df_especiales.empty or not pais:
        return []
    pais_norm = normalizar_pais(pais)
    bloqueos = []
    for _, fila in df_especiales.iterrows():
        pais_fila = normalizar_pais(fila['Pais'])
        if pais_fila not in (pais_norm, "ALL"):
            continue
        f_ini = parsear_fecha(fila['F_Ini'])
        f_fin = parsear_fecha(fila['F_Fin']) or f_ini
        if f_ini and (f_ini <= fecha_dt.date() <= f_fin):
            h_ini = normalizar_hora(fila['H_Ini']) or time(0, 0)
            h_fin = normalizar_hora(fila['H_Fin']) or time(23, 59)
            etiqueta = f"{fecha_dt.strftime('%d-%m-%Y')} ({h_ini.strftime('%H:%M')} - {h_fin.strftime('%H:%M')})"
            bloqueos.append((h_ini, h_fin, etiqueta))
    return bloqueos

def calcular_entrega(fecha_inicio, horas_objetivo, lista_feriados, pais_sw, nombre_sw, nombre_qa, df_idiomas, df_especiales, horas_totales_proyecto):
    fecha_actual = fecha_inicio
    horas_restantes = float(horas_objetivo)
    umbral_qa_horas = horas_totales_proyecto / 2

    feriado_det, clase_sw_det, clase_qa_det = False, False, False
    especiales_det = []
    horas_trabajadas_acumuladas = 0.0

    while horas_restantes > 0:
        if fecha_actual.weekday() >= 5 or fecha_actual.date() in lista_feriados:
            if fecha_actual.date() in lista_feriados: feriado_det = True
            fecha_actual = (fecha_actual + timedelta(days=1)).replace(hour=9, minute=30, second=0)
            continue

        es_viernes = fecha_actual.weekday() == 4
        es_verano = 1 <= fecha_actual.month <= 9
        h_ini_lab, h_fin_lab = (START_FRI, END_FRI) if (es_viernes and es_verano) else (START_NORMAL, END_NORMAL)
        inicio_j = datetime.combine(fecha_actual.date(), h_ini_lab)
        fin_j = datetime.combine(fecha_actual.date(), h_fin_lab)

        if fecha_actual < inicio_j: fecha_actual = inicio_j
        if fecha_actual >= fin_j:
            fecha_actual = (fecha_actual + timedelta(days=1)).replace(hour=9, minute=30, second=0)
            continue

        alm_ini = datetime.combine(fecha_actual.date(), LUNCH_START)
        alm_fin = datetime.combine(fecha_actual.date(), LUNCH_END)
        if alm_ini <= fecha_actual < alm_fin:
            fecha_actual = alm_fin
            continue

        # Fechas/horarios especiales sin cobertura por país
        hitos_especiales = []
        salto_especial = False
        for esp_ini, esp_fin, etiqueta in obtener_bloqueos_especiales_hoy(fecha_actual, pais_sw, df_especiales):
            b_ini = datetime.combine(fecha_actual.date(), esp_ini)
            b_fin = datetime.combine(fecha_actual.date(), esp_fin)
            if b_ini <= fecha_actual < b_fin:
                if etiqueta not in especiales_det:
                    especiales_det.append(etiqueta)
                fecha_actual = b_fin
                salto_especial = True
                break
            elif fecha_actual < b_ini:
                hitos_especiales.append(b_ini)

        if salto_especial:
            continue

        hitos_clases = []
        # SW: Ajuste incondicional
        sw_h_ini, sw_h_fin = obtener_clase_hoy(fecha_actual, nombre_sw, df_idiomas)
        if sw_h_ini:
            c_ini_sw = datetime.combine(fecha_actual.date(), sw_h_ini)
            c_fin_sw = datetime.combine(fecha_actual.date(), sw_h_fin)
            if c_ini_sw <= fecha_actual < c_fin_sw:
                clase_sw_det = True
                fecha_actual = c_fin_sw
                continue
            elif fecha_actual < c_ini_sw: hitos_clases.append(c_ini_sw)

        # QA: Ajuste SOLO si ya se trabajó el 50% o más de las horas totales
        if horas_trabajadas_acumuladas >= umbral_qa_horas:
            qa_h_ini, qa_h_fin = obtener_clase_hoy(fecha_actual, nombre_qa, df_idiomas)
            if qa_h_ini:
                c_ini_qa = datetime.combine(fecha_actual.date(), qa_h_ini)
                c_fin_qa = datetime.combine(fecha_actual.date(), qa_h_fin)
                if c_ini_qa <= fecha_actual < c_fin_qa:
                    clase_qa_det = True
                    fecha_actual = c_fin_qa
                    continue
                elif fecha_actual < c_ini_qa: hitos_clases.append(c_ini_qa)

        prox_hito = min([fin_j] + ([alm_ini] if fecha_actual < alm_ini else []) + hitos_clases + hitos_especiales)
        disponible = (prox_hito - fecha_actual).total_seconds() / 3600

        if horas_restantes <= disponible:
            res = fecha_actual + timedelta(hours=horas_restantes)
            return redondear_a_media_hora(res), feriado_det, clase_sw_det, clase_qa_det, especiales_det
        else:
            horas_restantes -= disponible
            horas_trabajadas_acumuladas += disponible
            fecha_actual = prox_hito

    return redondear_a_media_hora(fecha_actual), feriado_det, clase_sw_det, clase_qa_det, especiales_det

# --- INTERFAZ ---
st.title("🗓️ SW Calculator IIS - Latam🧮")

try:
    lista_sw, lista_qa, todos_feriados, df_staff, df_idiomas, df_especiales = cargar_datos()
    col_a, col_b = st.columns(2)
    with col_a: nombre_dev = st.selectbox("Seleccionar SW", lista_sw)
    with col_b: nombre_qa = st.selectbox("Seleccionar QA", lista_qa)

    c1, c2, c3 = st.columns([2, 1, 1])
    f_inicio = c1.date_input("Fecha Inicio", datetime.now(), format="DD/MM/YYYY")
    h_inicio = c2.time_input("Hora Inicio", time(9, 30), step=1800)
    horas_totales = c3.number_input("Horas Proyecto", min_value=1, value=8)

    if st.button("🚀 Generar Cronograma", use_container_width=True):
        if nombre_dev != "Seleccione un colaborador":
            pais = df_staff[df_staff['Nombre'] == nombre_dev]['Pais'].values[0]
            dt_inicio = datetime.combine(f_inicio, h_inicio)
            hitos_dict = {"Feedback": 0.25, "Materiales": 0.50, "Dummy": 0.75, "1st Link": 1.00}
            fechas_finales, f_fnd, sw_c_fnd, qa_c_fnd = [], False, False, False
            esp_detectados = []

            for h, p in hitos_dict.items():
                h_obj = min(horas_totales * p, 8.0) if h == "Feedback" else horas_totales * p
                res, f, c_sw, c_qa, esp_list = calcular_entrega(
                    dt_inicio, h_obj, todos_feriados.get(pais, []), pais,
                    nombre_dev, nombre_qa, df_idiomas, df_especiales, horas_totales
                )
                fechas_finales.append(res.strftime("%d-%m-%Y %H:%M"))
                if f: f_fnd = True
                if c_sw: sw_c_fnd = True
                if c_qa: qa_c_fnd = True
                for item in esp_list:
                    if item not in esp_detectados:
                        esp_detectados.append(item)

            if f_fnd: st.warning(f"📌 Feriado detectado en {pais}.")
            if esp_detectados:
                st.warning(f"⏰ Ajuste por fecha especial sin cobertura en {pais}: {', '.join(esp_detectados)}.")
            if sw_c_fnd: st.warning(f"💻 Ajuste por clase del SW ({nombre_dev}).")
            if qa_c_fnd: st.warning(f"🔍 Ajuste por clase del QA ({nombre_qa}) en la 2da mitad.")

            st.table(pd.DataFrame([fechas_finales], columns=hitos_dict.keys()))
            st.text_area("Copia rápida:", value="\n".join(fechas_finales))
            mensaje = reco(random.choice(reco_reco))
            st.info(mensaje)

    st.markdown("---")
    st.button("v1.7 - IIS Latam SW Team", type="secondary")

except Exception as e:
    st.error(f"Error: {e}")
