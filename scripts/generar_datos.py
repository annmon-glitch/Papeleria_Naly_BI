import pandas as pd
import numpy as np
from pathlib import Path
from datetime import timedelta

# ============================================================
# PAPELERIA NALY - GENERADOR DE DATOS SINTETICOS
# Los registros generados son simulados, no ventas historicas reales.
# ============================================================

SEMILLA = 42
rng = np.random.default_rng(SEMILLA)
FECHA_INICIO = "2025-09-01"
FECHA_FIN = "2026-08-31"
CLIENTES_COPIADO = 16
CLIENTES_PAPELERIA = 20

# Referencias de ingresos reportadas por la propietaria.
INGRESO_DIARIO_CLASES = 1200.00
INGRESO_DIARIO_VACACIONES = 600.00
INVERSION_TRIMESTRAL_PAPEL_REFERENCIA = 5000.00
INVERSION_MENSUAL_ARTICULOS = 1500.00

# Costos de papel confirmados.
COSTO_CAJA_CARTA = 720.00       # 10 paquetes de 500 hojas
PAQUETES_CAJA_CARTA = 10
HOJAS_PAQUETE_CARTA = 500
COSTO_HOJA_CARTA = COSTO_CAJA_CARTA / (PAQUETES_CAJA_CARTA * HOJAS_PAQUETE_CARTA)

COSTO_PAQUETE_OFICIO = 110.00   # 500 hojas
HOJAS_PAQUETE_OFICIO = 500
COSTO_HOJA_OFICIO = COSTO_PAQUETE_OFICIO / HOJAS_PAQUETE_OFICIO

COSTO_PAQUETE_COLOR = 200.00    # 250 hojas
HOJAS_PAQUETE_COLOR = 250
COSTO_HOJA_COLOR = COSTO_PAQUETE_COLOR / HOJAS_PAQUETE_COLOR

# El rendimiento del toner por pagina no se conoce.
COSTO_TONER_NEGRO = 1200.00
DURACION_TONER_MIN_MESES = 1
DURACION_TONER_MAX_MESES = 2

RUTA_PROYECTO = Path(__file__).resolve().parent.parent
RUTA_DATOS = RUTA_PROYECTO / "datos_originales"
RUTA_DATOS.mkdir(parents=True, exist_ok=True)

# ------------------------------
# CATALOGO DE CATEGORIAS
# ------------------------------
categorias = pd.DataFrame([
    ["CAT01", "Escritura"],
    ["CAT02", "Útiles escolares"],
    ["CAT03", "Papel"],
    ["CAT04", "Centro de copiado"],
    ["CAT05", "Servicios adicionales"],
    ["CAT06", "Archivo y organización"],
], columns=["id_categoria", "nombre_categoria"])

categorias.to_csv(RUTA_DATOS / "categorias.csv", index=False, encoding="utf-8-sig")

# ------------------------------
# CATALOGO DE PRODUCTOS Y SERVICIOS
# ------------------------------
productos = pd.DataFrame([
    ["P001", "CAT01", "Lápiz", "Producto", "Pieza", 5.00, 2.00, True],
    ["P002", "CAT01", "Lapicero", "Producto", "Pieza", 10.00, 5.00, True],
    ["P003", "CAT01", "Marcador", "Producto", "Pieza", 15.00, 8.00, True],
    ["P004", "CAT02", "Tijeras", "Producto", "Pieza", 30.00, 18.00, True],
    ["P005", "CAT02", "Pegamento", "Producto", "Pieza", 15.00, 8.00, True],
    ["P006", "CAT02", "Goma", "Producto", "Pieza", 3.00, 1.50, True],
    ["P007", "CAT02", "Sacapuntas", "Producto", "Pieza", 5.00, 2.50, True],
    ["P008", "CAT03", "Hoja blanca carta", "Producto", "Hoja", 1.00, COSTO_HOJA_CARTA, True],
    ["P009", "CAT03", "Hoja de color", "Producto", "Hoja", 1.00, COSTO_HOJA_COLOR, True],
    ["P010", "CAT06", "Carpeta", "Producto", "Pieza", 15.00, 8.00, True],
    ["P011", "CAT06", "Portafolio de plástico", "Producto", "Pieza", 45.00, 25.00, True],
    ["P012", "CAT03", "Hoja blanca oficio", "Producto", "Hoja", 1.00, COSTO_HOJA_OFICIO, True],
    ["S001", "CAT04", "Copias e impresiones blanco y negro", "Servicio", "Página", 1.00, np.nan, False],
    ["S002", "CAT04", "Escaneo", "Servicio", "Página", 5.00, np.nan, False],
    ["S003", "CAT05", "Recarga telefónica (comisión)", "Servicio", "Operación", 2.00, 0.00, False],
], columns=["id_producto", "id_categoria", "nombre_producto", "tipo", "unidad_medida",
            "precio_base", "costo_unitario", "control_inventario"])

productos.to_csv(RUTA_DATOS / "productos.csv", index=False, encoding="utf-8-sig")

# ------------------------------
# REGLAS DE NEGOCIO
# ------------------------------
def calcular_precio_copiado(cantidad, doble_cara=False):
    if cantidad <= 0:
        raise ValueError("La cantidad debe ser mayor a cero.")
    if cantidad <= 10:
        return 1.00
    if cantidad <= 50:
        return 0.50
    if cantidad <= 100:
        return 0.35
    if doble_cara:
        return 0.25
    return 0.30


def calcular_hojas_consumidas(cantidad, doble_cara=False):
    if cantidad <= 0:
        raise ValueError("La cantidad debe ser mayor a cero.")
    return (cantidad + 1) // 2 if doble_cara else cantidad


# Pruebas de tarifas y consumo de papel.
assert calcular_precio_copiado(1) == 1.00
assert calcular_precio_copiado(10) == 1.00
assert calcular_precio_copiado(11) == 0.50
assert calcular_precio_copiado(50) == 0.50
assert calcular_precio_copiado(51) == 0.35
assert calcular_precio_copiado(100) == 0.35
assert calcular_precio_copiado(101) == 0.30
assert calcular_precio_copiado(101, True) == 0.25
assert calcular_hojas_consumidas(100) == 100
assert calcular_hojas_consumidas(100, True) == 50
assert calcular_hojas_consumidas(101, True) == 51

# ------------------------------
# CALENDARIO Y ESTACIONALIDAD
# ------------------------------
# Factores heredados de la primera simulacion. Son supuestos provisionales,
# no un calendario escolar confirmado por la propietaria.
FACTORES_DEMANDA = {
    1: 1.15, 2: 1.00, 3: 1.00, 4: 0.75,
    5: 1.00, 6: 1.00, 7: 0.65, 8: 1.60,
    9: 1.50, 10: 1.10, 11: 1.00, 12: 0.70,
}
fechas = pd.date_range(FECHA_INICIO, FECHA_FIN, freq="D")
dias_laborales = [fecha for fecha in fechas if fecha.weekday() != 6]

# ------------------------------
# CONFIGURACION DE LA SIMULACION
# ------------------------------
IDS_PRODUCTOS = productos.loc[productos["tipo"] == "Producto", "id_producto"].tolist()
PESOS_PRODUCTOS = np.array([
    0.15, 0.15, 0.07, 0.04, 0.08, 0.10,
    0.08, 0.15, 0.08, 0.06, 0.04, 0.08
], dtype=float)
PROB_PRODUCTOS = PESOS_PRODUCTOS / PESOS_PRODUCTOS.sum()

# Un solo servicio para copias e impresiones B/N.
IDS_SERVICIOS = ["S001", "S002", "S003"]
PESOS_SERVICIOS = np.array([0.75, 0.15, 0.10], dtype=float)
PROB_SERVICIOS = PESOS_SERVICIOS / PESOS_SERVICIOS.sum()

assert len(IDS_PRODUCTOS) == len(PROB_PRODUCTOS)
assert len(IDS_SERVICIOS) == len(PROB_SERVICIOS)
assert np.isclose(PROB_PRODUCTOS.sum(), 1.0)
assert np.isclose(PROB_SERVICIOS.sum(), 1.0)

catalogo = productos.set_index("id_producto").to_dict("index")
ventas = []
contador_ticket = 1
contador_venta = 1

# ------------------------------
# FUNCIONES DE SIMULACION
# ------------------------------
def generar_horario(fecha):
    segundos = int(rng.integers(0, 11 * 3600 + 1))
    return fecha + timedelta(hours=8, seconds=segundos)


def generar_cantidad_producto(id_producto):
    if id_producto in ["P008", "P009", "P012"]:
        return int(rng.integers(1, 21))
    return int(rng.choice([1, 2, 3, 4, 5], p=[0.60, 0.25, 0.08, 0.05, 0.02]))


def generar_cantidad_servicio(id_producto):
    if id_producto == "S003":  # Recarga: una operacion
        return 1
    if id_producto == "S002":  # Escaneo
        return int(rng.integers(1, 6))

    # S001: copias e impresiones. Se generan pedidos de distintos volumenes.
    rango = rng.choice([0, 1, 2, 3], p=[0.30, 0.30, 0.25, 0.15])
    limites = [(1, 10), (11, 50), (51, 100), (101, 200)]
    minimo, maximo = limites[rango]
    return int(rng.integers(minimo, maximo + 1))


def registrar_venta(id_ticket, fecha_hora, id_producto, cantidad,
                    doble_cara=False, tamano_papel=None):
    """Registra una linea. Los costos desconocidos se guardan como NaN."""
    global contador_venta

    if cantidad <= 0:
        raise ValueError("La cantidad debe ser mayor a cero.")

    producto = catalogo[id_producto]
    precio = float(producto["precio_base"])
    costo_catalogo = producto["costo_unitario"]

    hojas_consumidas = 0
    costo_papel_total = np.nan
    costo_toner_total = np.nan
    costo_total = np.nan
    utilidad_bruta = np.nan
    costo_unitario = np.nan
    modalidad = "No aplica"
    tamano_registro = "No aplica"

    if id_producto == "S001":
        # Copias e impresiones B/N comparten un solo servicio y tarifas.
        if tamano_papel not in ["Carta", "Oficio"]:
            raise ValueError("El servicio S001 requiere tamaño Carta u Oficio.")
        precio = calcular_precio_copiado(cantidad, doble_cara)
        hojas_consumidas = calcular_hojas_consumidas(cantidad, doble_cara)
        costo_hoja = COSTO_HOJA_CARTA if tamano_papel == "Carta" else COSTO_HOJA_OFICIO
        costo_papel_total = round(hojas_consumidas * costo_hoja, 4)
        # El rendimiento del toner por pagina no fue informado.
        # No se inventa costo por pagina ni utilidad total.
        costo_toner_total = np.nan
        modalidad = "Doble cara" if doble_cara else "Una cara"
        tamano_registro = tamano_papel

    elif id_producto in ["P008", "P009", "P012"]:
        hojas_consumidas = cantidad
        costo_unitario = float(costo_catalogo)
        costo_total = round(cantidad * costo_unitario, 2)
        costo_papel_total = costo_total
        utilidad_bruta = round(cantidad * precio - costo_total, 2)
        tamano_registro = {"P008": "Carta", "P009": "Color", "P012": "Oficio"}[id_producto]

    elif id_producto == "S002":
        # Precio de escaneo conocido; costo directo no informado.
        precio = 5.00

    elif id_producto == "S003":
        # Los $2 representan la comision que gana la papeleria por recarga.
        precio = 2.00
        costo_total = 0.00
        costo_unitario = 0.00
        utilidad_bruta = round(cantidad * precio, 2)

    else:
        if pd.notna(costo_catalogo):
            costo_unitario = float(costo_catalogo)
            costo_total = round(cantidad * costo_unitario, 2)
            utilidad_bruta = round(cantidad * precio - costo_total, 2)

    importe_total = round(cantidad * precio, 2)

    ventas.append({
        "id_venta": f"V{contador_venta:07d}",
        "id_ticket": id_ticket,
        "fecha": fecha_hora.strftime("%Y-%m-%d"),
        "hora": fecha_hora.strftime("%H:%M:%S"),
        "id_producto": id_producto,
        "cantidad": cantidad,
        "precio_unitario": round(precio, 2),
        "descuento": 0.00,
        "costo_unitario": costo_unitario,
        "importe_total": importe_total,
        "costo_total": costo_total,
        "utilidad_bruta": utilidad_bruta,
        "modalidad_impresion": modalidad,
        "tamano_papel": tamano_registro,
        "hojas_consumidas": hojas_consumidas,
        "costo_papel_total": costo_papel_total,
        "costo_toner_total": costo_toner_total,
        "origen_dato": "Sintetico",
    })
    contador_venta += 1

# ------------------------------
# GENERACION DE VENTAS DIARIAS
# ------------------------------
for fecha in dias_laborales:
    factor = FACTORES_DEMANDA[fecha.month]
    clientes_papeleria = int(rng.poisson(CLIENTES_PAPELERIA * factor))
    clientes_copiado = int(rng.poisson(CLIENTES_COPIADO * factor))

    # Ventas de articulos de papeleria.
    for _ in range(clientes_papeleria):
        id_ticket = f"T{contador_ticket:06d}"
        fecha_hora = generar_horario(fecha)
        numero_productos = int(rng.choice([1, 2, 3, 4], p=[0.50, 0.30, 0.15, 0.05]))
        seleccion = rng.choice(IDS_PRODUCTOS, size=numero_productos,
                               replace=False, p=PROB_PRODUCTOS)
        for id_producto in seleccion:
            cantidad = generar_cantidad_producto(id_producto)
            registrar_venta(id_ticket, fecha_hora, id_producto, cantidad)
        contador_ticket += 1

    # Copias e impresiones, escaneos y recargas.
    for _ in range(clientes_copiado):
        id_ticket = f"T{contador_ticket:06d}"
        fecha_hora = generar_horario(fecha)
        id_producto = rng.choice(IDS_SERVICIOS, p=PROB_SERVICIOS)
        cantidad = generar_cantidad_servicio(id_producto)
        doble_cara = False
        tamano_papel = None

        if id_producto == "S001":
            # La proporcion Carta/Oficio no fue confirmada: seleccion equiprobable provisional.
            tamano_papel = rng.choice(["Carta", "Oficio"])
            if cantidad > 100:
                doble_cara = bool(rng.choice([True, False], p=[0.30, 0.70]))

        registrar_venta(id_ticket, fecha_hora, id_producto, cantidad,
                        doble_cara, tamano_papel)
        contador_ticket += 1

# ------------------------------
# EXPORTACION DE ARCHIVOS
# ------------------------------
df_ventas = pd.DataFrame(ventas)
df_ventas = df_ventas.sort_values(["fecha", "hora", "id_venta"]).reset_index(drop=True)
df_ventas.to_csv(RUTA_DATOS / "ventas.csv", index=False, encoding="utf-8-sig")

resumen_diario = (
    df_ventas.groupby("fecha", as_index=False)
    .agg(ingresos_simulados=("importe_total", "sum"),
         numero_lineas=("id_venta", "count"),
         tickets=("id_ticket", "nunique"),
         unidades_o_paginas=("cantidad", "sum"))
)
resumen_diario.to_csv(RUTA_DATOS / "resumen_diario.csv", index=False, encoding="utf-8-sig")

# ------------------------------
# VALIDACIONES Y RESUMEN FINAL
# ------------------------------
assert df_ventas["id_venta"].is_unique
assert df_ventas["id_producto"].isin(productos["id_producto"]).all()
assert (df_ventas["cantidad"] > 0).all()
assert (df_ventas["precio_unitario"] >= 0).all()
assert np.allclose(df_ventas["importe_total"], df_ventas["cantidad"] * df_ventas["precio_unitario"])

registros_costo_incompleto = int(df_ventas["costo_total"].isna().sum())
ingresos_totales = float(df_ventas["importe_total"].sum())
costos_conocidos = float(df_ventas["costo_total"].sum(skipna=True))
utilidad_parcial = float(df_ventas["utilidad_bruta"].sum(skipna=True))

print("\n" + "=" * 55)
print("GENERACION DE DATOS FINALIZADA")
print("=" * 55)
print("categorias.csv, productos.csv, ventas.csv y resumen_diario.csv generados.")
print(f"Categorias: {len(categorias)}")
print(f"Productos y servicios: {len(productos)}")
print(f"Registros de venta: {len(df_ventas)}")
print(f"Tickets: {df_ventas['id_ticket'].nunique()}")
print(f"Ingresos simulados: ${ingresos_totales:,.2f}")
print(f"Costos conocidos parciales: ${costos_conocidos:,.2f}")
print(f"Registros con costo incompleto: {registros_costo_incompleto}")
print(f"Utilidad de registros con costo conocido (parcial): ${utilidad_parcial:,.2f}")
print(f"Promedio diario simulado: ${resumen_diario['ingresos_simulados'].mean():,.2f}")
print(f"Referencias reportadas: ${INGRESO_DIARIO_VACACIONES:,.2f} vacaciones / ${INGRESO_DIARIO_CLASES:,.2f} clases")
print("Los ingresos simulados no se fuerzan a coincidir con las referencias reportadas.")
print("Los costos desconocidos se conservan como nulos, no como cero.")
print("\nPrimeros 10 registros:")
print(df_ventas.head(10).to_string(index=False))
