
import pandas as pd
from pathlib import Path
import hashlib
import subprocess
import sys

# ==========================================
# CONFIGURACION DE RUTAS
# ==========================================

BASE = Path(__file__).resolve().parent.parent

ORIGINALES = BASE / "datos_originales"
PROCESADOS = BASE / "datos_procesados"
ETL = PROCESADOS / "etl"
SCRIPT = BASE / "scripts" / "etl_datos.py"

PRUEBAS = BASE / "pruebas" / "repetibilidad_etl"
PRUEBAS.mkdir(parents=True, exist_ok=True)

# ==========================================
# FUNCIONES AUXILIARES
# ==========================================

def huella(ruta):
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def obtener_huellas(carpeta):
    return {
        archivo.relative_to(carpeta).as_posix(): huella(archivo)
        for archivo in sorted(carpeta.rglob("*.csv"))
    }


def ejecutar_etl(numero):

    print(f"\nEjecutando carga numero {numero}...")

    resultado = subprocess.run(
        [sys.executable, str(SCRIPT)],
        cwd=BASE,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace"
    )

    ruta_log = PRUEBAS / f"ejecucion_{numero}.txt"

    ruta_log.write_text(
        resultado.stdout + "\n" + resultado.stderr,
        encoding="utf-8"
    )

    if resultado.returncode != 0:
        print(resultado.stdout)
        print(resultado.stderr)
        raise RuntimeError(
            f"Error durante la carga {numero}"
        )

    print(f"Carga {numero} completada correctamente.")


def obtener_indicadores():

    ventas = pd.read_csv(
        ETL / "ventas_limpias.csv"
    )

    integradas = pd.read_csv(
        ETL / "ventas_integradas.csv"
    )

    return {
        "registros_ventas": len(ventas),
        "registros_integrados": len(integradas),
        "ventas_unicas": ventas["id_venta"].nunique(),
        "tickets_unicos": ventas["id_ticket"].nunique(),
        "duplicados": int(
            ventas["id_venta"].duplicated().sum()
        ),
        "ingresos": round(
            ventas["importe_total"].sum(), 2
        ),
        "ingresos_integrados": round(
            integradas["importe_total"].sum(), 2
        ),
        "costos_incompletos": int(
            ventas["costo_total"].isna().sum()
        )
    }


def huellas_resultados():

    resultados = {}

    for nombre in ["etl", "rechazados", "bitacora"]:

        carpeta = PROCESADOS / nombre

        for archivo, valor in obtener_huellas(carpeta).items():
            resultados[f"{nombre}/{archivo}"] = valor

    return resultados


# ==========================================
# 1. ESTADO INICIAL
# ==========================================

print("=" * 65)
print("PRUEBA DE REPETIBILIDAD ETL - PAPELERIA NALY")
print("=" * 65)

huellas_antes = obtener_huellas(ORIGINALES)

print("\nArchivos originales identificados:", len(huellas_antes))

# ==========================================
# 2. PRIMERA EJECUCION
# ==========================================

ejecutar_etl(1)

indicadores_1 = obtener_indicadores()
archivos_1 = huellas_resultados()

# ==========================================
# 3. SEGUNDA EJECUCION
# ==========================================

ejecutar_etl(2)

indicadores_2 = obtener_indicadores()
archivos_2 = huellas_resultados()

# ==========================================
# 4. COMPARAR INDICADORES
# ==========================================

comparaciones = []

for indicador in indicadores_1:

    valor_1 = indicadores_1[indicador]
    valor_2 = indicadores_2[indicador]

    comparaciones.append({
        "indicador": indicador,
        "carga_1": valor_1,
        "carga_2": valor_2,
        "resultado": (
            "IDENTICO"
            if valor_1 == valor_2
            else "DIFERENTE"
        )
    })

df_indicadores = pd.DataFrame(comparaciones)

indicadores_identicos = (
    indicadores_1 == indicadores_2
)

# ==========================================
# 5. COMPARAR ARCHIVOS MEDIANTE SHA-256
# ==========================================

comparacion_archivos = []

todos_archivos = sorted(
    set(archivos_1) | set(archivos_2)
)

for archivo in todos_archivos:

    hash_1 = archivos_1.get(archivo)
    hash_2 = archivos_2.get(archivo)

    iguales = (
        hash_1 is not None
        and hash_2 is not None
        and hash_1 == hash_2
    )

    comparacion_archivos.append({
        "archivo": archivo,
        "sha256_carga_1": hash_1,
        "sha256_carga_2": hash_2,
        "resultado": (
            "IDENTICO" if iguales else "DIFERENTE"
        )
    })

df_archivos = pd.DataFrame(comparacion_archivos)

archivos_identicos = (
    bool(archivos_1)
    and archivos_1 == archivos_2
)

# ==========================================
# 6. VERIFICAR ARCHIVOS ORIGINALES
# ==========================================

huellas_despues = obtener_huellas(ORIGINALES)

originales_intactos = (
    bool(huellas_antes)
    and huellas_antes == huellas_despues
)

comparacion_originales = []

for archivo in sorted(
    set(huellas_antes) | set(huellas_despues)
):

    anterior = huellas_antes.get(archivo)
    posterior = huellas_despues.get(archivo)

    comparacion_originales.append({
        "archivo": archivo,
        "sha256_antes": anterior,
        "sha256_despues": posterior,
        "resultado": (
            "INTACTO"
            if anterior is not None and anterior == posterior
            else "MODIFICADO"
        )
    })

df_originales = pd.DataFrame(
    comparacion_originales
)

# ==========================================
# 7. VERIFICAR DUPLICADOS
# ==========================================

sin_duplicados = (
    indicadores_1["duplicados"] == 0
    and indicadores_2["duplicados"] == 0
)

conteos_correctos = all(
    datos["registros_ventas"]
    == datos["registros_integrados"]
    == datos["ventas_unicas"]
    for datos in [indicadores_1, indicadores_2]
)

# ==========================================
# 8. GUARDAR REPORTES
# ==========================================

df_indicadores.to_csv(
    PRUEBAS / "comparacion_indicadores.csv",
    index=False,
    encoding="utf-8-sig"
)

df_archivos.to_csv(
    PRUEBAS / "comparacion_archivos_sha256.csv",
    index=False,
    encoding="utf-8-sig"
)

df_originales.to_csv(
    PRUEBAS / "integridad_originales.csv",
    index=False,
    encoding="utf-8-sig"
)

# ==========================================
# 9. RESULTADOS FINALES
# ==========================================

print("\n" + "=" * 65)
print("COMPARACION DE INDICADORES")
print("=" * 65)

print(df_indicadores.to_string(index=False))

print("\nCOMPARACION DE ARCHIVOS")

print(
    df_archivos[
        ["archivo", "resultado"]
    ].to_string(index=False)
)

print("\n" + "=" * 65)
print("RESUMEN DE REPETIBILIDAD")
print("=" * 65)

print("Ejecuciones realizadas: 2")
print("Archivos comparados:", len(df_archivos))

print(
    "Indicadores identicos:",
    "SI" if indicadores_identicos else "NO"
)

print(
    "Archivos procesados identicos:",
    "SI" if archivos_identicos else "NO"
)

print(
    "Archivos originales intactos:",
    "SI" if originales_intactos else "NO"
)

print(
    "Sin registros duplicados:",
    "SI" if sin_duplicados else "NO"
)

print(
    "Conteos de integracion correctos:",
    "SI" if conteos_correctos else "NO"
)

exito = all([
    indicadores_identicos,
    archivos_identicos,
    originales_intactos,
    sin_duplicados,
    conteos_correctos
])

resumen = pd.DataFrame([{
    "ejecuciones": 2,
    "archivos_comparados": len(df_archivos),
    "indicadores_identicos": indicadores_identicos,
    "archivos_identicos": archivos_identicos,
    "originales_intactos": originales_intactos,
    "sin_duplicados": sin_duplicados,
    "conteos_correctos": conteos_correctos,
    "resultado": "APROBADA" if exito else "FALLIDA"
}])

resumen.to_csv(
    PRUEBAS / "resultado_repetibilidad.csv",
    index=False,
    encoding="utf-8-sig"
)

print("\nReportes guardados en:")
print(PRUEBAS)

print("\n" + "=" * 65)

if exito:
    print("PRUEBA DE REPETIBILIDAD APROBADA")
else:
    print("PRUEBA DE REPETIBILIDAD FALLIDA")

print("=" * 65)

sys.exit(0 if exito else 1)
