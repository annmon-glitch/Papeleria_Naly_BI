
import pandas as pd
import numpy as np
from pathlib import Path

# ==========================================
# VALIDACION DE VENTAS REALES
# PAPELERIA NALY
# ==========================================

RUTA_PROYECTO = Path(__file__).resolve().parent.parent
RUTA_DATOS = RUTA_PROYECTO / "datos_originales"

ventas = pd.read_csv(RUTA_DATOS / "ventas.csv")
productos = pd.read_csv(RUTA_DATOS / "productos.csv")

errores = []

print("=" * 55)
print("VALIDACION DE VENTAS - PAPELERIA NALY")
print("=" * 55)

# ==========================================
# 1. VALIDAR ESTRUCTURA
# ==========================================

columnas_requeridas = [
    "id_venta", "id_ticket", "fecha", "id_producto",
    "cantidad", "precio_unitario", "importe_total",
    "modalidad_impresion", "tamano_papel",
    "hojas_consumidas", "costo_papel_total"
]

faltantes = [
    c for c in columnas_requeridas
    if c not in ventas.columns
]

assert not faltantes, f"Faltan columnas: {faltantes}"

print("\n1. Estructura: CORRECTA")

# ==========================================
# 2. VALIDAR TARIFAS DE COPIADO
# ==========================================

copias = ventas[ventas["id_producto"] == "S001"].copy()

def precio_esperado(fila):

    cantidad = fila["cantidad"]
    doble = fila["modalidad_impresion"] == "Doble cara"

    if cantidad <= 10:
        return 1.00
    elif cantidad <= 50:
        return 0.50
    elif cantidad <= 100:
        return 0.35
    elif doble:
        return 0.25
    else:
        return 0.30

copias["precio_esperado"] = copias.apply(
    precio_esperado, axis=1
)

errores_tarifa = ~np.isclose(
    copias["precio_unitario"],
    copias["precio_esperado"]
)

print("\n2. TARIFAS DE COPIADO")
print("Operaciones revisadas:", len(copias))
print("Tarifas incorrectas:", errores_tarifa.sum())

assert not errores_tarifa.any(), "Hay tarifas incorrectas."

# ==========================================
# 3. VALIDAR CONSUMO DE PAPEL
# ==========================================

def hojas_esperadas(fila):

    if fila["modalidad_impresion"] == "Doble cara":
        return (fila["cantidad"] + 1) // 2

    return fila["cantidad"]

copias["hojas_esperadas"] = copias.apply(
    hojas_esperadas, axis=1
)

errores_hojas = (
    copias["hojas_consumidas"] != copias["hojas_esperadas"]
)

print("\n3. CONSUMO DE PAPEL")
print("Consumos incorrectos:", errores_hojas.sum())

assert not errores_hojas.any(), "Hay consumos incorrectos."

# ==========================================
# 4. VALIDAR COSTOS DEL PAPEL
# ==========================================

costos_papel = {
    "Carta": 720 / 5000,
    "Oficio": 110 / 500,
    "Color": 200 / 250
}

# Copias e impresiones
for tamano, costo_hoja in costos_papel.items():

    registros = copias[copias["tamano_papel"] == tamano]

    if len(registros) == 0:
        print(f"No hay operaciones de papel {tamano}.")
        continue

    esperado = (
        registros["hojas_consumidas"] * costo_hoja
    )

    correcto = np.isclose(
        registros["costo_papel_total"],
        esperado,
        atol=0.001
    )

    print(
        f"Papel {tamano}:",
        len(registros),
        "| Costos incorrectos:",
        (~correcto).sum()
    )

    assert correcto.all(), f"Costo incorrecto: {tamano}"

# Venta directa de hojas
productos_papel = {
    "P008": ("Carta", 1.00),
    "P009": ("Color", 1.00),
    "P012": ("Oficio", 1.00)
}

for id_producto, (tamano, precio) in productos_papel.items():

    registros = ventas[
        ventas["id_producto"] == id_producto
    ]

    costo_esperado = (
    registros["cantidad"] * costos_papel[tamano]
).round(2)

    assert np.allclose(
        registros["precio_unitario"], precio
    )

    assert np.allclose(
        registros["costo_papel_total"],
        costo_esperado,
        atol=0.001
    )

    print(f"Producto {id_producto}: CORRECTO")

print("\n4. COSTOS DE PAPEL: CORRECTOS")

# ==========================================
# 5. VALIDAR SERVICIOS
# ==========================================

escaneos = ventas[ventas["id_producto"] == "S002"]
recargas = ventas[ventas["id_producto"] == "S003"]

assert np.allclose(escaneos["precio_unitario"], 5.00)
assert np.allclose(recargas["precio_unitario"], 2.00)

print("\n5. SERVICIOS")
print("Escaneos revisados:", len(escaneos))
print("Recargas revisadas:", len(recargas))
print("Tarifas de servicios: CORRECTAS")

# ==========================================
# 6. VALIDAR IDENTIFICADORES
# ==========================================

ids_validos = set(productos["id_producto"])

assert ventas["id_producto"].isin(ids_validos).all()
assert ventas["id_venta"].is_unique
assert (ventas["cantidad"] > 0).all()

print("\n6. IDENTIFICADORES")
print("Productos inexistentes: 0")
print("Ventas duplicadas: 0")
print("Cantidades no positivas: 0")

# ==========================================
# 7. REGISTROS CON COSTOS PENDIENTES
# ==========================================

pendientes = ventas["costo_total"].isna().sum()

print("\n7. COSTOS PENDIENTES")
print("Registros sin costo completo:", pendientes)
print("Costo de toner por pagina: PENDIENTE")
print("No se sustituyen costos desconocidos por cero.")

# ==========================================
# 8. RESULTADO FINAL
# ==========================================

print("\n" + "=" * 55)
print("TODAS LAS VALIDACIONES FINALIZARON CORRECTAMENTE")
print("=" * 55)

print("Ventas revisadas:", len(ventas))
print("Tickets:", ventas["id_ticket"].nunique())
print("Ingresos:", f"${ventas['importe_total'].sum():,.2f}")
