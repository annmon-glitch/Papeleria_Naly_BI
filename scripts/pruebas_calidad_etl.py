
import pandas as pd
from pathlib import Path
import shutil
import subprocess
import sys
import hashlib

# ==========================================
# CONFIGURACION DE RUTAS
# ==========================================

BASE = Path(__file__).resolve().parent.parent

ORIGINALES = BASE / "datos_originales"
ENTORNO = BASE / "pruebas" / "calidad_etl"

DATOS_PRUEBA = ENTORNO / "datos_originales"
SCRIPTS_PRUEBA = ENTORNO / "scripts"

for carpeta in [DATOS_PRUEBA, SCRIPTS_PRUEBA]:
    carpeta.mkdir(parents=True, exist_ok=True)

ARCHIVOS = [
    "categorias.csv",
    "productos.csv",
    "ventas.csv",
    "resumen_diario.csv"
]


def huella(ruta):
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


huellas_originales = {
    archivo: huella(ORIGINALES / archivo)
    for archivo in ARCHIVOS
}

# ==========================================
# 1. PREPARAR ENTORNO INDEPENDIENTE
# ==========================================

print("=" * 65)
print("PRUEBAS CONTROLADAS DE CALIDAD - PAPELERIA NALY")
print("=" * 65)

for archivo in ARCHIVOS:
    shutil.copy2(
        ORIGINALES / archivo,
        DATOS_PRUEBA / archivo
    )

shutil.copy2(
    BASE / "scripts" / "etl_datos.py",
    SCRIPTS_PRUEBA / "etl_datos.py"
)

print("\nEntorno de pruebas creado correctamente.")
print("Los archivos originales no seran modificados.")

ventas = pd.read_csv(
    DATOS_PRUEBA / "ventas.csv",
    dtype=str,
    keep_default_na=False,
    encoding="utf-8-sig"
)

cantidad_original = len(ventas)

# ==========================================
# 2. PREPARAR CASOS DE PRUEBA
# ==========================================

casos = []
filas_prueba = []

# Seleccionar una venta valida de referencia.

referencia = ventas.loc[
    ventas["id_producto"] == "P001"
].iloc[0].copy()


def agregar_caso(codigo, descripcion, regla, cambios):
    fila = referencia.copy()

    fila["id_venta"] = f"PRUEBA_{codigo}"
    fila["id_ticket"] = f"TICKET_{codigo}"

    for campo, valor in cambios.items():
        fila[campo] = valor

    filas_prueba.append(fila)

    casos.append({
        "prueba": codigo,
        "descripcion": descripcion,
        "id_venta": fila["id_venta"],
        "regla_esperada": regla
    })


# PC01: Identificador duplicado.

agregar_caso(
    "PC01",
    "Identificador duplicado",
    "Identificador de venta duplicado",
    {}
)

filas_prueba.append(filas_prueba[-1].copy())

# PC02: Producto inexistente.

agregar_caso(
    "PC02",
    "Producto inexistente",
    "Producto inexistente",
    {"id_producto": "P999"}
)

# PC03: Cantidad negativa.

agregar_caso(
    "PC03",
    "Cantidad negativa",
    "Cantidad no positiva o fraccionaria",
    {"cantidad": "-5"}
)

# PC04: Campo obligatorio vacio.

agregar_caso(
    "PC04",
    "Campo obligatorio vacio",
    "Campos obligatorios nulos",
    {"id_ticket": ""}
)

# PC05: Importe incorrecto.

agregar_caso(
    "PC05",
    "Importe incorrecto",
    "Importe inconsistente",
    {"importe_total": "99999"}
)

# PC06: Horario fuera de operacion.

agregar_caso(
    "PC06",
    "Horario fuera de operacion",
    "Horario fuera de operacion",
    {"hora": "23:00:00"}
)

# PC07: Precio negativo.

agregar_caso(
    "PC07",
    "Precio negativo",
    "Precio negativo",
    {"precio_unitario": "-10"}
)

# ==========================================
# 3. INSERTAR ERRORES EN LA COPIA
# ==========================================

ventas_prueba = pd.concat(
    [ventas, pd.DataFrame(filas_prueba)],
    ignore_index=True
)

ventas_prueba.to_csv(
    DATOS_PRUEBA / "ventas.csv",
    index=False,
    encoding="utf-8-sig"
)

print("\nRegistros originales:", cantidad_original)
print("Registros de prueba agregados:", len(filas_prueba))
print("Total para pruebas:", len(ventas_prueba))

# ==========================================
# 4. EJECUTAR EL ETL DE PRUEBA
# ==========================================

print("\nEjecutando ETL en entorno independiente...")

ejecucion = subprocess.run(
    [
        sys.executable,
        str(SCRIPTS_PRUEBA / "etl_datos.py")
    ],
    cwd=ENTORNO,
    capture_output=True,
    text=True,
    encoding="utf-8",
    errors="replace",
    env={
        **__import__("os").environ,
        "PYTHONIOENCODING": "utf-8"
    }
)

(ENTORNO / "ejecucion_etl.txt").write_text(
    ejecucion.stdout + "\n" + ejecucion.stderr,
    encoding="utf-8"
)

if ejecucion.returncode != 0:
    print("\nERROR DURANTE EL ETL DE PRUEBA")
    print(ejecucion.stdout)
    print(ejecucion.stderr)
    sys.exit(1)

print("ETL de prueba ejecutado correctamente.")

# ==========================================
# 5. LEER RESULTADOS
# ==========================================

rechazados = pd.read_csv(
    ENTORNO
    / "datos_procesados"
    / "rechazados"
    / "ventas_rechazados.csv",
    encoding="utf-8-sig"
)

aceptados = pd.read_csv(
    ENTORNO
    / "datos_procesados"
    / "etl"
    / "ventas_limpias.csv",
    encoding="utf-8-sig"
)

resultados = []

# ==========================================
# 6. EVALUAR CADA CASO
# ==========================================

for caso in casos:

    identificador = caso["id_venta"]

    encontrados = rechazados.loc[
        rechazados["id_venta"] == identificador
    ]

    coincidencias = encontrados[
        "motivo_rechazo"
    ].str.contains(
        caso["regla_esperada"],
        regex=False,
        na=False
    )

    cantidad_esperada = (
        2 if caso["prueba"] == "PC01" else 1
    )

    aparece_aceptado = (
        aceptados["id_venta"] == identificador
    ).any()

    aprobada = (
        len(encontrados) == cantidad_esperada
        and coincidencias.all()
        and not aparece_aceptado
    )

    motivos = " | ".join(
        encontrados["motivo_rechazo"]
        .dropna()
        .unique()
    )

    resultados.append({
        "prueba": caso["prueba"],
        "descripcion": caso["descripcion"],
        "regla_esperada": caso["regla_esperada"],
        "rechazos_esperados": cantidad_esperada,
        "rechazos_obtenidos": len(encontrados),
        "motivos_detectados": motivos,
        "resultado": (
            "APROBADA" if aprobada else "FALLIDA"
        )
    })

# ==========================================
# 7. VERIFICAR REGISTROS ORIGINALES
# ==========================================

ids_originales = set(ventas["id_venta"])
ids_aceptados = set(aceptados["id_venta"])

originales_conservados = (
    len(aceptados) == cantidad_original
    and aceptados["id_venta"].is_unique
    and ids_originales == ids_aceptados
)

archivos_intactos = all(
    huella(ORIGINALES / archivo)
    == huellas_originales[archivo]
    for archivo in ARCHIVOS
)

# ==========================================
# 8. GUARDAR REPORTE
# ==========================================

reporte = pd.DataFrame(resultados)

reporte.to_csv(
    ENTORNO / "resultados_pruebas_calidad.csv",
    index=False,
    encoding="utf-8-sig"
)

aprobadas = int(
    (reporte["resultado"] == "APROBADA").sum()
)

fallidas = len(reporte) - aprobadas

# ==========================================
# 9. MOSTRAR RESULTADOS
# ==========================================

print("\n" + "=" * 65)
print("RESULTADOS DE LAS PRUEBAS DE CALIDAD")
print("=" * 65)

print(
    reporte[
        ["prueba", "descripcion", "resultado"]
    ].to_string(index=False)
)

print("\nRESUMEN GENERAL")
print("Pruebas realizadas:", len(reporte))
print("Pruebas aprobadas:", aprobadas)
print("Pruebas fallidas:", fallidas)
print("Registros invalidos agregados:", len(filas_prueba))
print("Registros rechazados:", len(rechazados))
print("Registros validos conservados:", len(aceptados))

print(
    "Ventas originales conservadas:",
    "SI" if originales_conservados else "NO"
)

print(
    "Archivos originales intactos:",
    "SI" if archivos_intactos else "NO"
)

print("\nReporte guardado en:")
print(ENTORNO / "resultados_pruebas_calidad.csv")

exito = (
    fallidas == 0
    and originales_conservados
    and archivos_intactos
    and len(rechazados) == len(filas_prueba)
)

print("\n" + "=" * 65)

if exito:
    print("TODAS LAS PRUEBAS FINALIZARON CORRECTAMENTE")
else:
    print("SE DETECTARON PRUEBAS FALLIDAS")

print("=" * 65)

sys.exit(0 if exito else 1)

