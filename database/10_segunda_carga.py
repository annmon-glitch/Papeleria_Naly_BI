
from pathlib import Path
from decimal import Decimal, ROUND_HALF_UP
from getpass import getpass
import csv
import psycopg

BASE_PRUEBAS = "papeleria_naly_bi_pruebas"
RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "pruebas" / "semana_10"
SALIDA.mkdir(parents=True, exist_ok=True)

D = Decimal

# Producto, cantidad, precio, modalidad, hojas consumidas
LOTE = [
    ("P001", 5, D("5"), 5, 0),
    ("P002", 3, D("10"), 5, 0),
    ("P003", 2, D("15"), 5, 0),
    ("P004", 2, D("30"), 5, 0),
    ("P005", 4, D("15"), 5, 0),
    ("P008", 100, D("1"), 3, 100),
    ("P012", 50, D("1"), 6, 50),
    ("P011", 2, D("45"), 5, 0),
    ("S001", 40, D("0.50"), 7, 40),
    ("S001", 120, D("0.25"), 2, 60),
]

def redondear(valor):
    return valor.quantize(
        D("0.01"), rounding=ROUND_HALF_UP
    )

def indicadores(cur):
    cur.execute("""
        SELECT
            COUNT(*),
            COUNT(DISTINCT id_ticket),
            COALESCE(SUM(importe_total), 0),
            COUNT(*) - COUNT(DISTINCT id_venta)
        FROM hechos_ventas
    """)
    return cur.fetchone()

def preparar_lote(cur):
    cur.execute("""
        SELECT id_fecha
        FROM dim_fecha
        WHERE fecha = '2026-08-31'
          AND es_dia_operativo = TRUE
    """)
    fecha = cur.fetchone()

    if fecha is None:
        raise RuntimeError("Fecha de prueba no disponible.")

    cur.execute("""
        SELECT id_hora
        FROM dim_hora
        WHERE hora >= '10:00:00'
          AND hora < '11:00:00'
        ORDER BY hora
        LIMIT 1
    """)
    hora = cur.fetchone()

    if hora is None:
        raise RuntimeError("Hora de prueba no disponible.")

    registros = []

    for i, item in enumerate(LOTE, start=1):
        producto, cantidad, precio, modalidad, hojas = item

        cur.execute("""
            SELECT costo_unitario
            FROM dim_producto
            WHERE id_producto = %s
        """, (producto,))

        resultado = cur.fetchone()

        if resultado is None:
            raise RuntimeError(f"Producto inexistente: {producto}")

        costo_unitario = resultado[0]
        importe = redondear(cantidad * precio)

        costo_total = (
            redondear(cantidad * costo_unitario)
            if costo_unitario is not None
            else None
        )

        utilidad = (
            importe - costo_total
            if costo_total is not None
            else None
        )

        costo_papel = None

        if modalidad in (1, 3, 7):
            costo_papel = hojas * D("0.144")
        elif modalidad in (2, 6, 8):
            costo_papel = hojas * D("0.220")

        registros.append((
            f"S10V{i:03d}",
            f"S10T{i:03d}",
            fecha[0],
            producto,
            hora[0],
            modalidad,
            cantidad,
            precio,
            D("0"),
            costo_unitario,
            importe,
            costo_total,
            utilidad,
            hojas,
            costo_papel,
            None,
            "Sintetico"
        ))

    return registros

COLUMNAS = """
    id_venta, id_ticket, id_fecha, id_producto,
    id_hora, id_modalidad, cantidad, precio_unitario,
    descuento, costo_unitario, importe_total,
    costo_total, utilidad_bruta, hojas_consumidas,
    costo_papel_total, costo_toner_total, origen_dato
"""

def cargar_lote(cur, registros):
    insertados = 0

    for registro in registros:
        cur.execute(f"""
            INSERT INTO hechos_ventas ({COLUMNAS})
            VALUES (
                %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s
            )
            ON CONFLICT (id_venta) DO NOTHING
            RETURNING id_venta
        """, registro)

        if cur.fetchone() is not None:
            insertados += 1

        # Verificar que el registro existente sea idéntico.
        cur.execute(f"""
            SELECT {COLUMNAS}
            FROM hechos_ventas
            WHERE id_venta = %s
        """, (registro[0],))

        if cur.fetchone() != registro:
            raise RuntimeError(
                f"Conflicto de contenido: {registro[0]}"
            )

    return insertados

def mostrar(etapa, datos):
    print(f"\n--- {etapa} ---")
    print(f"Registros: {datos[0]}")
    print(f"Tickets: {datos[1]}")
    print(f"Ingresos: ${datos[2]:,.2f}")
    print(f"Duplicados: {datos[3]}")

def main():
    print("=" * 55)
    print("PAPELERIA NALY - SEMANA 10")
    print("PRUEBA DE CARGA INCREMENTAL")
    print("=" * 55)

    password = getpass("Contrasena de PostgreSQL: ")

    with psycopg.connect(
        host="localhost",
        port=5432,
        dbname=BASE_PRUEBAS,
        user="postgres",
        password=password
    ) as conn:

        with conn.cursor() as cur:
            cur.execute("SELECT current_database()")

            if cur.fetchone()[0] != BASE_PRUEBAS:
                raise RuntimeError("Base de datos incorrecta.")

            cur.execute("""
                LOCK TABLE hechos_ventas
                IN SHARE ROW EXCLUSIVE MODE
            """)

            antes = indicadores(cur)
            mostrar("ESTADO INICIAL", antes)

            registros = preparar_lote(cur)
            incremento = sum(r[10] for r in registros)

            print(f"\nVentas del lote: {len(registros)}")
            print(f"Incremento esperado: ${incremento:,.2f}")

            esperado_inicial = (
                16307, 11503, D("276631.35"), 0
            )

            esperado_final = (
                16317, 11513, D("277126.35"), 0
            )

            if antes not in (esperado_inicial, esperado_final):
                raise RuntimeError(
                    "La base no coincide con el estado esperado."
                )

            nuevos = cargar_lote(cur, registros)
            despues = indicadores(cur)
            mostrar("SEGUNDA CARGA", despues)
            print(f"Registros insertados: {nuevos}")

            esperados_nuevos = (
                10 if antes == esperado_inicial else 0
            )

            if (
                despues != esperado_final
                or nuevos != esperados_nuevos
            ):
                raise RuntimeError(
                    "Fallo en la validacion de la carga."
                )

            repetidos = cargar_lote(cur, registros)
            final = indicadores(cur)
            mostrar("REPETICION DEL LOTE", final)
            print(f"Registros insertados: {repetidos}")

            if repetidos != 0 or final != despues:
                raise RuntimeError(
                    "Fallo en la prueba de idempotencia."
                )

    # La transaccion se confirma al salir sin errores.
    archivo = SALIDA / "resultado_segunda_carga.csv"

    with archivo.open(
        "w", newline="", encoding="utf-8-sig"
    ) as f:
        writer = csv.writer(f)
        writer.writerow([
            "etapa", "registros", "tickets",
            "ingresos", "duplicados", "insertados"
        ])
        writer.writerow(["Inicial", *antes, 0])
        writer.writerow(["Segunda carga", *despues, nuevos])
        writer.writerow(["Repeticion", *final, repetidos])

    with (SALIDA / "lote_controlado.csv").open(
        "w", newline="", encoding="utf-8-sig"
    ) as f:
        writer = csv.writer(f)
        writer.writerow([
            c.strip() for c in COLUMNAS.split(",")
        ])
        writer.writerows(registros)

    print("\nRESULTADO: PRUEBAS APROBADAS")
    print("Transaccion confirmada.")
    print("No se generaron duplicados.")
    print(f"Evidencias CSV: {SALIDA}")

if __name__ == "__main__":
    main()
