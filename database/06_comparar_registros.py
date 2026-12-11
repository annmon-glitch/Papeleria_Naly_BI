
import csv
import psycopg

from pathlib import Path
from decimal import Decimal
from getpass import getpass

# ==========================================
# PAPELERIA NALY - SEMANA 5
# COMPARACION DE CSV CONTRA POSTGRESQL
# ==========================================

BASE = Path(__file__).resolve().parent.parent

ARCHIVO = (
    BASE / "datos_procesados" / "etl"
    / "ventas_limpias.csv"
)

SALIDA = BASE / "pruebas" / "semana_5"
SALIDA.mkdir(parents=True, exist_ok=True)

POSICIONES = [
    1, 1800, 3600, 5400, 7200,
    9000, 10800, 12600, 14400, 16307
]

CAMPOS_NUMERICOS = {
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
}


def normalizar(campo, valor):

    if valor is None:
        return None

    texto = str(valor).strip()

    if texto.lower() in ("", "nan", "null", "none"):
        return None

    if campo in CAMPOS_NUMERICOS:
        return Decimal(texto)

    return texto


# ==========================================
# 1. LEER ARCHIVO CSV
# ==========================================

print("=" * 65)
print("VERIFICACION DE REGISTROS - PAPELERIA NALY")
print("=" * 65)

with open(
    ARCHIVO,
    encoding="utf-8-sig",
    newline=""
) as archivo:

    ventas = list(csv.DictReader(archivo))

ventas.sort(key=lambda fila: fila["id_venta"])

muestra = [
    ventas[posicion - 1]
    for posicion in POSICIONES
]

identificadores = [
    fila["id_venta"]
    for fila in muestra
]

print("\nRegistros disponibles:", len(ventas))
print("Registros seleccionados:", len(muestra))

# ==========================================
# 2. CONSULTAR POSTGRESQL
# ==========================================

password = getpass(
    "\nIntroduce la contrasena de PostgreSQL: "
)

with psycopg.connect(
    host="localhost",
    port=5432,
    dbname="papeleria_naly_bi",
    user="postgres",
    password=password
) as conexion:

    with conexion.cursor() as cursor:

        cursor.execute("""
            SELECT
                v.id_venta,
                v.id_ticket,
                f.fecha,
                h.hora,
                p.id_producto,
                v.cantidad,
                v.precio_unitario,
                v.descuento,
                v.costo_unitario,
                v.importe_total,
                v.costo_total,
                v.utilidad_bruta,
                m.modalidad_impresion,
                m.tamano_papel,
                v.hojas_consumidas,
                v.costo_papel_total,
                v.costo_toner_total,
                v.origen_dato

            FROM hechos_ventas v

            JOIN dim_fecha f
                ON v.id_fecha = f.id_fecha

            JOIN dim_producto p
                ON v.id_producto = p.id_producto

            JOIN dim_hora h
                ON v.id_hora = h.id_hora

            JOIN dim_modalidad m
                ON v.id_modalidad = m.id_modalidad

            WHERE v.id_venta = ANY(%s)

            ORDER BY v.id_venta;

        """, (identificadores,))

        columnas = [
            columna.name
            for columna in cursor.description
        ]

        registros_bd = [
            dict(zip(columnas, fila))
            for fila in cursor.fetchall()
        ]

print("\nRegistros recuperados de PostgreSQL:",
      len(registros_bd))

mapa_bd = {
    fila["id_venta"]: fila
    for fila in registros_bd
}

# ==========================================
# 3. COMPARAR CAMPOS
# ==========================================

resultados = []
detalle = []

print("\nRESULTADOS INDIVIDUALES")
print("-" * 65)

for fila_csv in muestra:

    id_venta = fila_csv["id_venta"]
    fila_bd = mapa_bd.get(id_venta)

    coincidencias = 0
    diferencias = 0

    if fila_bd is None:

        resultados.append({
            "id_venta": id_venta,
            "campos_evaluados": 0,
            "coincidencias": 0,
            "diferencias": len(columnas),
            "resultado": "REGISTRO NO ENCONTRADO"
        })

        print(id_venta, "NO ENCONTRADO")
        continue

    for campo in columnas:

        valor_csv = normalizar(
            campo,
            fila_csv[campo]
        )

        valor_bd = normalizar(
            campo,
            fila_bd[campo]
        )

        iguales = valor_csv == valor_bd

        if iguales:
            coincidencias += 1
        else:
            diferencias += 1

        detalle.append({
            "id_venta": id_venta,
            "campo": campo,
            "valor_csv": valor_csv,
            "valor_postgresql": valor_bd,
            "resultado": (
                "CORRECTO" if iguales
                else "DIFERENCIA"
            )
        })

    estado = (
        "CORRECTO" if diferencias == 0
        else "ERROR"
    )

    resultados.append({
        "id_venta": id_venta,
        "campos_evaluados": len(columnas),
        "coincidencias": coincidencias,
        "diferencias": diferencias,
        "resultado": estado
    })

    print(
        f"{id_venta} | "
        f"Coincidencias: {coincidencias:2} | "
        f"Diferencias: {diferencias:2} | "
        f"{estado}"
    )

# ==========================================
# 4. GUARDAR RESULTADOS
# ==========================================

archivo_resultados = (
    SALIDA / "comparacion_diez_registros.csv"
)

with open(
    archivo_resultados,
    "w",
    encoding="utf-8-sig",
    newline=""
) as archivo:

    escritor = csv.DictWriter(
        archivo,
        fieldnames=[
            "id_venta",
            "campos_evaluados",
            "coincidencias",
            "diferencias",
            "resultado"
        ]
    )

    escritor.writeheader()
    escritor.writerows(resultados)


archivo_detalle = (
    SALIDA / "detalle_comparacion_campos.csv"
)

with open(
    archivo_detalle,
    "w",
    encoding="utf-8-sig",
    newline=""
) as archivo:

    escritor = csv.DictWriter(
        archivo,
        fieldnames=[
            "id_venta",
            "campo",
            "valor_csv",
            "valor_postgresql",
            "resultado"
        ]
    )

    escritor.writeheader()
    escritor.writerows(detalle)

# ==========================================
# 5. RESUMEN FINAL
# ==========================================

correctos = sum(
    fila["resultado"] == "CORRECTO"
    for fila in resultados
)

errores = len(resultados) - correctos

total_campos = sum(
    fila["campos_evaluados"]
    for fila in resultados
)

total_coincidencias = sum(
    fila["coincidencias"]
    for fila in resultados
)

total_diferencias = sum(
    fila["diferencias"]
    for fila in resultados
)

print("\n" + "=" * 65)
print("RESUMEN DE LA VERIFICACION")
print("=" * 65)

print("Registros evaluados:", len(resultados))
print("Registros correctos:", correctos)
print("Registros con errores:", errores)
print("Campos evaluados:", total_campos)
print("Campos coincidentes:", total_coincidencias)
print("Diferencias:", total_diferencias)

print("\nArchivos generados:")
print(archivo_resultados)
print(archivo_detalle)

if correctos == 10 and total_diferencias == 0:
    print("\nVERIFICACION COMPLETADA EXITOSAMENTE")
else:
    print("\nSE DETECTARON DIFERENCIAS")
    raise SystemExit(1)
