
from pathlib import Path
from getpass import getpass
from decimal import Decimal
from datetime import date
import csv

import psycopg

HOST = "localhost"
PUERTO = 5432
BASE_DATOS = "papeleria_naly_3fn_pruebas"
USUARIO = "postgres"

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "pruebas" / "semana_10" / "3fn"

FECHA = date(2026, 8, 31)

# Producto, cantidad, precio, modalidad, costo de papel
LOTE = [
    ("P001", 5, "5.00", 5, None),
    ("P002", 3, "10.00", 5, None),
    ("P003", 2, "15.00", 5, None),
    ("P004", 2, "30.00", 5, None),
    ("P005", 4, "15.00", 5, None),
    ("P008", 100, "1.00", 3, None),
    ("P012", 50, "1.00", 6, None),
    ("P011", 2, "45.00", 5, None),
    ("S001", 40, "0.50", 7, 1),
    ("S001", 120, "0.25", 2, 2)
]

INICIAL = (16307, 11503, Decimal("276631.35"), 0)
FINAL = (16317, 11513, Decimal("277126.35"), 0)


def indicadores(cursor):
    cursor.execute("""
        SELECT
            COUNT(*),
            COUNT(DISTINCT id_ticket),
            SUM(importe_total),
            COUNT(*) - COUNT(DISTINCT id_venta)
        FROM public.hechos_ventas;
    """)
    return cursor.fetchone()


def mostrar(titulo, datos):
    print(f"\n{titulo}")
    print("-" * 45)
    print(f"Registros: {datos[0]}")
    print(f"Tickets: {datos[1]}")
    print(f"Ingresos: ${datos[2]:,.2f}")
    print(f"Duplicados: {datos[3]}")


def cargar(cursor, hora):
    tickets_insertados = 0
    ventas_insertadas = 0

    for numero, registro in enumerate(LOTE, start=1):

        producto, cantidad, precio, modalidad, papel = registro

        id_ticket = f"S10T{numero:03d}"
        id_venta = f"S10V{numero:03d}"

        precio = Decimal(precio)

        cursor.execute("""
            SELECT costo_unitario
            FROM public.productos
            WHERE id_producto = %s;
        """, (producto,))

        resultado = cursor.fetchone()

        if resultado is None:
            raise RuntimeError(
                f"Producto inexistente: {producto}"
            )

        costo = resultado[0]

        # No inventar costos desconocidos del copiado.
        if producto == "S001":
            costo = None

        # Insertar encabezado del ticket.
        cursor.execute("""
            INSERT INTO public.tickets (
                id_ticket, fecha, hora
            )
            VALUES (%s, %s, %s)
            ON CONFLICT (id_ticket) DO NOTHING;
        """, (id_ticket, FECHA, hora))

        tickets_insertados += cursor.rowcount

        cursor.execute("""
            SELECT id_ticket, fecha, hora
            FROM public.tickets
            WHERE id_ticket = %s;
        """, (id_ticket,))

        if cursor.fetchone() != (id_ticket, FECHA, hora):
            raise RuntimeError(
                f"Conflicto en ticket: {id_ticket}"
            )

        valores = (
            id_venta,
            id_ticket,
            producto,
            modalidad,
            cantidad,
            precio,
            Decimal("0.00"),
            costo,
            None,
            "Sintetico",
            papel
        )

        # Insertar detalle de venta normalizado.
        cursor.execute("""
            INSERT INTO public.detalle_venta (
                id_venta,
                id_ticket,
                id_producto,
                id_modalidad,
                cantidad,
                precio_unitario,
                descuento,
                costo_unitario,
                costo_toner_total,
                origen_dato,
                id_costo_papel
            )
            VALUES (
                %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s, %s
            )
            ON CONFLICT (id_venta) DO NOTHING;
        """, valores)

        ventas_insertadas += cursor.rowcount

        # Verificar que un registro existente sea idéntico.
        cursor.execute("""
            SELECT
                id_venta,
                id_ticket,
                id_producto,
                id_modalidad,
                cantidad,
                precio_unitario,
                descuento,
                costo_unitario,
                costo_toner_total,
                origen_dato,
                id_costo_papel
            FROM public.detalle_venta
            WHERE id_venta = %s;
        """, (id_venta,))

        if cursor.fetchone() != valores:
            raise RuntimeError(
                f"Conflicto en venta: {id_venta}"
            )

    return tickets_insertados, ventas_insertadas


def main():

    password = getpass("Contraseña de PostgreSQL: ")

    with psycopg.connect(
        host=HOST,
        port=PUERTO,
        dbname=BASE_DATOS,
        user=USUARIO,
        password=password
    ) as conexion:

        with conexion.cursor() as cursor:

            # Protección de la base principal.
            cursor.execute("SELECT current_database();")

            if cursor.fetchone()[0] != BASE_DATOS:
                raise RuntimeError(
                    "Base de datos incorrecta. Carga cancelada."
                )

            cursor.execute("""
                LOCK TABLE public.tickets,
                           public.detalle_venta
                IN SHARE ROW EXCLUSIVE MODE;
            """)

            # Reutilizar una hora existente.
            cursor.execute("""
                SELECT hora
                FROM public.tickets
                WHERE hora >= TIME '10:00:00'
                  AND hora < TIME '11:00:00'
                ORDER BY hora
                LIMIT 1;
            """)

            resultado = cursor.fetchone()

            if resultado is None:
                raise RuntimeError("No se encontró una hora válida.")

            hora = resultado[0]

            antes = indicadores(cursor)
            mostrar("ESTADO INICIAL", antes)

            if antes not in (INICIAL, FINAL):
                raise RuntimeError(
                    "El estado inicial no coincide con lo esperado."
                )

            primera = cargar(cursor, hora)
            despues = indicadores(cursor)

            mostrar("PRIMERA CARGA", despues)

            print(f"Tickets insertados: {primera[0]}")
            print(f"Ventas insertadas: {primera[1]}")

            if despues != FINAL:
                raise RuntimeError(
                    "Los indicadores finales no coinciden."
                )

            esperado = (10, 10) if antes == INICIAL else (0, 0)

            if primera != esperado:
                raise RuntimeError(
                    "Cantidad inesperada de registros insertados."
                )

            # Repetición del mismo lote.
            segunda = cargar(cursor, hora)
            repeticion = indicadores(cursor)

            mostrar("REPETICIÓN DEL LOTE", repeticion)

            print(f"Tickets insertados: {segunda[0]}")
            print(f"Ventas insertadas: {segunda[1]}")

            if segunda != (0, 0) or repeticion != FINAL:
                raise RuntimeError(
                    "La prueba de idempotencia falló."
                )

            # Validar consumo e ingresos del lote.
            cursor.execute("""
                SELECT
                    COUNT(*),
                    SUM(importe_total),
                    SUM(hojas_consumidas)
                FROM public.hechos_ventas
                WHERE id_venta = ANY(%s);
            """, (
                [f"S10V{i:03d}" for i in range(1, 11)],
            ))

            lote_validado = cursor.fetchone()

            if lote_validado != (
                10, Decimal("495.00"), 250
            ):
                raise RuntimeError(
                    f"Lote inconsistente: {lote_validado}"
                )

            print("\nVALIDACIÓN DEL LOTE")
            print(f"Ventas: {lote_validado[0]}")
            print(f"Ingresos: ${lote_validado[1]:,.2f}")
            print(f"Hojas consumidas: {lote_validado[2]}")

        conexion.commit()

    SALIDA.mkdir(parents=True, exist_ok=True)

    archivo = SALIDA / "resultado_segunda_carga_3fn.csv"

    # No sobrescribir evidencias de ejecuciones anteriores.
    if archivo.exists():
        from datetime import datetime

        marca = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        archivo = SALIDA / f"resultado_3fn_{marca}.csv"

    with archivo.open(
        "w", newline="", encoding="utf-8-sig"
    ) as f:

        escritor = csv.writer(f)

        escritor.writerow([
            "etapa",
            "registros",
            "tickets",
            "ingresos",
            "duplicados",
            "tickets_insertados",
            "ventas_insertadas"
        ])

        escritor.writerow(["Inicial", *antes, 0, 0])
        escritor.writerow(["Primera carga", *despues, *primera])
        escritor.writerow(["Repeticion", *repeticion, *segunda])

    print("\n" + "=" * 55)
    print("PRUEBA DE CARGA INCREMENTAL APROBADA")
    print("IDEMPOTENCIA APROBADA")
    print("TRANSACCIÓN CONFIRMADA")
    print("=" * 55)
    print(f"Evidencia generada:\n{archivo}")


if __name__ == "__main__":
    main()