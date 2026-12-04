import json

import joblib
import pandas as pd
import streamlit as st

st.set_page_config(page_title="¿Comprará la casa?", page_icon="🏠")


# ------------------------------------------------------------
# Cargar el modelo y las opciones (se hace una sola vez)
# ------------------------------------------------------------
@st.cache_resource
def cargar():
    modelo = joblib.load("modelo.joblib")
    with open("opciones.json") as f:
        opciones = json.load(f)
    return modelo, opciones


modelo, opciones = cargar()

# nombres en español para las listas
TIPOS = {"Apartment": "Departamento", "Farmhouse": "Casa de campo", "Independent House": "Casa sola",
         "Studio": "Estudio", "Townhouse": "Casa adosada", "Villa": "Villa"}
AMUEBLADO = {"Unfurnished": "Sin amueblar", "Semi-Furnished": "Semiamueblada",
             "Fully-Furnished": "Amueblada"}


def probabilidad(datos):
    """Regresa la probabilidad de compra (0 a 1) para un cliente."""
    return modelo.predict_proba(pd.DataFrame([datos]))[0, 1]


# ------------------------------------------------------------
# Formulario
# ------------------------------------------------------------
st.title("🏠 ¿Tu cliente comprará la casa?")
st.write("Llena los datos de la propiedad y del cliente. La app calcula la probabilidad "
         "de que el cliente compre, usando un modelo entrenado con 200,000 casos.")

# país y ciudad van fuera del formulario para que la lista de ciudades cambie según el país
col1, col2 = st.columns(2)
pais = col1.selectbox("País", opciones["country"])
ciudad = col2.selectbox("Ciudad", opciones["ciudades_por_pais"][pais])

with st.form("formulario"):
    st.subheader("La propiedad")
    c1, c2 = st.columns(2)
    tipo = c1.selectbox("Tipo de propiedad", opciones["property_type"], format_func=lambda x: TIPOS.get(x, x))
    amueblado = c2.selectbox("Amueblado", opciones["furnishing_status"], format_func=lambda x: AMUEBLADO.get(x, x))
    precio = c1.number_input("Precio de venta", min_value=50000, max_value=5000000, value=1000000, step=10000)
    superficie = c2.number_input("Superficie (pies²)", min_value=400, max_value=6000, value=3000, step=50)
    anio = c1.number_input("Año de construcción", min_value=1960, max_value=2025, value=1995)
    duenos = c2.number_input("Dueños anteriores", min_value=0, max_value=6, value=2)
    habitaciones = c1.number_input("Habitaciones", min_value=1, max_value=8, value=3)
    banos = c2.number_input("Baños", min_value=1, max_value=8, value=2)
    cochera = c1.radio("¿Tiene cochera?", ["Sí", "No"], horizontal=True)
    jardin = c2.radio("¿Tiene jardín?", ["Sí", "No"], horizontal=True)
    litigio = st.radio("¿La propiedad tiene algún problema legal?", ["No", "Sí"], horizontal=True)

    st.subheader("La zona")
    c1, c2 = st.columns(2)
    delitos = c1.number_input("Delitos reportados en la zona", min_value=0, max_value=10, value=1)
    vecindario = c2.slider("Calificación del vecindario", 1, 10, 6)
    conectividad = c1.slider("Conectividad / transporte", 1, 10, 6)

    st.subheader("El cliente")
    c1, c2 = st.columns(2)
    salario = c1.number_input("Salario mensual del cliente", min_value=1000, max_value=200000, value=40000, step=1000)
    gastos = c2.number_input("Gastos mensuales del cliente", min_value=0, max_value=100000, value=10000, step=500)
    enganche = c1.number_input("Enganche que puede dar", min_value=0, max_value=5000000, value=300000, step=10000)
    plazo = c2.selectbox("Plazo del crédito (años)", [10, 15, 20, 25, 30], index=2)
    mensualidad = c1.number_input("Mensualidad del crédito (cotización del banco)", min_value=0,
                                  max_value=200000, value=5000, step=100)

    st.subheader("Después de la visita")
    satisfaccion = st.slider("¿Qué tanto le gustó la casa al cliente? (1 = nada, 10 = mucho)", 1, 10, 7)

    enviar = st.form_submit_button("Calcular probabilidad", type="primary")

# ------------------------------------------------------------
# Resultado
# ------------------------------------------------------------
if enviar:
    # el crédito y la razón mensualidad/sueldo se calculan, no se piden
    datos = {
        "country": pais, "city": ciudad, "property_type": tipo, "furnishing_status": amueblado,
        "property_size_sqft": superficie, "price": precio, "constructed_year": anio,
        "previous_owners": duenos, "rooms": habitaciones, "bathrooms": banos,
        "garage": 1 if cochera == "Sí" else 0, "garden": 1 if jardin == "Sí" else 0,
        "crime_cases_reported": delitos, "legal_cases_on_property": 1 if litigio == "Sí" else 0,
        "customer_salary": salario, "loan_amount": max(precio - enganche, 0),
        "loan_tenure_years": plazo, "monthly_expenses": gastos, "down_payment": enganche,
        "emi_to_income_ratio": round(mensualidad / salario, 2),
        "satisfaction_score": satisfaccion, "neighbourhood_rating": vecindario,
        "connectivity_score": conectividad,
    }
    p = probabilidad(datos)

    st.divider()
    st.metric("Probabilidad de compra", f"{p:.0%}")
    st.progress(float(p))
    if p >= 0.5:
        st.success("Es muy probable que este cliente compre la casa.")
    else:
        st.warning("Con estas condiciones es poco probable que compre.")
    st.caption(f"Crédito: {datos['loan_amount']:,.0f} · la mensualidad es el "
               f"{datos['emi_to_income_ratio']:.0%} de su sueldo")

    # Si no compra, pruebo cambiar UNA cosa a la vez para ver cuál lo haría comprar
    if p < 0.5:
        sugerencias = []

        for s in range(satisfaccion + 1, 11):
            if probabilidad({**datos, "satisfaction_score": s}) >= 0.5:
                sugerencias.append(f"Si su satisfacción con la casa fuera de **{s}** o más.")
                break

        if datos["legal_cases_on_property"] == 1:
            if probabilidad({**datos, "legal_cases_on_property": 0}) >= 0.5:
                sugerencias.append("Si se resolviera el **problema legal** de la propiedad.")

        for d in range(delitos - 1, -1, -1):
            if probabilidad({**datos, "crime_cases_reported": d}) >= 0.5:
                sugerencias.append(f"Si la zona tuviera **{d}** delitos reportados o menos.")
                break

        razon = datos["emi_to_income_ratio"]
        while razon > 0:
            razon = round(razon - 0.01, 2)
            if probabilidad({**datos, "emi_to_income_ratio": razon}) >= 0.5:
                sugerencias.append(f"Si la mensualidad bajara a **{razon * salario:,.0f}** o menos "
                                   f"(un plazo más largo o más enganche ayudan).")
                break

        if sugerencias:
            st.subheader("¿Qué lo haría comprar?")
            st.write("Cambiando solo una cosa, la probabilidad subiría:")
            for s in sugerencias:
                st.write("- " + s)
        else:
            st.info("Ningún cambio individual alcanza: habría que mejorar varias cosas a la vez.")

# ------------------------------------------------------------
# Información del modelo
# ------------------------------------------------------------
with st.expander("Sobre el modelo"):
    m = opciones["metricas_prueba"]
    st.write("Modelo: **Gradient Boosting**, elegido entre 3 modelos por su log-loss en validación. "
             "Datos: Global House Purchase Decision Dataset (Kaggle), dividido 70% entrenamiento, "
             "10% validación y 20% prueba.")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Exactitud", f"{m['accuracy']:.1%}")
    c2.metric("Precisión", f"{m['precision']:.1%}")
    c3.metric("Recall", f"{m['recall']:.1%}")
    c4.metric("AUC", f"{m['auc']:.3f}")
    st.caption("Resultados con los datos de prueba. El dataset es sintético, así que con clientes "
               "reales el desempeño sería menor.")
