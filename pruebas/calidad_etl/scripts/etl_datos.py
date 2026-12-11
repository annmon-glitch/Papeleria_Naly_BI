
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime
import hashlib

# ==========================================
# CONFIGURACION DE RUTAS
# ==========================================

BASE = Path(__file__).resolve().parent.parent

ORIGINALES = BASE / "datos_originales"
PROCESADOS = BASE / "datos_procesados" / "etl"
RECHAZADOS = BASE / "datos_procesados" / "rechazados"
BITACORA = BASE / "datos_procesados" / "bitacora"

for carpeta in [PROCESADOS, RECHAZADOS, BITACORA]:
    carpeta.mkdir(parents=True, exist_ok=True)

archivos = [
    "categorias.csv",
    "productos.csv",
    "ventas.csv",
    "resumen_diario.csv"
]

registro_calidad = []
transformaciones = []
resumen_carga = []

# ==========================================
# FUNCIONES AUXILIARES
# ==========================================

def guardar(df, ruta):
    df.to_csv(
        ruta,
        index=False,
        encoding="utf-8-sig"
    )


def huella(ruta):
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def normalizar(df, columna, valores, fuente):
    anterior = df[columna].copy()

    cambios = (
        anterior.astype("string").fillna("<NULO>")
        != valores.astype("string").fillna("<NULO>")
    )

    for indice in df.index[cambios]:
        transformaciones.append({
            "fuente": fuente,
            "fila_origen": int(indice) + 2,
            "campo": columna,
            "valor_anterior": anterior.loc[indice],
            "valor_nuevo": valores.loc[indice]
        })

    df[columna] = valores


def regla(fuente, nombre, mascara, motivos):
    mascara = pd.Series(
        mascara, 
        index=motivos.index
    ).fillna(True).astype(bool)

    registro_calidad.append({
        "fuente": fuente,
        "regla": nombre,
        "registros_evaluados": len(mascara),
        "incumplimientos": int(mascara.sum())
    })

    motivos.loc[mascara] += nombre + "; "


def separar(df, motivos, fuente):
    validos = df.loc[motivos == ""].copy()
    rechazados = df.loc[motivos != ""].copy()

    rechazados["fila_origen"] = rechazados.index + 2
    rechazados["motivo_rechazo"] = motivos.loc[
        rechazados.index
    ]

    guardar(
        rechazados,
        RECHAZADOS / f"{fuente}_rechazados.csv"
    )

    assert len(df) == len(validos) + len(rechazados)

    resumen_carga.append({
        "fuente": fuente,
        "registros_originales": len(df),
        "registros_aceptados": len(validos),
        "registros_rechazados": len(rechazados),
        "registros_modificados": len({
            t["fila_origen"]
            for t in transformaciones
            if t["fuente"] == fuente
        })
    })

    return validos


def limpiar_texto(df, columnas, fuente):
    for columna in columnas:
        valores = (
            df[columna]
            .astype("string")
            .str.strip()
            .replace("", pd.NA)
        )

        if columna.startswith("id_"):
            valores = valores.str.upper()

        normalizar(df, columna, valores, fuente)


def limpiar_numeros(df, columnas, fuente):
    for columna in columnas:
        valores = pd.to_numeric(
            df[columna],
            errors="coerce"
        ).replace([np.inf, -np.inf], np.nan)

        normalizar(df, columna, valores, fuente)


def invalido_numerico(df, original, columna):
    return (
        original[columna].notna()
        & df[columna].isna()
    )


def no_entero(serie):
    return serie.notna() & (serie % 1 != 0)


# ==========================================
# 1. EXTRACCION
# ==========================================

print("=" * 60)
print("PROCESO ETL - PAPELERIA NALY")
print("=" * 60)

huellas_originales = {
    archivo: huella(ORIGINALES / archivo)
    for archivo in archivos
}

categorias = pd.read_csv(
    ORIGINALES / "categorias.csv",
    encoding="utf-8-sig"
)

productos = pd.read_csv(
    ORIGINALES / "productos.csv",
    encoding="utf-8-sig"
)

ventas = pd.read_csv(
    ORIGINALES / "ventas.csv",
    encoding="utf-8-sig"
)

resumen_original = pd.read_csv(
    ORIGINALES / "resumen_diario.csv",
    encoding="utf-8-sig"
)

productos_originales = productos.copy()
ventas_originales = ventas.copy()

ingresos_originales = pd.to_numeric(
    ventas["importe_total"],
    errors="coerce"
).sum()

print("\n1. EXTRACCION COMPLETADA")
print("Categorias:", len(categorias))
print("Productos y servicios:", len(productos))
print("Ventas:", len(ventas))
print("Resumen diario:", len(resumen_original))

# ==========================================
# 2. NORMALIZACION
# ==========================================

limpiar_texto(
    categorias,
    ["id_categoria", "nombre_categoria"],
    "categorias"
)

limpiar_texto(
    productos,
    [
        "id_producto",
        "id_categoria",
        "nombre_producto",
        "tipo",
        "unidad_medida"
    ],
    "productos"
)

limpiar_numeros(
    productos,
    ["precio_base", "costo_unitario"],
    "productos"
)

control = (
    productos["control_inventario"]
    .astype("string")
    .str.strip()
    .str.lower()
    .map({"true": True, "false": False})
    .astype("boolean")
)

normalizar(
    productos,
    "control_inventario",
    control,
    "productos"
)

limpiar_texto(
    ventas,
    [
        "id_venta",
        "id_ticket",
        "id_producto",
        "modalidad_impresion",
        "tamano_papel",
        "origen_dato"
    ],
    "ventas"
)

columnas_numericas = [
    "cantidad",
    "precio_unitario",
    "descuento",
    "costo_unitario",
    "importe_total",
    "costo_total",
    "utilidad_bruta",
    "hojas_consumidas",
    "costo_papel_total",
    "costo_toner_total"
]

limpiar_numeros(
    ventas,
    columnas_numericas,
    "ventas"
)

fechas = pd.to_datetime(
    ventas["fecha"],
    format="%Y-%m-%d",
    errors="coerce"
)

normalizar(
    ventas,
    "fecha",
    fechas.dt.strftime("%Y-%m-%d"),
    "ventas"
)

horas = pd.to_datetime(
    ventas["hora"],
    format="%H:%M:%S",
    errors="coerce"
)

normalizar(
    ventas,
    "hora",
    horas.dt.strftime("%H:%M:%S"),
    "ventas"
)

print("\n2. NORMALIZACION COMPLETADA")

# ==========================================
# 3. DEPURACION DE CATEGORIAS
# ==========================================

motivos = pd.Series("", index=categorias.index)

regla(
    "categorias",
    "Campos obligatorios nulos",
    categorias.isna().any(axis=1),
    motivos
)

regla(
    "categorias",
    "Identificador duplicado",
    categorias["id_categoria"].duplicated(keep=False),
    motivos
)

categorias_limpias = separar(
    categorias,
    motivos,
    "categorias"
)

# ==========================================
# 4. DEPURACION DE PRODUCTOS
# ==========================================

motivos = pd.Series("", index=productos.index)

obligatorios = [
    "id_producto",
    "id_categoria",
    "nombre_producto",
    "tipo",
    "unidad_medida",
    "precio_base",
    "control_inventario"
]

regla(
    "productos",
    "Campos obligatorios nulos",
    productos[obligatorios].isna().any(axis=1),
    motivos
)

regla(
    "productos",
    "Identificador duplicado",
    productos["id_producto"].duplicated(keep=False),
    motivos
)

regla(
    "productos",
    "Categoria inexistente",
    ~productos["id_categoria"].isin(
        categorias_limpias["id_categoria"]
    ),
    motivos
)

regla(
    "productos",
    "Precio negativo",
    productos["precio_base"] < 0,
    motivos
)

regla(
    "productos",
    "Costo negativo",
    productos["costo_unitario"].fillna(0) < 0,
    motivos
)

regla(
    "productos",
    "Costo con formato invalido",
    invalido_numerico(
        productos,
        productos_originales,
        "costo_unitario"
    ),
    motivos
)

regla(
    "productos",
    "Tipo de producto invalido",
    ~productos["tipo"].isin(["Producto", "Servicio"]),
    motivos
)

productos_limpios = separar(
    productos,
    motivos,
    "productos"
)

# ==========================================
# 5. DEPURACION DE VENTAS
# ==========================================

motivos = pd.Series("", index=ventas.index)

obligatorios = [
    "id_venta",
    "id_ticket",
    "fecha",
    "hora",
    "id_producto",
    "cantidad",
    "precio_unitario",
    "descuento",
    "importe_total",
    "modalidad_impresion",
    "tamano_papel",
    "hojas_consumidas",
    "origen_dato"
]

regla(
    "ventas",
    "Campos obligatorios nulos",
    ventas[obligatorios].isna().any(axis=1),
    motivos
)

regla(
    "ventas",
    "Identificador de venta duplicado",
    ventas["id_venta"].duplicated(keep=False),
    motivos
)

regla(
    "ventas",
    "Producto inexistente",
    ~ventas["id_producto"].isin(
        productos_limpios["id_producto"]
    ),
    motivos
)

regla(
    "ventas",
    "Cantidad no positiva o fraccionaria",
    (ventas["cantidad"] <= 0)
    | no_entero(ventas["cantidad"]),
    motivos
)

regla(
    "ventas",
    "Precio negativo",
    ventas["precio_unitario"] < 0,
    motivos
)

regla(
    "ventas",
    "Descuento invalido",
    (ventas["descuento"] < 0)
    | (
        ventas["descuento"]
        > ventas["cantidad"] * ventas["precio_unitario"]
    ),
    motivos
)

regla(
    "ventas",
    "Fecha fuera del periodo",
    ~fechas.between("2025-09-01", "2026-08-31"),
    motivos
)

regla(
    "ventas",
    "Horario fuera de operacion",
    (ventas["hora"] < "08:00:00")
|   (ventas["hora"] > "19:00:00"),
    motivos
)

regla(
    "ventas",
    "Venta registrada en domingo",
    fechas.dt.day_of_week == 6,
    motivos
)

regla(
    "ventas",
    "Consumo de papel invalido",
    (ventas["hojas_consumidas"] < 0)
    | no_entero(ventas["hojas_consumidas"]),
    motivos
)

importe_esperado = (
    ventas["cantidad"] * ventas["precio_unitario"]
    - ventas["descuento"]
).round(2)

regla(
    "ventas",
    "Importe inconsistente",
    ~np.isclose(
        ventas["importe_total"],
        importe_esperado,
        atol=0.011,
        rtol=0
    ),
    motivos
)

# Los costos desconocidos permanecen nulos.

for columna in [
    "costo_unitario",
    "costo_total",
    "costo_papel_total",
    "costo_toner_total"
]:
    regla(
        "ventas",
        f"Costo negativo: {columna}",
        ventas[columna].fillna(0) < 0,
        motivos
    )

for columna in columnas_numericas:
    regla(
        "ventas",
        f"Formato numerico invalido: {columna}",
        invalido_numerico(
            ventas,
            ventas_originales,
            columna
        ),
        motivos
    )

costo_conocido = (
    ventas["costo_unitario"].notna()
    & ventas["costo_total"].notna()
)

costo_esperado = (
    ventas["cantidad"] * ventas["costo_unitario"]
).round(2)

regla(
    "ventas",
    "Costo total inconsistente",
    costo_conocido & ~np.isclose(
        ventas["costo_total"],
        costo_esperado,
        atol=0.011,
        rtol=0
    ),
    motivos
)

regla(
    "ventas",
    "Costos completos parcialmente informados",
    ventas["costo_unitario"].isna()
    != ventas["costo_total"].isna(),
    motivos
)

utilidad_esperada = (
    ventas["importe_total"] - ventas["costo_total"]
).round(2)

regla(
    "ventas",
    "Utilidad inconsistente",
    ventas["costo_total"].notna()
    & ~np.isclose(
        ventas["utilidad_bruta"],
        utilidad_esperada,
        atol=0.011,
        rtol=0
    ),
    motivos
)

regla(
    "ventas",
    "Utilidad calculada sin costo completo",
    ventas["costo_total"].isna()
    & ventas["utilidad_bruta"].notna(),
    motivos
)

regla(
    "ventas",
    "Origen de dato incorrecto",
    ventas["origen_dato"] != "Sintetico",
    motivos
)

ventas_limpias = separar(
    ventas,
    motivos,
    "ventas"
)

ventas_limpias["cantidad"] = (
    ventas_limpias["cantidad"].astype("int64")
)

ventas_limpias["hojas_consumidas"] = (
    ventas_limpias["hojas_consumidas"].astype("int64")
)

print("\n3. DEPURACION COMPLETADA")

# ==========================================
# 6. INTEGRACION DE FUENTES
# ==========================================

catalogo_integrado = productos_limpios.merge(
    categorias_limpias,
    on="id_categoria",
    how="left",
    validate="many_to_one"
)

ventas_integradas = ventas_limpias.merge(
    catalogo_integrado[
        [
            "id_producto",
            "id_categoria",
            "nombre_producto",
            "nombre_categoria",
            "tipo",
            "unidad_medida",
            "control_inventario"
        ]
    ],
    on="id_producto",
    how="left",
    validate="many_to_one"
)

assert len(ventas_integradas) == len(ventas_limpias)

assert ventas_integradas["id_venta"].is_unique

assert ventas_integradas["nombre_producto"].notna().all()

ingresos_limpios = ventas_limpias["importe_total"].sum()
ingresos_integrados = ventas_integradas["importe_total"].sum()

assert np.isclose(
    ingresos_limpios,
    ingresos_integrados,
    atol=0.01,
    rtol=0
)

print("\n4. INTEGRACION COMPLETADA")
print("Ventas antes de unir:", len(ventas_limpias))
print("Ventas despues de unir:", len(ventas_integradas))
print("La union no multiplica los registros.")

# ==========================================
# 7. RECONSTRUCCION DEL RESUMEN DIARIO
# ==========================================

resumen_limpio = ventas_limpias.groupby(
    "fecha",
    as_index=False
).agg(
    ingresos_simulados=("importe_total", "sum"),
    numero_lineas=("id_venta", "count"),
    tickets=("id_ticket", "nunique"),
    unidades_o_paginas=("cantidad", "sum")
)

resumen_limpio["ingresos_simulados"] = (
    resumen_limpio["ingresos_simulados"].round(2)
)

comparacion_diaria = resumen_original.merge(
    resumen_limpio,
    on="fecha",
    how="outer",
    suffixes=("_original", "_etl"),
    indicator=True,
    validate="one_to_one"
)

for campo in [
    "ingresos_simulados",
    "numero_lineas",
    "tickets",
    "unidades_o_paginas"
]:
    comparacion_diaria[f"diferencia_{campo}"] = (
        comparacion_diaria[f"{campo}_etl"]
        - comparacion_diaria[f"{campo}_original"]
    ).round(2)

guardar(
    comparacion_diaria,
    BITACORA / "comparacion_resumen_diario.csv"
)

# ==========================================
# 8. GUARDAR DATOS PROCESADOS
# ==========================================

guardar(
    categorias_limpias,
    PROCESADOS / "categorias_limpias.csv"
)

guardar(
    productos_limpios,
    PROCESADOS / "productos_limpios.csv"
)

guardar(
    ventas_limpias,
    PROCESADOS / "ventas_limpias.csv"
)

guardar(
    ventas_integradas,
    PROCESADOS / "ventas_integradas.csv"
)

guardar(
    resumen_limpio,
    PROCESADOS / "resumen_diario_limpio.csv"
)

# ==========================================
# 9. BITACORA DE CALIDAD
# ==========================================

df_calidad = pd.DataFrame(registro_calidad)
df_resumen = pd.DataFrame(resumen_carga)

df_transformaciones = pd.DataFrame(
    transformaciones,
    columns=[
        "fuente",
        "fila_origen",
        "campo",
        "valor_anterior",
        "valor_nuevo"
    ]
)

guardar(
    df_calidad,
    BITACORA / "reglas_calidad.csv"
)

guardar(
    df_resumen,
    BITACORA / "resumen_carga.csv"
)

guardar(
    df_transformaciones,
    BITACORA / "transformaciones.csv"
)

# ==========================================
# 10. RECONCILIACION FINANCIERA
# ==========================================

ventas_rechazadas = ventas.loc[
    ~ventas.index.isin(ventas_limpias.index)
]

ingresos_rechazados = (
    ventas_rechazadas["importe_total"].sum()
)

diferencia = round(
    ingresos_originales
    - ingresos_limpios
    - ingresos_rechazados,
    2
)

assert abs(diferencia) <= 0.01

reconciliacion = pd.DataFrame([{
    "ingresos_originales": round(ingresos_originales, 2),
    "ingresos_aceptados": round(ingresos_limpios, 2),
    "ingresos_rechazados": round(ingresos_rechazados, 2),
    "ingresos_integrados": round(ingresos_integrados, 2),
    "diferencia_no_explicada": diferencia
}])

guardar(
    reconciliacion,
    BITACORA / "reconciliacion_financiera.csv"
)

# Verificar que los originales no fueron modificados.

for archivo in archivos:
    assert huella(
        ORIGINALES / archivo
    ) == huellas_originales[archivo]

# ==========================================
# 11. RESUMEN FINAL
# ==========================================

print("\n" + "=" * 60)
print("RESUMEN DE CARGA")
print("=" * 60)

print(df_resumen.to_string(index=False))

print("\nREGLAS DE CALIDAD EVALUADAS")
print("Total de reglas:", len(df_calidad))
print(
    "Reglas con incumplimientos:",
    int((df_calidad["incumplimientos"] > 0).sum())
)

print("\nRECONCILIACION FINANCIERA")
print(f"Ingresos originales: ${ingresos_originales:,.2f}")
print(f"Ingresos aceptados: ${ingresos_limpios:,.2f}")
print(f"Ingresos rechazados: ${ingresos_rechazados:,.2f}")
print(f"Ingresos integrados: ${ingresos_integrados:,.2f}")
print(f"Diferencia no explicada: ${diferencia:,.2f}")

print("\nLIMITACIONES CONSERVADAS")
print(
    "Ventas con costo incompleto:",
    ventas_limpias["costo_total"].isna().sum()
)

print("Los costos desconocidos permanecen nulos.")
print("Los archivos originales permanecen intactos.")

print("\nArchivos procesados:", PROCESADOS)
print("Registros rechazados:", RECHAZADOS)
print("Bitacora de calidad:", BITACORA)

print("\n" + "=" * 60)
print("PROCESO ETL FINALIZADO CORRECTAMENTE")
print("=" * 60)
