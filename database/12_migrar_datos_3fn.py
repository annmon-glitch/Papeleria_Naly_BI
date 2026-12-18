import psycopg
from getpass import getpass
from decimal import Decimal

HOST = "localhost"
PUERTO = 5432
USUARIO = "postgres"

ORIGEN = "papeleria_naly_bi"
DESTINO = "papeleria_naly_3fn"

password = getpass("Contrasena de PostgreSQL: ")


def conectar(base):
    return psycopg.connect(
        host=HOST,
        port=PUERTO,
        dbname=base,
        user=USUARIO,
        password=password
    )


def consultar(conexion, sql):
    with conexion.cursor() as cursor:
        cursor.execute(sql)
        return cursor.fetchall()


try:

    print("=" * 60)
    print("MIGRACION DE DATOS - PAPELERIA NALY - 3FN")
    print("=" * 60)

    with conectar(ORIGEN) as origen, conectar(DESTINO) as destino:

        origen.execute(
            "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"
        )

        if consultar(origen, "SELECT current_database()")[0][0] != ORIGEN:
            raise ValueError("Base de origen incorrecta")

        if consultar(destino, "SELECT current_database()")[0][0] != DESTINO:
            raise ValueError("Base de destino incorrecta")

        print("\n1. CONEXIONES VERIFICADAS")

        # Evitar sobrescribir una carga existente.
        tablas = [
            "categorias",
            "productos",
            "tickets",
            "modalidades",
            "detalle_venta"
        ]

        for tabla in tablas:
            total = consultar(
                destino,
                f"SELECT COUNT(*) FROM {tabla}"
            )[0][0]

            if total != 0:
                raise ValueError(
                    f"La tabla {tabla} no esta vacia"
                )

        # Verificar dependencias funcionales.
        inconsistencias = consultar(origen, """
            SELECT id_ticket
            FROM hechos_ventas
            GROUP BY id_ticket
            HAVING COUNT(DISTINCT id_fecha) > 1
                OR COUNT(DISTINCT id_hora) > 1;
        """)

        if inconsistencias:
            raise ValueError("Tickets inconsistentes")

        # Extraer categorias.
        categorias = consultar(origen, """
            SELECT DISTINCT
                id_categoria,
                nombre_categoria
            FROM dim_producto
            ORDER BY id_categoria;
        """)

        # Extraer productos.
        productos = consultar(origen, """
            SELECT
                id_producto,
                id_categoria,
                nombre_producto,
                tipo,
                unidad_medida,
                precio_base,
                costo_unitario,
                control_inventario
            FROM dim_producto
            ORDER BY id_producto;
        """)

        # Extraer tickets sin repetir fecha y hora.
        tickets = consultar(origen, """
            SELECT DISTINCT
                v.id_ticket,
                f.fecha,
                h.hora
            FROM hechos_ventas v
            JOIN dim_fecha f
                ON v.id_fecha = f.id_fecha
            JOIN dim_hora h
                ON v.id_hora = h.id_hora
            ORDER BY v.id_ticket;
        """)

        # Conservar identificadores de modalidades.
        modalidades = consultar(origen, """
            SELECT
                id_modalidad,
                modalidad_impresion,
                tamano_papel
            FROM dim_modalidad
            ORDER BY id_modalidad;
        """)

        # Extraer detalles sin atributos financieros derivados.
        detalles = consultar(origen, """
            SELECT
                id_venta,
                id_ticket,
                id_producto,
                id_modalidad,
                cantidad,
                precio_unitario,
                descuento,
                costo_unitario,
                hojas_consumidas,
                costo_papel_total,
                costo_toner_total,
                origen_dato
            FROM hechos_ventas
            ORDER BY id_venta;
        """)

        print("\n2. EXTRACCION COMPLETADA")

        with destino.cursor() as cursor:

            cursor.executemany("""
                INSERT INTO categorias (
                    id_categoria,
                    nombre_categoria
                )
                VALUES (%s, %s);
            """, categorias)

            print("Categorias:", len(categorias))

            cursor.executemany("""
                INSERT INTO productos (
                    id_producto,
                    id_categoria,
                    nombre_producto,
                    tipo,
                    unidad_medida,
                    precio_base,
                    costo_unitario,
                    control_inventario
                )
                VALUES (
                    %s, %s, %s, %s,
                    %s, %s, %s, %s
                );
            """, productos)

            print("Productos:", len(productos))

            cursor.executemany("""
                INSERT INTO tickets (
                    id_ticket,
                    fecha,
                    hora
                )
                VALUES (%s, %s, %s);
            """, tickets)

            print("Tickets:", len(tickets))

            cursor.executemany("""
                INSERT INTO modalidades (
                    id_modalidad,
                    modalidad_impresion,
                    tamano_papel
                )
                VALUES (%s, %s, %s);
            """, modalidades)

            cursor.execute("""
                SELECT setval(
                    pg_get_serial_sequence(
                        'modalidades',
                        'id_modalidad'
                    ),
                    (SELECT MAX(id_modalidad)
                     FROM modalidades),
                    true
                );
            """)

            print("Modalidades:", len(modalidades))

            cursor.executemany("""
                INSERT INTO detalle_venta (
                    id_venta,
                    id_ticket,
                    id_producto,
                    id_modalidad,
                    cantidad,
                    precio_unitario,
                    descuento,
                    costo_unitario,
                    hojas_consumidas,
                    costo_papel_total,
                    costo_toner_total,
                    origen_dato
                )
                VALUES (
                    %s, %s, %s, %s,
                    %s, %s, %s, %s,
                    %s, %s, %s, %s
                );
            """, detalles)

            print("Detalles de venta:", len(detalles))

        print("\n3. CARGA COMPLETADA")

        # Comparar registros originales y normalizados.
        original = consultar(origen, """
            SELECT
                v.id_venta,
                v.id_ticket,
                f.fecha,
                h.hora,
                v.id_producto,
                v.id_modalidad,
                v.cantidad,
                v.precio_unitario,
                v.descuento,
                v.costo_unitario,
                v.importe_total,
                v.costo_total,
                v.utilidad_bruta,
                v.hojas_consumidas,
                v.costo_papel_total,
                v.costo_toner_total,
                v.origen_dato
            FROM hechos_ventas v
            JOIN dim_fecha f
                ON v.id_fecha = f.id_fecha
            JOIN dim_hora h
                ON v.id_hora = h.id_hora
            ORDER BY v.id_venta;
        """)

        normalizado = consultar(destino, """
            SELECT
                d.id_venta,
                d.id_ticket,
                t.fecha,
                t.hora,
                d.id_producto,
                d.id_modalidad,
                d.cantidad,
                d.precio_unitario,
                d.descuento,
                d.costo_unitario,

                ROUND(
                    d.cantidad * d.precio_unitario
                    - d.descuento, 2
                ),

                ROUND(
                    d.cantidad * d.costo_unitario, 2
                ),

                ROUND(
                    d.cantidad * d.precio_unitario
                    - d.descuento, 2
                ) - ROUND(
                    d.cantidad * d.costo_unitario, 2
                ),

                d.hojas_consumidas,
                d.costo_papel_total,
                d.costo_toner_total,
                d.origen_dato

            FROM detalle_venta d
            JOIN tickets t
                ON d.id_ticket = t.id_ticket
            ORDER BY d.id_venta;
        """)

        if len(original) != len(normalizado):
            raise ValueError("Diferencia en cantidad de registros")

        diferencias = [
            (a[0], a, b)
            for a, b in zip(original, normalizado)
            if a != b
        ]

        if diferencias:
            print("Primeras diferencias:", diferencias[:5])
            raise ValueError(
                f"Registros diferentes: {len(diferencias)}"
            )

        # Validar indicadores generales.
        resultado = consultar(destino, """
            SELECT
                COUNT(*),
                COUNT(DISTINCT id_ticket),
                SUM(
                    ROUND(
                        cantidad * precio_unitario
                        - descuento, 2
                    )
                ),
                SUM(hojas_consumidas),
                COUNT(*) FILTER (
                    WHERE costo_unitario IS NULL
                )
            FROM detalle_venta;
        """)[0]

        esperado = (
            16307,
            11503,
            Decimal("276631.35"),
            221514,
            4629
        )

        if resultado != esperado:
            raise ValueError(
                f"Indicadores inesperados: {resultado}"
            )

        print("\n4. VALIDACION DE RESULTADOS")
        print("Registros:", resultado[0])
        print("Tickets:", resultado[1])
        print(f"Ingresos simulados: ${resultado[2]:,.2f}")
        print("Hojas totales:", resultado[3])
        print("Costos incompletos:", resultado[4])
        print("Registros diferentes:", len(diferencias))
        print("Campos comparados:", len(original) * 17)

        destino.commit()

        print("\nTransaccion confirmada.")
        print("Base original conservada.")
        print("MIGRACION FINALIZADA CORRECTAMENTE")

except Exception as error:
    print("\nERROR DURANTE LA MIGRACION")
    print(error)
    print("La carga no confirmada fue revertida.")
    raise SystemExit(1)