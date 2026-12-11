
import psycopg

from pathlib import Path
from getpass import getpass
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

# ==========================================
# PAPELERIA NALY - SEMANA 5
# GENERACION DEL DICCIONARIO DIMENSIONAL
# ==========================================

BASE = Path(__file__).resolve().parent.parent

SALIDA = BASE / "documentacion" / "semana_5"
SALIDA.mkdir(parents=True, exist_ok=True)

ARCHIVO = SALIDA / "Diccionario_Dimensional_NALY.xlsx"

TABLAS = [
    "dim_fecha",
    "dim_producto",
    "dim_hora",
    "dim_modalidad",
    "hechos_ventas"
]

DESCRIPCIONES_TABLAS = {
    "dim_fecha": "Dimension temporal del modelo.",
    "dim_producto": "Catalogo de productos y servicios.",
    "dim_hora": "Dimension de horarios de venta.",
    "dim_modalidad": "Modalidades de impresion y papel.",
    "hechos_ventas": "Una fila por linea de venta simulada."
}

# ==========================================
# DEFINICIONES DE NEGOCIO
# ==========================================
# Descripcion, unidad, origen y valores permitidos

DEFINICIONES = {

    "dim_fecha": {

        "id_fecha": (
            "Identificador de la fecha.",
            "Identificador",
            "Derivado de fecha",
            "Formato AAAAMMDD"
        ),

        "fecha": (
            "Fecha del calendario analizado.",
            "Fecha",
            "Calendario generado",
            "2025-09-01 a 2026-08-31"
        ),

        "anio": (
            "Anio calendario.",
            "Anio",
            "Derivado de fecha",
            "2025 o 2026"
        ),

        "semestre": (
            "Semestre calendario.",
            "Semestre",
            "Derivado de fecha",
            "1 a 2"
        ),

        "trimestre": (
            "Trimestre calendario.",
            "Trimestre",
            "Derivado de fecha",
            "1 a 4"
        ),

        "mes": (
            "Numero del mes.",
            "Mes",
            "Derivado de fecha",
            "1 a 12"
        ),

        "nombre_mes": (
            "Nombre del mes.",
            "Texto",
            "Derivado de fecha",
            "Enero a diciembre"
        ),

        "dia": (
            "Dia del mes.",
            "Dia",
            "Derivado de fecha",
            "1 a 31"
        ),

        "dia_semana": (
            "Numero ISO del dia de la semana.",
            "Dia",
            "Derivado de fecha",
            "1 a 7"
        ),

        "nombre_dia": (
            "Nombre del dia de la semana.",
            "Texto",
            "Derivado de fecha",
            "Lunes a domingo"
        ),

        "temporada": (
            "Clasificacion estimada de demanda.",
            "Categoria",
            "Contexto del negocio",
            "Mayor demanda; Demanda normal"
        ),

        "es_dia_operativo": (
            "Indica el horario semanal previsto.",
            "Booleano",
            "Regla de negocio",
            "Lunes a sabado: verdadero; domingo: falso"
        )
    },

    "dim_producto": {

        "id_producto": (
            "Identificador del producto o servicio.",
            "Identificador",
            "productos_limpios.csv",
            "Catalogo de productos y servicios"
        ),

        "nombre_producto": (
            "Nombre comercial del producto o servicio.",
            "Texto",
            "productos_limpios.csv",
            "Catalogo autorizado del proyecto"
        ),

        "id_categoria": (
            "Identificador de la categoria.",
            "Identificador",
            "categorias_limpias.csv",
            "CAT01 a CAT06"
        ),

        "nombre_categoria": (
            "Nombre de la categoria comercial.",
            "Texto",
            "categorias_limpias.csv",
            "Seis categorias del catalogo"
        ),

        "tipo": (
            "Clasificacion como producto o servicio.",
            "Categoria",
            "productos_limpios.csv",
            "Valores del catalogo"
        ),

        "unidad_medida": (
            "Unidad utilizada para comercializar.",
            "Unidad variable",
            "productos_limpios.csv",
            "Segun producto o servicio"
        ),

        "precio_base": (
            "Precio de referencia del catalogo.",
            "MXN por unidad",
            "productos_limpios.csv",
            "Mayor o igual a cero"
        ),

        "costo_unitario": (
            "Costo unitario de referencia conocido.",
            "MXN por unidad",
            "productos_limpios.csv",
            "Mayor o igual a cero; nulo si desconocido"
        ),

        "control_inventario": (
            "Indica si el articulo requiere control de existencias.",
            "Booleano",
            "productos_limpios.csv",
            "Verdadero o falso"
        )
    },

    "dim_hora": {

        "id_hora": (
            "Identificador del horario.",
            "Identificador",
            "Derivado de hora",
            "Formato numerico HHMMSS"
        ),

        "hora": (
            "Hora registrada en la venta simulada.",
            "Hora",
            "ventas_limpias.csv",
            "08:00:00 a 19:00:00"
        ),

        "hora_del_dia": (
            "Componente de horas.",
            "Hora",
            "Derivado de hora",
            "0 a 23"
        ),

        "minuto": (
            "Componente de minutos.",
            "Minuto",
            "Derivado de hora",
            "0 a 59"
        ),

        "segundo": (
            "Componente de segundos.",
            "Segundo",
            "Derivado de hora",
            "0 a 59"
        ),

        "franja_horaria": (
            "Agrupacion del horario de venta.",
            "Categoria",
            "Regla de clasificacion",
            "Manana; Tarde; Cierre"
        )
    },

    "dim_modalidad": {

        "id_modalidad": (
            "Identificador de la combinacion de modalidad y papel.",
            "Identificador",
            "Generado por PostgreSQL",
            "Entero positivo"
        ),

        "modalidad_impresion": (
            "Modalidad de impresion cuando corresponde.",
            "Categoria",
            "ventas_limpias.csv",
            "Valores presentes en los datos preparados"
        ),

        "tamano_papel": (
            "Formato o clasificacion del papel utilizado.",
            "Categoria",
            "ventas_limpias.csv",
            "Carta; Oficio; Color; No aplica"
        )
    },

    "hechos_ventas": {

        "id_venta": (
            "Identificador unico de la linea de venta.",
            "Identificador",
            "ventas_limpias.csv",
            "Identificador sintetico unico"
        ),

        "id_ticket": (
            "Agrupa lineas de una transaccion simulada.",
            "Identificador",
            "ventas_limpias.csv",
            "Identificador sintetico de ticket"
        ),

        "id_fecha": (
            "Referencia a la fecha de la venta.",
            "Identificador",
            "Derivado de fecha",
            "Clave existente en dim_fecha"
        ),

        "id_producto": (
            "Referencia al producto o servicio vendido.",
            "Identificador",
            "ventas_limpias.csv",
            "Clave existente en dim_producto"
        ),

        "id_hora": (
            "Referencia al horario de la venta.",
            "Identificador",
            "Derivado de hora",
            "Clave existente en dim_hora"
        ),

        "id_modalidad": (
            "Referencia a modalidad y papel.",
            "Identificador",
            "Derivado de modalidad y papel",
            "Clave existente en dim_modalidad"
        ),

        "cantidad": (
            "Cantidad vendida o servicio realizado.",
            "Segun unidad del producto",
            "ventas_limpias.csv",
            "Entero mayor a cero"
        ),

        "precio_unitario": (
            "Precio aplicado por unidad en la venta.",
            "MXN por unidad",
            "ventas_limpias.csv",
            "Mayor o igual a cero"
        ),

        "descuento": (
            "Descuento monetario de la linea.",
            "MXN",
            "ventas_limpias.csv",
            "Entre cero y el importe antes del descuento"
        ),

        "costo_unitario": (
            "Costo unitario completo conocido.",
            "MXN por unidad",
            "ventas_limpias.csv",
            "Mayor o igual a cero; nulo si desconocido"
        ),

        "importe_total": (
            "Ingreso de la linea despues del descuento.",
            "MXN",
            "ventas_limpias.csv",
            "Cantidad por precio menos descuento"
        ),

        "costo_total": (
            "Costo completo de la linea cuando es conocido.",
            "MXN",
            "ventas_limpias.csv",
            "Mayor o igual a cero; nulo si incompleto"
        ),

        "utilidad_bruta": (
            "Ingreso menos costo completo de la linea.",
            "MXN",
            "ventas_limpias.csv",
            "Puede ser positiva, negativa, cero o nula"
        ),

        "hojas_consumidas": (
            "Hojas estimadas utilizadas o vendidas.",
            "Hojas",
            "ventas_limpias.csv",
            "Entero mayor o igual a cero"
        ),

        "costo_papel_total": (
            "Costo conocido del papel asociado a la linea.",
            "MXN",
            "ventas_limpias.csv",
            "Mayor o igual a cero; nulo si no aplica"
        ),

        "costo_toner_total": (
            "Costo de toner asociado al servicio.",
            "MXN",
            "ventas_limpias.csv",
            "Nulo si desconocido o no aplicable"
        ),

        "origen_dato": (
            "Identifica la procedencia de los datos.",
            "Categoria",
            "ventas_limpias.csv",
            "Sintetico"
        )
    }
}

# ==========================================
# TRATAMIENTO DE VALORES NULOS
# ==========================================

TRATAMIENTO_NULOS = {

    ("dim_producto", "costo_unitario"):
        "Conservar nulo si el costo es desconocido.",

    ("hechos_ventas", "costo_unitario"):
        "No sustituir por cero. Costo incompleto.",

    ("hechos_ventas", "costo_total"):
        "Conservar nulo. Excluir de calculos de utilidad completa.",

    ("hechos_ventas", "utilidad_bruta"):
        "Conservar nulo cuando falta el costo completo.",

    ("hechos_ventas", "costo_papel_total"):
        "Conservar nulo cuando no corresponde.",

    ("hechos_ventas", "costo_toner_total"):
        "Conservar nulo. No inventar rendimiento del toner."
}

# ==========================================
# FORMATO DEL ARCHIVO EXCEL
# ==========================================

def aplicar_formato(hoja, anchos):

    hoja.freeze_panes = "A2"
    hoja.auto_filter.ref = hoja.dimensions

    for celda in hoja[1]:

        celda.font = Font(
            name="Arial",
            size=12,
            bold=True,
            color="FFFFFF"
        )

        celda.fill = PatternFill(
            fill_type="solid",
            fgColor="17365D"
        )

        celda.alignment = Alignment(
            horizontal="center",
            vertical="center",
            wrap_text=True
        )

    hoja.row_dimensions[1].height = 32

    for fila in hoja.iter_rows(min_row=2):

        for celda in fila:

            celda.font = Font(
                name="Arial",
                size=11
            )

            celda.alignment = Alignment(
                vertical="center",
                wrap_text=True
            )

            if celda.row % 2 == 0:

                celda.fill = PatternFill(
                    fill_type="solid",
                    fgColor="EAF0F6"
                )

        hoja.row_dimensions[fila[0].row].height = 65

    for indice, ancho in enumerate(anchos, start=1):

        hoja.column_dimensions[
            get_column_letter(indice)
        ].width = ancho


# ==========================================
# CONEXION CON POSTGRESQL
# ==========================================

print("=" * 65)
print("DICCIONARIO DIMENSIONAL - PAPELERIA NALY")
print("=" * 65)

password = getpass(
    "Introduce la contrasena de PostgreSQL: "
)

libro = Workbook()

resumen = libro.active
resumen.title = "Resumen"

resumen.append([
    "Tabla",
    "Tipo",
    "Descripcion",
    "Campos",
    "Registros"
])

total_campos = 0
total_registros = 0

with psycopg.connect(
    host="localhost",
    port=5432,
    dbname="papeleria_naly_bi",
    user="postgres",
    password=password
) as conexion:

    with conexion.cursor() as cursor:

        print("\nConexion establecida correctamente.")

        for tabla in TABLAS:

            cursor.execute("""
                SELECT
                    column_name,
                    data_type,
                    character_maximum_length,
                    numeric_precision,
                    numeric_scale,
                    is_nullable
                FROM information_schema.columns
                WHERE table_schema = 'public'
                    AND table_name = %s
                ORDER BY ordinal_position;
            """, (tabla,))

            columnas = cursor.fetchall()

            if not columnas:
                raise ValueError(
                    f"No se encontro la tabla {tabla}"
                )

            cursor.execute("""
                SELECT
                    kcu.column_name,
                    tc.constraint_type
                FROM information_schema.table_constraints tc
                JOIN information_schema.key_column_usage kcu
                    ON tc.constraint_name = kcu.constraint_name
                    AND tc.constraint_schema = kcu.constraint_schema
                    AND tc.table_name = kcu.table_name
                WHERE tc.table_schema = 'public'
                    AND tc.table_name = %s
                    AND tc.constraint_type IN (
                        'PRIMARY KEY',
                        'FOREIGN KEY',
                        'UNIQUE'
                    );
            """, (tabla,))

            claves = {}

            for campo, tipo_clave in cursor.fetchall():

                abreviatura = {
                    "PRIMARY KEY": "PK",
                    "FOREIGN KEY": "FK",
                    "UNIQUE": "UQ"
                }[tipo_clave]

                claves.setdefault(campo, []).append(
                    abreviatura
                )

            hoja = libro.create_sheet(tabla)

            hoja.append([
                "Campo",
                "Descripcion",
                "Tipo PostgreSQL",
                "Clave",
                "Unidad",
                "Origen",
                "Permite nulos",
                "Valores permitidos",
                "Tratamiento de nulos"
            ])

            for columna in columnas:

                (
                    campo,
                    tipo,
                    longitud,
                    precision,
                    escala,
                    permite_nulos
                ) = columna

                if longitud is not None:

                    tipo = f"{tipo}({longitud})"

                elif tipo == "numeric":

                    tipo = f"numeric({precision},{escala})"

                if campo not in DEFINICIONES[tabla]:

                    raise ValueError(
                        f"Campo sin documentar: {tabla}.{campo}"
                    )

                descripcion, unidad, origen, valores = (
                    DEFINICIONES[tabla][campo]
                )

                tratamiento = TRATAMIENTO_NULOS.get(
                    (tabla, campo),
                    "No permitido. Campo obligatorio."
                )

                hoja.append([
                    campo,
                    descripcion,
                    tipo,
                    ", ".join(claves.get(campo, [])) or "No",
                    unidad,
                    origen,
                    "Si" if permite_nulos == "YES" else "No",
                    valores,
                    tratamiento
                ])

            aplicar_formato(
                hoja,
                [25, 48, 30, 12, 24, 32, 16, 48, 55]
            )

            # Conteo real de registros

            cursor.execute(
                psycopg.sql.SQL(
                    "SELECT COUNT(*) FROM {}.{}"
                ).format(
                    psycopg.sql.Identifier("public"),
                    psycopg.sql.Identifier(tabla)
                )
            )

            registros = cursor.fetchone()[0]

            resumen.append([
                tabla,
                "Hechos" if tabla == "hechos_ventas"
                else "Dimension",
                DESCRIPCIONES_TABLAS[tabla],
                len(columnas),
                registros
            ])

            total_campos += len(columnas)
            total_registros += registros

            print(
                f"{tabla:20} | "
                f"Campos: {len(columnas):2} | "
                f"Registros: {registros}"
            )

# ==========================================
# HOJA DE RESUMEN
# ==========================================

resumen.append([
    "TOTAL",
    "",
    "",
    total_campos,
    total_registros
])

aplicar_formato(
    resumen,
    [25, 18, 55, 15, 18]
)

for celda in resumen[resumen.max_row]:

    celda.font = Font(
        name="Arial",
        bold=True,
        size=12
    )

# ==========================================
# HOJA DE CONSIDERACIONES
# ==========================================

notas = libro.create_sheet("Consideraciones")

notas.append(["Aspecto", "Descripcion"])

consideraciones = [

    (
        "Granularidad",
        "Una fila de hechos_ventas representa una linea "
        "de venta simulada, no un ticket completo."
    ),

    (
        "Modelo",
        "Modelo estrella con cuatro dimensiones y "
        "una tabla de hechos."
    ),

    (
        "Cardinalidad",
        "Relacion uno a muchos desde cada dimension "
        "hacia hechos_ventas."
    ),

    (
        "Origen",
        "Los eventos de venta son sinteticos. "
        "No representan transacciones historicas reales."
    ),

    (
        "Inventario",
        "No existen registros historicos de existencias. "
        "El consumo de papel permite estimar necesidades "
        "de reposicion, no calcular stock real."
    ),

    (
        "Costos",
        "Los costos desconocidos se conservan como nulos. "
        "No deben sustituirse por cero."
    ),

    (
        "Temporadas",
        "Clasificacion estimada de mayor demanda en "
        "febrero, julio, agosto, septiembre, octubre "
        "y noviembre."
    ),

    (
        "Franjas horarias",
        "Manana: antes de las 12:00. "
        "Tarde: desde las 12:00 hasta antes de las 17:00. "
        "Cierre: desde las 17:00."
    ),

    (
        "Unidades",
        "No sumar cantidades de productos, paginas "
        "y servicios como si fueran unidades equivalentes."
    ),

    (
        "Utilidad",
        "La utilidad calculable corresponde exclusivamente "
        "a registros con costos completos."
    )
]

for aspecto, descripcion in consideraciones:

    notas.append([aspecto, descripcion])

aplicar_formato(notas, [25, 110])

# ==========================================
# GUARDAR ARCHIVO
# ==========================================

libro.save(ARCHIVO)

print("\n" + "=" * 65)
print("RESUMEN FINAL")
print("=" * 65)

print("Tablas documentadas:", len(TABLAS))
print("Campos documentados:", total_campos)
print("Registros del modelo:", total_registros)
print("Hojas generadas:", len(libro.sheetnames))

print("\nArchivo generado:")
print(ARCHIVO)

print("\nDICCIONARIO GENERADO EXITOSAMENTE")
