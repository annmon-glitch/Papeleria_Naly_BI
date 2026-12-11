
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

# ==========================================
# CONFIGURACION DEL PROYECTO
# ==========================================

RUTA_PROYECTO = Path(__file__).resolve().parent.parent

RUTA_DATOS = RUTA_PROYECTO / "datos_originales"

RUTA_RESULTADOS = (
    RUTA_PROYECTO /
    "datos_procesados" /
    "analisis_exploratorio"
)

RUTA_EVIDENCIAS = (
    RUTA_PROYECTO /
    "evidencias" /
    "semana_2"
)

RUTA_RESULTADOS.mkdir(parents=True, exist_ok=True)
RUTA_EVIDENCIAS.mkdir(parents=True, exist_ok=True)

# ==========================================
# CARGA DE DATOS
# ==========================================

ventas = pd.read_csv(
    RUTA_DATOS / "ventas.csv"
)

productos = pd.read_csv(
    RUTA_DATOS / "productos.csv"
)

categorias = pd.read_csv(
    RUTA_DATOS / "categorias.csv"
)

ventas["fecha"] = pd.to_datetime(
    ventas["fecha"],
    errors="coerce"
)

# Incorporar nombres de productos y categorías
datos = ventas.merge(
    productos,
    on="id_producto",
    how="left"
)

datos = datos.merge(
    categorias,
    on="id_categoria",
    how="left"
)

# Separar productos y servicios
ventas_productos = datos[
    datos["tipo"] == "Producto"
].copy()

ventas_servicios = datos[
    datos["tipo"] == "Servicio"
].copy()

print("=" * 55)
print("ANALISIS EXPLORATORIO DE DATOS")
print("PAPELERIA NALY")
print("=" * 55)

print("\nDatos cargados correctamente.")
print("Registros de ventas:", len(ventas))
print("Productos:", len(ventas_productos))
print("Servicios:", len(ventas_servicios))

# ==========================================
# 1. PRODUCTOS MAS VENDIDOS
# ==========================================

productos_vendidos = (
    ventas_productos
    .groupby(
        ["id_producto", "nombre_producto"],
        as_index=False
    )
    .agg(
        unidades_vendidas=("cantidad", "sum"),
        ingresos=("importe_total", "sum"),
        operaciones=("id_venta", "count")
    )
    .sort_values(
        "unidades_vendidas",
        ascending=False
    )
)

productos_vendidos.to_csv(
    RUTA_RESULTADOS / "productos_mas_vendidos.csv",
    index=False,
    encoding="utf-8-sig"
)

print("\n1. PRODUCTOS MAS VENDIDOS")
print(productos_vendidos.head(10).to_string(index=False))

# ==========================================
# 2. SERVICIOS MAS SOLICITADOS
# ==========================================

servicios_solicitados = (
    ventas_servicios
    .groupby(
        ["id_producto", "nombre_producto"],
        as_index=False
    )
    .agg(
        operaciones=("id_venta", "count"),
        unidades_o_paginas=("cantidad", "sum"),
        ingresos=("importe_total", "sum")
    )
    .sort_values(
        "operaciones",
        ascending=False
    )
)

servicios_solicitados.to_csv(
    RUTA_RESULTADOS / "servicios_mas_solicitados.csv",
    index=False,
    encoding="utf-8-sig"
)

print("\n2. SERVICIOS MAS SOLICITADOS")
print(servicios_solicitados.to_string(index=False))

# ==========================================
# 3. INGRESOS MENSUALES
# ==========================================

datos["mes"] = datos["fecha"].dt.to_period("M").astype(str)

ingresos_mensuales = (
    datos.groupby("mes", as_index=False)
    .agg(
        ingresos=("importe_total", "sum"),
        operaciones=("id_venta", "count")
    )
    .sort_values("mes")
)

ingresos_mensuales.to_csv(
    RUTA_RESULTADOS / "ingresos_mensuales.csv",
    index=False,
    encoding="utf-8-sig"
)

print("\n3. INGRESOS MENSUALES")
print(ingresos_mensuales.to_string(index=False))

# ==========================================
# 4. INGRESOS POR CATEGORIA
# ==========================================

ingresos_categoria = (
    datos.groupby(
        ["id_categoria", "nombre_categoria"],
        as_index=False
    )
    .agg(
        ingresos=("importe_total", "sum"),
        operaciones=("id_venta", "count"),
        unidades=("cantidad", "sum")
    )
    .sort_values(
        "ingresos",
        ascending=False
    )
)

ingresos_categoria.to_csv(
    RUTA_RESULTADOS / "ingresos_por_categoria.csv",
    index=False,
    encoding="utf-8-sig"
)

print("\n4. INGRESOS POR CATEGORIA")
print(ingresos_categoria.to_string(index=False))

# ==========================================
# 5. RESUMEN GENERAL
# ==========================================

resumen = pd.DataFrame({
    "indicador": [
        "Registros de venta",
        "Tickets",
        "Ingresos simulados",
        "Productos vendidos",
        "Operaciones de servicios",
        "Periodo inicial",
        "Periodo final"
    ],
    "valor": [
        len(ventas),
        ventas["id_ticket"].nunique(),
        round(ventas["importe_total"].sum(), 2),
        len(ventas_productos),
        len(ventas_servicios),
        str(ventas["fecha"].min().date()),
        str(ventas["fecha"].max().date())
    ]
})

resumen.to_csv(
    RUTA_RESULTADOS / "resumen_general.csv",
    index=False,
    encoding="utf-8-sig"
)

# ==========================================
# 6. GRAFICA DE PRODUCTOS MAS VENDIDOS
# ==========================================

top_productos = productos_vendidos.head(10).sort_values(
    "unidades_vendidas"
)

plt.figure(figsize=(11, 6))

plt.barh(
    top_productos["nombre_producto"],
    top_productos["unidades_vendidas"]
)

plt.title("Top 10 de productos mas vendidos")
plt.xlabel("Unidades vendidas")
plt.ylabel("Producto")
plt.tight_layout()

plt.savefig(
    RUTA_EVIDENCIAS / "06_productos_mas_vendidos.png",
    dpi=200
)

plt.close()

# ==========================================
# 7. GRAFICA DE SERVICIOS SOLICITADOS
# ==========================================

top_servicios = servicios_solicitados.sort_values(
    "operaciones"
)

plt.figure(figsize=(11, 6))

plt.barh(
    top_servicios["nombre_producto"],
    top_servicios["operaciones"]
)

plt.title("Servicios mas solicitados")
plt.xlabel("Numero de operaciones")
plt.ylabel("Servicio")
plt.tight_layout()

plt.savefig(
    RUTA_EVIDENCIAS / "07_servicios_mas_solicitados.png",
    dpi=200
)

plt.close()

# ==========================================
# 8. GRAFICA DE INGRESOS MENSUALES
# ==========================================

plt.figure(figsize=(12, 6))

plt.plot(
    ingresos_mensuales["mes"],
    ingresos_mensuales["ingresos"],
    marker="o"
)

plt.title("Comportamiento mensual de ingresos simulados")
plt.xlabel("Mes")
plt.ylabel("Ingresos (MXN)")
plt.xticks(rotation=45)
plt.tight_layout()

plt.savefig(
    RUTA_EVIDENCIAS / "08_ingresos_mensuales.png",
    dpi=200
)

plt.close()

# ==========================================
# 9. GRAFICA DE INGRESOS POR CATEGORIA
# ==========================================

categorias_grafica = ingresos_categoria.sort_values(
    "ingresos"
)

plt.figure(figsize=(11, 6))

plt.barh(
    categorias_grafica["nombre_categoria"],
    categorias_grafica["ingresos"]
)

plt.title("Ingresos simulados por categoria")
plt.xlabel("Ingresos (MXN)")
plt.ylabel("Categoria")
plt.tight_layout()

plt.savefig(
    RUTA_EVIDENCIAS / "09_ingresos_por_categoria.png",
    dpi=200
)

plt.close()

# ==========================================
# 10. RESULTADO FINAL
# ==========================================

print("\n" + "=" * 55)
print("ANALISIS EXPLORATORIO FINALIZADO")
print("=" * 55)

print("\nIngresos totales simulados: $",
      f"{ventas['importe_total'].sum():,.2f}")

print("Producto mas vendido:",
      productos_vendidos.iloc[0]["nombre_producto"])

print("Servicio mas solicitado:",
      servicios_solicitados.iloc[0]["nombre_producto"])

print("Mes con mayores ingresos:",
      ingresos_mensuales.loc[
          ingresos_mensuales["ingresos"].idxmax(),
          "mes"
      ])

print("\nTablas guardadas en:")
print(RUTA_RESULTADOS)

print("\nGraficas guardadas en:")
print(RUTA_EVIDENCIAS)

print("\nTodos los resultados fueron generados correctamente.")
