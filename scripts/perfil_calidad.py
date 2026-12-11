
import pandas as pd
from pathlib import Path

# ==========================================
# CONFIGURACIÓN
# ==========================================

RUTA = Path(__file__).resolve().parent.parent
DATOS = RUTA / "datos_originales"

archivos = {
    "categorias": DATOS / "categorias.csv",
    "productos": DATOS / "productos.csv",
    "ventas": DATOS / "ventas.csv"
}

# ==========================================
# ANÁLISIS DE CALIDAD
# ==========================================

tablas = {}

for nombre, ruta in archivos.items():

    df = pd.read_csv(ruta)
    tablas[nombre] = df

    print("\n" + "=" * 50)
    print(f"PERFIL DE CALIDAD: {nombre.upper()}")
    print("=" * 50)

    print("Registros:", len(df))
    print("Columnas:", len(df.columns))

    print("\nTipos de datos:")
    print(df.dtypes)

    print("\nValores nulos por columna:")
    print(df.isnull().sum())

    print("\nRegistros duplicados completos:")
    print(df.duplicated().sum())

    print("\nValores únicos por columna:")
    print(df.nunique())

# ==========================================
# VALIDACIÓN DE IDENTIFICADORES
# ==========================================

categorias = tablas["categorias"]
productos = tablas["productos"]
ventas = tablas["ventas"]

print("\n" + "=" * 50)
print("VALIDACIÓN DE RELACIONES")
print("=" * 50)

# Productos con categorías inexistentes
categorias_invalidas = productos[
    ~productos["id_categoria"].isin(
        categorias["id_categoria"]
    )
]

print(
    "Productos con categoría inexistente:",
    len(categorias_invalidas)
)

# Ventas con productos inexistentes
productos_invalidos = ventas[
    ~ventas["id_producto"].isin(
        productos["id_producto"]
    )
]

print(
    "Ventas con producto inexistente:",
    len(productos_invalidos)
)

# Identificadores de venta duplicados
print(
    "ID de venta duplicados:",
    ventas["id_venta"].duplicated().sum()
)

# ==========================================
# ANÁLISIS DE FECHAS
# ==========================================

ventas["fecha"] = pd.to_datetime(
    ventas["fecha"],
    errors="coerce"
)

print("\nPeriodo de ventas:")
print("Fecha inicial:", ventas["fecha"].min())
print("Fecha final:", ventas["fecha"].max())
print("Fechas inválidas:", ventas["fecha"].isna().sum())

print("\nAnálisis terminado correctamente.")

# ==========================================
# VALIDACIONES DE CONSISTENCIA FINANCIERA
# ==========================================

print("\n" + "=" * 50)
print("CONSISTENCIA FINANCIERA")
print("=" * 50)

# Verificar importe total
error_importe = (
    ventas["importe_total"]
    - (ventas["cantidad"] * ventas["precio_unitario"]
       - ventas["descuento"])
).abs() > 0.01

print("Importes inconsistentes:", error_importe.sum())

# Verificar costo total
error_costo = (
    ventas["costo_total"]
    - (ventas["cantidad"] * ventas["costo_unitario"])
).abs() > 0.01

print("Costos inconsistentes:", error_costo.sum())

# Verificar utilidad bruta
error_utilidad = (
    ventas["utilidad_bruta"]
    - (ventas["importe_total"] - ventas["costo_total"])
).abs() > 0.01

print("Utilidades inconsistentes:", error_utilidad.sum())

# Verificar cantidades y precios
print(
    "Cantidades no positivas:",
    (ventas["cantidad"] <= 0).sum()
)

print(
    "Precios negativos:",
    (ventas["precio_unitario"] < 0).sum()
)

print("\nValidación financiera finalizada.")

