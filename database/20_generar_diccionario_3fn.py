
from pathlib import Path
from getpass import getpass

import psycopg
import pandas as pd
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

# Configuración
HOST = "localhost"
PUERTO = 5432
BASE_DATOS = "papeleria_naly_3fn"
USUARIO = "postgres"

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "documentacion" / "semana_5"
ARCHIVO = SALIDA / "Diccionario_Relacional_3FN_NALY.xlsx"

SALIDA.mkdir(parents=True, exist_ok=True)

# Descripciones funcionales
DESCRIPCIONES_TABLAS = {
    "tipos_producto": "Clasificación de productos y servicios.",
    "categorias": "Categorías comerciales de la papelería.",
    "productos": "Catálogo de productos y servicios.",
    "tickets": "Encabezados de las transacciones de venta.",
    "modalidades": "Modalidades de impresión y tamaños de papel.",
    "costos_papel": "Catálogo de costos históricos del papel.",
    "detalle_venta": "Detalle individual de las operaciones de venta."
}

DESCRIPCIONES_CAMPOS = {
    "tipo": "Clasificación como producto o servicio.",
    "control_inventario": "Indica si requiere control de inventario.",
    "id_categoria": "Identificador de la categoría.",
    "nombre_categoria": "Nombre de la categoría comercial.",
    "id_producto": "Identificador del producto o servicio.",
    "nombre_producto": "Nombre comercial del producto o servicio.",
    "unidad_medida": "Unidad utilizada para cuantificar la operación.",
    "precio_base": "Precio de referencia en pesos mexicanos.",
    "costo_unitario": "Costo unitario del artículo en MXN.",
    "id_ticket": "Identificador de la transacción.",
    "fecha": "Fecha de realización de la venta.",
    "hora": "Hora de realización de la venta.",
    "id_modalidad": "Identificador de la modalidad.",
    "modalidad_impresion": "Modalidad de impresión aplicada.",
    "tamano_papel": "Tamaño o clasificación del papel.",
    "id_costo_papel": "Identificador del costo histórico del papel.",
    "costo_por_hoja": "Costo de adquisición por hoja en MXN.",
    "id_venta": "Identificador único de la línea de venta.",
    "cantidad": "Cantidad registrada en la operación.",
    "precio_unitario": "Precio unitario aplicado a la venta.",
    "descuento": "Descuento monetario aplicado a la línea.",
    "costo_toner_total": "Costo total de tóner de la operación, si se conoce.",
    "origen_dato": "Procedencia de los datos registrados."
}

DESCRIPCIONES_VISTAS = {
    "dim_fecha": "Dimensión analítica de fechas.",
    "dim_hora": "Dimensión analítica de horas.",
    "dim_producto": "Dimensión analítica de productos.",
    "dim_modalidad": "Dimensión analítica de modalidades.",
    "hechos_ventas": "Vista de hechos para el análisis de ventas."
}


def consultar(conexion, consulta):
    with conexion.cursor() as cursor:
        cursor.execute(consulta)
        columnas = [col.name for col in cursor.description]
        return pd.DataFrame(cursor.fetchall(), columns=columnas)


def main():
    password = getpass("Contraseña de PostgreSQL: ")

    with psycopg.connect(
        host=HOST,
        port=PUERTO,
        dbname=BASE_DATOS,
        user=USUARIO,
        password=password
    ) as conexion:

        print("\nConexión establecida correctamente.")

        # 1. Tablas físicas
        tablas = consultar(conexion, """
            SELECT table_name AS tabla
            FROM information_schema.tables
            WHERE table_schema = 'public'
              AND table_type = 'BASE TABLE'
            ORDER BY table_name;
        """)

        tablas["descripcion"] = tablas["tabla"].map(
            DESCRIPCIONES_TABLAS
        ).fillna("Pendiente de documentar")

        registros = []

        with conexion.cursor() as cursor:
            for tabla in tablas["tabla"]:
                cursor.execute(
                    psycopg.sql.SQL(
                        "SELECT COUNT(*) FROM public.{}"
                    ).format(psycopg.sql.Identifier(tabla))
                )
                registros.append(cursor.fetchone()[0])

        tablas["registros"] = registros

        # 2. Atributos de tablas físicas
        campos = consultar(conexion, """
            SELECT
                c.table_name AS tabla,
                c.ordinal_position AS posicion,
                c.column_name AS atributo,
                c.data_type AS tipo_dato,
                c.character_maximum_length AS longitud,
                c.numeric_precision AS precision_numerica,
                c.numeric_scale AS escala,
                c.is_nullable AS admite_nulos,
                c.column_default AS valor_predeterminado,
                c.is_identity AS identidad
            FROM information_schema.columns c
            JOIN information_schema.tables t
              ON c.table_schema = t.table_schema
             AND c.table_name = t.table_name
            WHERE c.table_schema = 'public'
              AND t.table_type = 'BASE TABLE'
            ORDER BY c.table_name, c.ordinal_position;
        """)

        campos["descripcion"] = campos["atributo"].map(
            DESCRIPCIONES_CAMPOS
        ).fillna("Pendiente de documentar")

        # 3. Llaves y restricciones
        restricciones = consultar(conexion, """
            SELECT
                cl.relname AS tabla,
                co.conname AS restriccion,
                CASE co.contype
                    WHEN 'p' THEN 'PRIMARY KEY'
                    WHEN 'f' THEN 'FOREIGN KEY'
                    WHEN 'u' THEN 'UNIQUE'
                    WHEN 'c' THEN 'CHECK'
                    ELSE co.contype::text
                END AS tipo,
                pg_get_constraintdef(co.oid) AS definicion
            FROM pg_constraint co
            JOIN pg_class cl
              ON co.conrelid = cl.oid
            JOIN pg_namespace ns
              ON cl.relnamespace = ns.oid
            WHERE ns.nspname = 'public'
            ORDER BY cl.relname, co.contype, co.conname;
        """)

        # 4. Relaciones entre tablas
        relaciones = consultar(conexion, """
            SELECT
                padre.relname AS tabla_padre,
                ap.attname AS llave_referenciada,
                hija.relname AS tabla_hija,
                ah.attname AS llave_foranea,
                co.conname AS restriccion,
                pg_get_constraintdef(co.oid) AS definicion
            FROM pg_constraint co
            JOIN pg_class hija
              ON co.conrelid = hija.oid
            JOIN pg_class padre
              ON co.confrelid = padre.oid
            JOIN pg_namespace ns
              ON hija.relnamespace = ns.oid
            CROSS JOIN LATERAL
                unnest(co.conkey, co.confkey)
                AS k(hija_col, padre_col)
            JOIN pg_attribute ah
              ON ah.attrelid = hija.oid
             AND ah.attnum = k.hija_col
            JOIN pg_attribute ap
              ON ap.attrelid = padre.oid
             AND ap.attnum = k.padre_col
            WHERE co.contype = 'f'
              AND ns.nspname = 'public'
            ORDER BY hija.relname, co.conname;
        """)

        # 5. Vistas analíticas
        vistas = consultar(conexion, """
            SELECT
                table_name AS vista,
                view_definition AS definicion_sql
            FROM information_schema.views
            WHERE table_schema = 'public'
            ORDER BY table_name;
        """)

        vistas["descripcion"] = vistas["vista"].map(
            DESCRIPCIONES_VISTAS
        ).fillna("Vista auxiliar del modelo relacional.")

        # 6. Atributos de las vistas
        campos_vistas = consultar(conexion, """
            SELECT
                c.table_name AS vista,
                c.ordinal_position AS posicion,
                c.column_name AS atributo,
                c.data_type AS tipo_dato
            FROM information_schema.columns c
            JOIN information_schema.views v
              ON c.table_schema = v.table_schema
             AND c.table_name = v.table_name
            WHERE c.table_schema = 'public'
            ORDER BY c.table_name, c.ordinal_position;
        """)

        # 7. Disparadores
        disparadores = consultar(conexion, """
            SELECT
                cl.relname AS tabla,
                tg.tgname AS disparador,
                pg_get_triggerdef(tg.oid) AS definicion
            FROM pg_trigger tg
            JOIN pg_class cl
              ON tg.tgrelid = cl.oid
            JOIN pg_namespace ns
              ON cl.relnamespace = ns.oid
            WHERE ns.nspname = 'public'
              AND NOT tg.tgisinternal
            ORDER BY cl.relname, tg.tgname;
        """)

        # 8. Resumen
        resumen = pd.DataFrame({
            "concepto": [
                "Proyecto",
                "Base de datos",
                "Modelo",
                "Motor",
                "Origen de datos",
                "Tablas físicas",
                "Atributos físicos",
                "Llaves foráneas",
                "Vistas",
                "Fecha de generación"
            ],
            "valor": [
                "Papelería NALY",
                BASE_DATOS,
                "Relacional normalizado en 3FN",
                "PostgreSQL",
                "Sintético",
                len(tablas),
                len(campos),
                relaciones["restriccion"].nunique(),
                len(vistas),
                pd.Timestamp.now().strftime("%d/%m/%Y %H:%M:%S")
            ]
        })

        # Generación del archivo Excel
        hojas = {
            "Resumen": resumen,
            "Tablas": tablas,
            "Atributos": campos,
            "Restricciones": restricciones,
            "Relaciones": relaciones,
            "Vistas": vistas,
            "Atributos vistas": campos_vistas,
            "Disparadores": disparadores
        }

        with pd.ExcelWriter(
            ARCHIVO, engine="openpyxl"
        ) as writer:

            for nombre, datos in hojas.items():
                datos.to_excel(
                    writer,
                    sheet_name=nombre,
                    index=False
                )

            for hoja in writer.book.worksheets:

                hoja.freeze_panes = "A2"
                hoja.auto_filter.ref = hoja.dimensions

                for celda in hoja[1]:
                    celda.fill = PatternFill(
                        "solid", fgColor="17365D"
                    )
                    celda.font = Font(
                        color="FFFFFF", bold=True
                    )
                    celda.alignment = Alignment(
                        horizontal="center",
                        vertical="center"
                    )

                for columna in hoja.columns:
                    longitud = max(
                        len(str(celda.value or ""))
                        for celda in columna
                    )

                    letra = get_column_letter(
                        columna[0].column
                    )

                    hoja.column_dimensions[letra].width = min(
                        max(longitud + 3, 15), 65
                    )

                for fila in hoja.iter_rows(min_row=2):
                    for celda in fila:
                        celda.alignment = Alignment(
                            vertical="top",
                            wrap_text=True
                        )

        print("\n" + "=" * 55)
        print("DICCIONARIO GENERADO CORRECTAMENTE")
        print("=" * 55)
        print(f"Tablas físicas: {len(tablas)}")
        print(f"Atributos físicos: {len(campos)}")
        print(f"Relaciones: {relaciones['restriccion'].nunique()}")
        print(f"Vistas: {len(vistas)}")
        print(f"Disparadores: {len(disparadores)}")
        print(f"\nArchivo generado:\n{ARCHIVO}")


if __name__ == "__main__":
    main()
