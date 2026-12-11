
import csv
import psycopg
from pathlib import Path
from datetime import date, time, timedelta
from decimal import Decimal
from getpass import getpass

# ==========================================
# PROYECTO INTEGRADOR BI - PAPELERIA NALY
# SEMANA 5: CARGA DEL MODELO DIMENSIONAL
# ==========================================

BASE = Path(__file__).resolve().parent.parent
DATOS = BASE / "datos_procesados" / "etl"

HOST = "localhost"
PUERTO = 5432
BASE_DATOS = "papeleria_naly_bi"
USUARIO = "postgres"

FECHA_INICIO = date(2025, 9, 1)
FECHA_FIN = date(2026, 8, 31)

MESES = [
    "Enero", "Febrero", "Marzo", "Abril",
    "Mayo", "Junio", "Julio", "Agosto",
    "Septiembre", "Octubre", "Noviembre",
    "Diciembre"
]

DIAS = [
    "Lunes", "Martes", "Miercoles",
    "Jueves", "Viernes", "Sabado", "Domingo"
]

# ==========================================
# FUNCIONES AUXILIARES
# ==========================================

def leer_csv(nombre):
    with open(
        DATOS / nombre,
        encoding="utf-8-sig",
        newline=""
    ) as archivo:
        return list(csv.DictReader(archivo))


def numero(valor):
    if valor is None or str(valor).strip() == "":
        return None

    return Decimal(str(valor))


def entero(valor):
    return int(Decimal(str(valor)))


def booleano(valor):
    texto = str(valor).strip().lower()

    if texto in ("true", "1"):
        return True

    if texto in ("false", "0"):
        return False

    raise ValueError(f"Booleano invalido: {valor}")


def clave_fecha(fecha):
    return int(fecha.strftime("%Y%m%d"))


def clave_hora(hora):
    return int(hora.strftime("%H%M%S"))


def temporada(mes):
    # Clasificacion estimada basada en el
    # contexto del negocio, no en inventarios reales.

    if mes in (8, 9, 10, 11, 2, 7):
        return "Mayor demanda"

    return "Demanda normal"


def franja_horaria(hora):
    if hora.hour < 12:
        return "Manana"

    if hora.hour < 17:
        return "Tarde"

    return "Cierre"


# ==========================================
# 1. LEER DATOS PROCESADOS
# ==========================================

print("=" * 65)
print("CARGA DIMENSIONAL - PAPELERIA NALY")
print("=" * 65)

categorias = leer_csv("categorias_limpias.csv")
productos = leer_csv("productos_limpios.csv")
ventas = leer_csv("ventas_limpias.csv")

catalogo_categorias = {
    fila["id_categoria"]: fila["nombre_categoria"]
    for fila in categorias
}

ingresos_csv = sum(
    numero(fila["importe_total"])
    for fila in ventas
)

costos_incompletos_csv = sum(
    numero(fila["costo_total"]) is None
    for fila in ventas
)

print("\n1. ARCHIVOS PROCESADOS LEIDOS")
print("Categorias:", len(categorias))
print("Productos y servicios:", len(productos))
print("Lineas de venta:", len(ventas))
print(f"Ingresos simulados: ${ingresos_csv:,.2f}")

# ==========================================
# 2. CONEXION CON POSTGRESQL
# ==========================================

print("\n2. CONEXION CON POSTGRESQL")

password = getpass(
    "Introduce la contrasena de PostgreSQL: "
)

try:

    with psycopg.connect(
        host=HOST,
        port=PUERTO,
        dbname=BASE_DATOS,
        user=USUARIO,
        password=password
    ) as conexion:

        with conexion.cursor() as cursor:

            print("Conexion establecida correctamente.")

            # ==================================
            # 3. PREPARAR RECARGA COMPLETA
            # ==================================

            cursor.execute("""
                TRUNCATE TABLE
                    hechos_ventas,
                    dim_fecha,
                    dim_producto,
                    dim_hora,
                    dim_modalidad
                RESTART IDENTITY;
            """)

            print("\n3. TABLAS PREPARADAS PARA LA CARGA")

            # ==================================
            # 4. DIMENSION FECHA
            # ==================================

            registros_fecha = []
            fecha_actual = FECHA_INICIO

            while fecha_actual <= FECHA_FIN:

                mes = fecha_actual.month

                registros_fecha.append((
                    clave_fecha(fecha_actual),
                    fecha_actual,
                    fecha_actual.year,
                    1 if mes <= 6 else 2,
                    ((mes - 1) // 3) + 1,
                    mes,
                    MESES[mes - 1],
                    fecha_actual.day,
                    fecha_actual.isoweekday(),
                    DIAS[fecha_actual.weekday()],
                    temporada(mes),
                    fecha_actual.weekday() != 6
                ))

                fecha_actual += timedelta(days=1)

            cursor.executemany("""
                INSERT INTO dim_fecha (
                    id_fecha,
                    fecha,
                    anio,
                    semestre,
                    trimestre,
                    mes,
                    nombre_mes,
                    dia,
                    dia_semana,
                    nombre_dia,
                    temporada,
                    es_dia_operativo
                )
                VALUES (
                    %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, %s
                );
            """, registros_fecha)

            print("\n4. DIMENSION FECHA CARGADA")
            print("Registros:", len(registros_fecha))

            # ==================================
            # 5. DIMENSION PRODUCTO
            # ==================================

            registros_producto = []

            for fila in productos:

                registros_producto.append((
                    fila["id_producto"],
                    fila["nombre_producto"],
                    fila["id_categoria"],
                    catalogo_categorias[
                        fila["id_categoria"]
                    ],
                    fila["tipo"],
                    fila["unidad_medida"],
                    numero(fila["precio_base"]),
                    numero(fila["costo_unitario"]),
                    booleano(
                        fila["control_inventario"]
                    )
                ))

            cursor.executemany("""
                INSERT INTO dim_producto (
                    id_producto,
                    nombre_producto,
                    id_categoria,
                    nombre_categoria,
                    tipo,
                    unidad_medida,
                    precio_base,
                    costo_unitario,
                    control_inventario
                )
                VALUES (
                    %s, %s, %s, %s, %s,
                    %s, %s, %s, %s
                );
            """, registros_producto)

            print("\n5. DIMENSION PRODUCTO CARGADA")
            print("Registros:", len(registros_producto))

            # ==================================
            # 6. DIMENSION HORA
            # ==================================

            horas = sorted({
                time.fromisoformat(fila["hora"])
                for fila in ventas
            })

            registros_hora = []

            for hora in horas:

                registros_hora.append((
                    clave_hora(hora),
                    hora,
                    hora.hour,
                    hora.minute,
                    hora.second,
                    franja_horaria(hora)
                ))

            cursor.executemany("""
                INSERT INTO dim_hora (
                    id_hora,
                    hora,
                    hora_del_dia,
                    minuto,
                    segundo,
                    franja_horaria
                )
                VALUES (%s, %s, %s, %s, %s, %s);
            """, registros_hora)

            print("\n6. DIMENSION HORA CARGADA")
            print("Registros:", len(registros_hora))

            # ==================================
            # 7. DIMENSION MODALIDAD
            # ==================================

            modalidades = sorted({
                (
                    fila["modalidad_impresion"],
                    fila["tamano_papel"]
                )
                for fila in ventas
            })

            mapa_modalidades = {}

            for modalidad, papel in modalidades:

                cursor.execute("""
                    INSERT INTO dim_modalidad (
                        modalidad_impresion,
                        tamano_papel
                    )
                    VALUES (%s, %s)
                    RETURNING id_modalidad;
                """, (modalidad, papel))

                id_modalidad = cursor.fetchone()[0]

                mapa_modalidades[
                    (modalidad, papel)
                ] = id_modalidad

            print("\n7. DIMENSION MODALIDAD CARGADA")
            print("Registros:", len(modalidades))

            # ==================================
            # 8. TABLA DE HECHOS
            # ==================================

            registros_ventas = []

            for fila in ventas:

                fecha = date.fromisoformat(
                    fila["fecha"]
                )

                hora = time.fromisoformat(
                    fila["hora"]
                )

                id_modalidad = mapa_modalidades[(
                    fila["modalidad_impresion"],
                    fila["tamano_papel"]
                )]

                registros_ventas.append((
                    fila["id_venta"],
                    fila["id_ticket"],
                    clave_fecha(fecha),
                    fila["id_producto"],
                    clave_hora(hora),
                    id_modalidad,
                    entero(fila["cantidad"]),
                    numero(fila["precio_unitario"]),
                    numero(fila["descuento"]),
                    numero(fila["costo_unitario"]),
                    numero(fila["importe_total"]),
                    numero(fila["costo_total"]),
                    numero(fila["utilidad_bruta"]),
                    entero(fila["hojas_consumidas"]),
                    numero(fila["costo_papel_total"]),
                    numero(fila["costo_toner_total"]),
                    fila["origen_dato"]
                ))

            cursor.executemany("""
                INSERT INTO hechos_ventas (
                    id_venta,
                    id_ticket,
                    id_fecha,
                    id_producto,
                    id_hora,
                    id_modalidad,
                    cantidad,
                    precio_unitario,
                    descuento,
                    costo_unitario,
                    importe_total,
                    costo_total,
                    utilidad_bruta,
                    hojas_consumidas,
                    costo_papel_total,
                    costo_toner_total,
                    origen_dato
                )
                VALUES (
                    %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s
                );
            """, registros_ventas)

            print("\n8. TABLA DE HECHOS CARGADA")
            print("Registros:", len(registros_ventas))

            # ==================================
            # 9. VALIDACION DE LA CARGA
            # ==================================

            cursor.execute("""
                SELECT
                    COUNT(*),
                    COUNT(DISTINCT id_venta),
                    COUNT(DISTINCT id_ticket),
                    COALESCE(SUM(importe_total), 0),
                    COUNT(*) FILTER (
                        WHERE costo_total IS NULL
                    )
                FROM hechos_ventas;
            """)

            (
                total_ventas,
                ventas_unicas,
                tickets,
                ingresos_bd,
                costos_incompletos
            ) = cursor.fetchone()

            if total_ventas != len(ventas):
                raise ValueError(
                    "Diferencia en cantidad de ventas"
                )

            if total_ventas != ventas_unicas:
                raise ValueError(
                    "Se detectaron ventas duplicadas"
                )

            if ingresos_bd != ingresos_csv:
                raise ValueError(
                    "Diferencia en ingresos"
                )

            if costos_incompletos != costos_incompletos_csv:
                raise ValueError(
                    "Diferencia en costos incompletos"
                )

            cursor.execute("""
                SELECT COUNT(*)
                FROM hechos_ventas v
                JOIN dim_fecha f
                    ON v.id_fecha = f.id_fecha
                JOIN dim_producto p
                    ON v.id_producto = p.id_producto
                JOIN dim_hora h
                    ON v.id_hora = h.id_hora
                JOIN dim_modalidad m
                    ON v.id_modalidad = m.id_modalidad;
            """)

            total_integrado = cursor.fetchone()[0]

            if total_integrado != total_ventas:
                raise ValueError(
                    "Error en las relaciones dimensionales"
                )

            print("\n9. VALIDACION COMPLETADA")
            print("Ventas cargadas:", total_ventas)
            print("Ventas unicas:", ventas_unicas)
            print("Tickets simulados:", tickets)
            print("Registros integrados:", total_integrado)
            print("Duplicados:", total_ventas - ventas_unicas)
            print(f"Ingresos CSV: ${ingresos_csv:,.2f}")
            print(f"Ingresos PostgreSQL: ${ingresos_bd:,.2f}")
            print(
                f"Diferencia: "
                f"${ingresos_csv - ingresos_bd:,.2f}"
            )
            print(
                "Costos incompletos:",
                costos_incompletos
            )

            # ==================================
            # 10. CONFIRMAR TRANSACCION
            # ==================================

            conexion.commit()

            print("\nTransaccion confirmada.")

    print("\n" + "=" * 65)
    print("CARGA DIMENSIONAL FINALIZADA CORRECTAMENTE")
    print("=" * 65)

except Exception as error:

    print("\n" + "=" * 65)
    print("ERROR DURANTE LA CARGA")
    print("=" * 65)
    print(error)
    print("La transaccion no confirmada fue revertida.")

    raise SystemExit(1)
