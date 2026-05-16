import streamlit as st
import pandas as pd
import sqlite3
import tkinter as tk
from datetime import datetime


# base de datos
conn = sqlite3.connect('comercializadora.db', check_same_thread=False)
cursor = conn.cursor()

cursor.executescript('''
    CREATE TABLE IF NOT EXISTS inventario (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT UNIQUE,
        costo_compra REAL,
        precio_venta REAL,
        stock INTEGER
    );
    CREATE TABLE IF NOT EXISTS movimientos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tipo TEXT, 
        detalle TEXT,
        monto REAL,
        codigo_emple TEXT,
        fecha DATE
    );
''')
conn.commit()

st.set_page_config(page_title="Sistema de Gestion Comercial", layout="wide")
st.title("Sistema de Gestion Comercial")
st.caption("Control de inventario, ingresos y análisis operativo")

# login
if 'autenticado' not in st.session_state:
    st.session_state.autenticado = False
    st.session_state.rol = None

if not st.session_state.autenticado:
    st.title("Acceso al sistema")
    st.caption("Ingrese sus credemciales")
    usuario = st.text_input("Usuario")
    clave = st.text_input("Contraseña", type="password")

    if st.button("Ingresar"):
        if usuario == "admin" and clave == "1234":
            st.session_state.autenticado = True
            st.session_state.rol = "Analista"
            st.rerun()
        elif usuario == "colaborador" and clave == "5678":
            st.session_state.autenticado = True
            st.session_state.rol = "Colaborador"
            st.rerun()
        else:
            st.error("Credenciales incorrectas")
    
    # detiene si no se ha logueado
    st.stop()

# panel de opciones
rol = st.session_state.rol
st.sidebar.title("Casa Comercializadora")
st.sidebar.success(f"Usuario:{rol}")
st.sidebar.divider()

if st.sidebar.button("Cerrar Sesión"):
    st.session_state.autenticado = False
    st.session_state.rol = None
    st.rerun()

# interfaz colaborador
if rol == "Colaborador":

    opcion = st.sidebar.selectbox(
        "¿Qué deseas registrar?",
        ["Productos", "Ingresos por Ventas", "Gasto Operativo"]
    )

    # para los productos
    if opcion == "Productos":

        st.header("Gestión de Inventario")

        # función guardar
        def guardar_producto():

            nombre = st.session_state.nombre_prod
            costo = st.session_state.costo_prod
            precio = st.session_state.precio_prod
            stock = st.session_state.stock_prod

            if nombre:
                cursor.execute(
                    "INSERT OR REPLACE INTO inventario (nombre, costo_compra, precio_venta, stock) VALUES (?,?,?,?)",
                    (nombre, costo, precio, stock)
                )

                conn.commit()

                st.success(f"¡Registrado con éxito! '{nombre}' guardado.")

            else:
                st.error("Por favor, ingresa el nombre del producto.")

        # for ingreso de productos
        with st.form("form_inventario_nuevo", clear_on_submit=True):

            st.text_input("Nombre del Producto", key="nombre_prod")

            st.number_input(
                "Costo",
                min_value=0.0,
                step=0.1,
                key="costo_prod"
            )

            st.number_input(
                "Precio de Venta",
                min_value=0.0,
                step=0.1,
                key="precio_prod"
            )

            st.number_input(
                "Cantidad inicial en bodega",
                min_value=0,
                step=1,
                key="stock_prod"
            )

            enviado = st.form_submit_button("Guardar Producto")

            if enviado:
                guardar_producto()

        st.subheader("Productos actuales")

        
        df_inv_ver = pd.read_sql(
            "SELECT nombre, costo_compra, precio_venta, stock FROM inventario",
            conn
        )

        buscar = st.text_input("Buscar Productos")

        if buscar:
            df_inv_ver = df_inv_ver [ df_inv_ver['nombre'].str.contains(buscar, case=False)]


        st.dataframe(df_inv_ver, use_container_width=True)


        stock_bajo = df_inv_ver[df_inv_ver['stock'] < 5]

        if not stock_bajo.empty:
            st.warning("Stock de productos en estado critico")
            st.dataframe(stock_bajo) 

        total_productos = len(df_inv_ver)
        stock_total = df_inv_ver['stock'].sum()

        col1, col2 = st.columns(2)

        col1.metric("Productos registrados", total_productos)
        col2.metric("Stock total", stock_total)

        st.subheader("Stock por productos")

        chart_data = df_inv_ver.set_index('nombre')['stock']

        st.bar_chart(chart_data)


    # ingreso
    elif opcion == "Ingresos por Ventas":

        st.header("Registro de Ingresos Totales")

        st.info("Utilice este módulo para reportar el total de ventas del turno o día.")

        with st.form("form_ingreso"):

            fecha_venta = st.date_input(
                "Fecha del reporte",
                datetime.now().date()
            )

            codigo_emple = st.text_input("Código del empleado")

            descripcion = st.text_input(
                "Comentario (ej: Ventas jornada mañana)"
            )

            monto_total = st.number_input(
                "Monto Total Recaudado ($)",
                min_value=0.0
            )

            if st.form_submit_button("Cargar a Sistema"):

                cursor.execute(
                    "INSERT INTO movimientos (tipo, detalle, monto, codigo_emple, fecha) VALUES (?,?,?,?,?)",
                    ('Ingreso', descripcion, monto_total, codigo_emple, fecha_venta)
                )

                conn.commit()

                st.success(
                    f"Reporte guardado por empleado: {codigo_emple}"
                )


                
    # gastos
    elif opcion == "Gasto Operativo":

        st.header("Registro de Gastos")

        with st.form("form_gasto"):

            desc = st.text_input("Descripción (Luz, Renta, Sueldo)")

            monto = st.number_input(
                "Monto",
                min_value=0.0
            )

            if st.form_submit_button("Registrar Gasto"):

                cursor.execute(
                    "INSERT INTO movimientos (tipo, detalle, monto, fecha) VALUES (?,?,?,?)",
                    ('Gasto Operativo', desc, monto, datetime.now().date())
                )

                conn.commit()

                st.info("Gasto registrado.")

# interfaz analista o subjefes
elif rol == "Analista":
    st.header("Análisis de Vulnerabilidades y Eficiencia")
    
    df_mov = pd.read_sql("SELECT * FROM movimientos", conn)
    df_inv = pd.read_sql("SELECT * FROM inventario", conn)
    
    if not df_mov.empty:
        st.subheader("Detalle de Ingresos por Empleado")
        df_solo_ingresos = df_mov[df_mov['tipo'] == 'Ingreso'][['fecha', 'codigo_emple', 'detalle', 'monto']]
        st.dataframe(df_solo_ingresos, use_container_width=True)

        col1, col2, col3 = st.columns(3)
        ingresos = df_mov[df_mov['tipo'] == 'Ingreso']['monto'].sum()
        gastos = df_mov[df_mov['tipo'] == 'Gasto Operativo']['monto'].sum()
        col1.metric("Ingresos", f"${ingresos:,.2f}")
        col2.metric("Gastos", f"${gastos:,.2f}")
        col3.metric("Utilidad", f"${(ingresos - gastos):,.2f}")

        st.subheader("Vulnerabilidades Detectadas")

        if gastos > ingresos:
            st.error("Riesgo financiero detectado")
        else:
            st.success("flujo financiero saludable")
        
        stock_bajo = df_inv[df_inv['stock'] < 5]
        if not stock_bajo.empty:
            st.warning(f"Vulnerabilidad de Inventario: {len(stock_bajo)} productos con stock crítico.")
            st.dataframe(stock_bajo)

        vulnerables = df_inv[df_inv['precio_venta'] <= df_inv['costo_compra']]
        if not vulnerables.empty:
            st.error("Vulnerabilidad de Precios: Margen de ganancia nulo o negativo.")
            st.write(vulnerables[['nombre', 'costo_compra', 'precio_venta']])

        st.subheader("Flujo de Caja")
        chart_data = df_mov.groupby('fecha')['monto'].sum()
        st.line_chart(chart_data)
    else:
        st.info("Aún no hay movimientos registrados para analizar.")

        
