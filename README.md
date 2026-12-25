# Papelería NALY — Sistema de Inteligencia de Negocios

Proyecto integrador de la unidad de aprendizaje Inteligencia de Negocios, Facultad de Ingeniería, Universidad Autónoma de Guerrero (UAGro).

**Versión:** candidata a entrega (semana 11).

## 1. Descripción del proyecto

El sistema integra datos de ventas, productos y servicios para apoyar la toma de decisiones de Papelería NALY. Mediante un proceso de extracción, transformación y carga (ETL), una base de datos PostgreSQL y un tablero de Power BI, permite explorar los ingresos, los productos de mayor demanda, la participación de los servicios y el consumo estimado de papel.

Debido a que el establecimiento no cuenta con registros históricos sistemáticos, se utilizan datos sintéticos generados a partir de información proporcionada por la propietaria. El periodo simulado comprende del 1 de septiembre de 2025 al 31 de agosto de 2026. Los resultados no constituyen ventas reales ni representan existencias físicas del negocio.

### Objetivo

Proporcionar información analítica que facilite la interpretación de las ventas y la planeación del abastecimiento, mediante un proceso documentado, verificable y reproducible.

## 2. Integrantes

- Ana Laura Medel Bibiano.
- Edgar Omar Soto García.
- Alexis Obed Vazquez Vazquez.
- Bryan Alexis De La Cruz Rendon.

**Docente:** Dr. Valentín Álvarez Hilario.

## 3. Arquitectura del sistema

```text
Datos CSV → Python / ETL → PostgreSQL → Power BI
```

Los CSV originales se depuran e integran mediante Python. PostgreSQL almacena los datos en un modelo relacional normalizado en tercera forma normal (3FN), cuyas vistas analíticas alimentan el tablero de Power BI. Se conserva el modelo dimensional original como antecedente técnico y para reproducir etapas anteriores del proyecto.

## 4. Estructura del paquete

```text
Papeleria_Naly_BI/
├── dashboard/             # Tableros de Power BI
├── database/              # Scripts SQL y Python
│   └── backups/           # Respaldos de PostgreSQL
├── datos_originales/      # Fuentes sintéticas CSV
├── datos_procesados/      # Salidas ETL, bitácoras y rechazos
├── documentacion/         # Entregables y diccionarios
├── evidencias/            # Capturas de las etapas del proyecto
├── muestras/              # Muestras de datos
├── pruebas/               # Resultados y lotes de prueba
├── scripts/               # Generación, integración y validación
├── .gitignore
├── requirements.txt
└── README.md
```

Archivos principales:

| Archivo | Función |
| --- | --- |
| `dashboard/Papeleria_NALY_BI_3FN.pbix` | Tablero principal de la versión candidata. |
| `database/backups/papeleria_naly_3fn.backup` | Respaldo de la base principal. |
| `datos_originales/ventas.csv` | Conjunto de ventas sintéticas. |
| `scripts/etl_datos.py` | Integración y depuración de los datos. |
| `database/18_validar_vistas_analiticas.sql` | Verificación de los resultados analíticos. |
| `database/19_validar_integridad_vistas.sql` | Comprobación de duplicados y correspondencias. |
| `requirements.txt` | Dependencias de Python. |

Los archivos `Papeleria_NALY_BI.pbix` y `Papeleria_NALY_BI_Pruebas.pbix`, así como el respaldo `papeleria_naly_bi.backup`, corresponden a etapas anteriores y no sustituyen los archivos principales indicados.

## 5. Requisitos técnicos

Las siguientes versiones fueron registradas durante la preparación del proyecto; no se ha comprobado la compatibilidad con todas las versiones alternativas.

| Herramienta | Versión de referencia |
| --- | --- |
| Windows | 11, 64 bits |
| Python | 3.14.3 |
| pip | 26.3.1 |
| PostgreSQL / psql | 17.12 |
| pgAdmin 4 | 9.19 |
| Power BI Desktop | 2.160.1233.0, 64 bits |
| Git (opcional para trabajar con el repositorio) | 2.45.1.windows.1 |

Las bibliotecas de Python y sus versiones se especifican en `requirements.txt`. Entre ellas se encuentran pandas, NumPy, matplotlib, openpyxl y psycopg.

Se requiere una instalación local de PostgreSQL, con el servicio activo, acceso a un usuario autorizado, y Power BI Desktop para abrir y actualizar el tablero.

## 6. Instalación y reproducción

### 6.1. Preparar los archivos

1. Extraer el ZIP en una carpeta local.
2. Abrir PowerShell en la raíz de `Papeleria_Naly_BI`, donde se encuentra `requirements.txt`.
3. Verificar que Python esté disponible:

```powershell
python --version
```

Crear un entorno virtual nuevo e instalar las dependencias. No es necesario copiar el entorno virtual de otra computadora.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

La instalación requiere acceso a los paquetes de Python. Si se produce un error de dependencias, registrar el mensaje y las versiones instaladas antes de modificar el archivo de requisitos.

### 6.2. Restaurar la base de datos (ruta recomendada)

Esta ruta utiliza el respaldo incluido y evita repetir la creación y migración del modelo.

1. Abrir pgAdmin 4 y conectarse al servidor PostgreSQL local.
2. Crear una base de datos vacía llamada `papeleria_naly_3fn`.
3. Hacer clic derecho sobre la base recién creada y seleccionar **Restore...**.
4. Seleccionar el formato **Custom or tar** y localizar:

   `database/backups/papeleria_naly_3fn.backup`

5. Ejecutar la restauración y revisar que el proceso finalice sin errores. Actualizar el árbol de objetos de pgAdmin.
6. Comprobar que existan las tablas y las vistas analíticas, incluyendo `hechos_ventas`, `dim_fecha`, `dim_hora`, `dim_producto` y `dim_modalidad`.

Configuración de conexión de referencia:

| Parámetro | Valor |
| --- | --- |
| Servidor | `localhost` |
| Puerto | `5432` |
| Base de datos | `papeleria_naly_3fn` |
| Usuario de referencia | `postgres` |
| Contraseña | La configurada localmente durante la instalación |

No introducir contraseñas en este documento ni incorporarlas al repositorio. Si la base ya existe, realizar un respaldo y revisar su estado antes de restaurar; no sobrescribir una instalación existente sin autorización.

**Importante:** si se utiliza esta ruta, no ejecutar de nuevo los scripts de creación y migración (apartado 6.5) sobre la base restaurada.

### 6.3. Verificar la base restaurada

En pgAdmin, abrir Query Tool sobre `papeleria_naly_3fn`. Abrir y ejecutar por separado los siguientes archivos:

- `database/18_validar_vistas_analiticas.sql`
- `database/19_validar_integridad_vistas.sql`

Resultados de referencia para el conjunto base:

| Comprobación | Resultado esperado |
| --- | ---: |
| Líneas de venta | 16,307 |
| Tickets distintos | 11,503 |
| Ingresos simulados (MXN) | $276,631.35 |
| Ingreso promedio diario (MXN) | $883.81 |
| Hojas blancas estimadas | 212,352 |
| Duplicados | 0 |
| Fechas, productos, horas y modalidades sin correspondencia | 0 |

El promedio diario utiliza los 313 días operativos del escenario base. La primera consulta comprueba conteos, ingresos, hojas y costos incompletos; el promedio se comprueba en el tablero. Conservar los resultados de las consultas como evidencia de reproducción.

### 6.4. Abrir y actualizar el tablero

1. Abrir `dashboard/Papeleria_NALY_BI_3FN.pbix` en Power BI Desktop.
2. En caso de que sea necesario configurar el origen, ir a **Inicio → Transformar datos → Configuración de origen de datos**.
3. Verificar que el origen PostgreSQL corresponda al servidor local y a la base `papeleria_naly_3fn`. Si la conexión apunta a otro servidor, cambiar los datos del origen, sin modificar las medidas ni las consultas del tablero.
4. Ingresar las credenciales locales cuando Power BI lo solicite.
5. Seleccionar **Actualizar** y comprobar que la actualización termine sin errores.
6. Revisar las páginas **Resumen ejecutivo**, **Ventas y abastecimiento** y **Calidad y limitaciones**.
7. Restablecer los filtros y comparar los indicadores con los resultados de referencia del apartado 6.3.

El tablero principal debe conservar su conexión a la base definitiva, no a una base de pruebas.

### 6.5. Reconstrucción desde los CSV (ruta alternativa)

Utilizar esta ruta únicamente cuando se necesite reconstruir el modelo desde las fuentes incluidas. Trabajar sobre bases nuevas y vacías, sin ejecutar estas instrucciones sobre una base restaurada.

Desde PowerShell, en la raíz del proyecto, ejecutar:

```powershell
.\.venv\Scripts\python.exe scripts/etl_datos.py
```

El proceso utiliza los archivos de `datos_originales/` y genera los archivos limpios de `datos_procesados/etl/`, además de las bitácoras y registros rechazados. El resultado de referencia conserva las 16,307 líneas de venta, sin rechazos de la fuente base.

El orden de reconstrucción del modelo es:

| Paso | Archivo / acción | Entorno |
| ---: | --- | --- |
| 1 | `database/01_crear_base_datos.sql` | Base administrativa `postgres`; ejecutar fuera de una transacción explícita. |
| 2 | `database/02_modelo_dimensional.sql` | `papeleria_naly_bi` |
| 3 | `database/03_cargar_datos.py` | `papeleria_naly_bi` |
| 4 | Crear base vacía `papeleria_naly_3fn` | pgAdmin |
| 5 | `database/11_modelo_3fn.sql` | `papeleria_naly_3fn` |
| 6 | `database/12_migrar_datos_3fn.py` | Migra de `papeleria_naly_bi` a `papeleria_naly_3fn` |
| 7 | `database/13_normalizacion_final.sql` | `papeleria_naly_3fn` |
| 8 | `database/14_normalizar_detalle_venta.sql` | `papeleria_naly_3fn` |
| 9 | `database/15_vista_ventas_calculadas.sql` | `papeleria_naly_3fn` |
| 10 | `database/16_restricciones_finales_3fn.sql` | `papeleria_naly_3fn` |
| 11 | `database/17_vistas_analiticas.sql` | `papeleria_naly_3fn` |
| 12 | `database/18_validar_vistas_analiticas.sql` y `database/19_validar_integridad_vistas.sql` | `papeleria_naly_3fn` |

Ejecutar los archivos SQL individualmente desde Query Tool de pgAdmin, verificando la base seleccionada y el resultado de cada paso. En los pasos de Python, ejecutar desde PowerShell cuando corresponda:

```powershell
# Paso 3, después de crear el modelo dimensional
.\.venv\Scripts\python.exe database/03_cargar_datos.py
# Paso 6, después de crear el modelo relacional
.\.venv\Scripts\python.exe database/12_migrar_datos_3fn.py
```

Los scripts solicitan la contraseña local de PostgreSQL. Si se utiliza un servidor, puerto o usuario diferente, revisar los parámetros de conexión de los scripts antes de ejecutarlos.

Si se requiere regenerar la fuente sintética, `scripts/generar_datos.py` utiliza la semilla 42. No es necesario ejecutarlo para reproducir el conjunto ya incluido, y puede sobrescribir los CSV originales. Se recomienda conservar una copia intacta de las fuentes.

Después de reconstruir, repetir los apartados 6.3 y 6.4. Esta secuencia se documenta a partir del código existente y requiere confirmación de principio a fin por el equipo reproductor.

## 7. Indicadores del tablero

- Ingresos simulados por categoría.
- Unidades vendidas por producto.
- Ingreso promedio diario.
- Participación de ingresos de servicios y productos.
- Operaciones por servicio.
- Consumo estimado de papel blanco.

Las definiciones, criterios de aceptación, casos límite y resultados de prueba se documentan en los entregables E03, E06, E08 y E10, disponibles en `documentacion/`.

## 8. Carga incremental en un entorno de pruebas

La semana 10 documenta la adición de un lote de diez registros y la comprobación de que repetirlo no genera duplicados. Si se necesita reproducir esa prueba:

1. Crear una base vacía e independiente llamada `papeleria_naly_3fn_pruebas`.
2. Restaurar en ella una copia del respaldo principal.
3. Comprobar que los resultados iniciales coincidan con el conjunto base.
4. Ejecutar desde PowerShell:

```powershell
.\.venv\Scripts\python.exe database/21_segunda_carga_3fn.py
```

El script utiliza un lote definido en su propio código y ejecuta la primera carga y su repetición. Guardar el resultado generado en `pruebas/semana_10/3fn/`; si ya existe una evidencia anterior, conservarla.

| Resultado | Inicial | Primera carga | Repetición |
| --- | ---: | ---: | ---: |
| Líneas de venta | 16,307 | 16,317 | 16,317 |
| Tickets | 11,503 | 11,513 | 11,513 |
| Ingresos simulados (MXN) | $276,631.35 | $277,126.35 | $277,126.35 |
| Duplicados | 0 | 0 | 0 |

Las cifras anteriores coinciden con el CSV de validación incluido en el paquete. La prueba no debe ejecutarse en la base principal. El ZIP revisado no incluye un tablero de pruebas específico del modelo definitivo; si hace falta demostrar la actualización visual, utilizar una copia independiente del tablero principal conectada exclusivamente a la base de pruebas, conservando el original intacto.

## 9. Incidencias frecuentes

| Incidencia | Comprobación o acción |
| --- | --- |
| Python no es reconocido | Verificar la instalación y abrir una terminal nueva. |
| Error al utilizar pip de otro equipo | Crear un entorno virtual local nuevo y utilizar su ejecutable de Python. |
| No se puede conectar a PostgreSQL | Confirmar servicio activo, servidor, puerto, base y credenciales. |
| Restauración con conflictos de objetos | Comprobar que la base de destino sea nueva y esté vacía; no eliminar una base existente sin respaldo. |
| Power BI no actualiza | Revisar el origen de datos, las credenciales y la conexión a PostgreSQL. |
| Indicadores diferentes a los esperados | Restablecer filtros y comprobar que se utiliza la base correcta antes de repetir las consultas. |

Registrar el paso afectado, el mensaje de error, la corrección aplicada y la evidencia de la nueva ejecución.

## 10. Limitaciones y mantenimiento

- Los datos son sintéticos y no permiten conocer las ventas o existencias reales del negocio.
- El costo del toner por página no está determinado; los costos y utilidades incompletos no se sustituyen por cero.
- El consumo y la reposición de papel son estimaciones, no un control automático de inventarios.
- La dimensión de fechas debe ampliarse antes de incorporar periodos posteriores al 31 de agosto de 2026.
- Las futuras actualizaciones deben validarse en un entorno separado y conservar un respaldo de la base principal.
- Para utilizar el sistema con datos reales será necesario establecer registros de ventas, compras, inventarios y costos.

## 11. Validación de la entrega reproducible

Antes de distribuir el paquete candidato:

- [ ] Confirmar que el ZIP incluye los archivos principales, el README y el manual de instalación.
- [ ] Excluir `.venv/`, `.git/`, cachés, archivos temporales, contraseñas y datos personales no autorizados.
- [ ] Solicitar a otro equipo que restaure la base, actualice el tablero y verifique los resultados sin ayuda oral.
- [ ] Registrar equipo, versiones, pasos ejecutados, resultados e incidencias y conservar las evidencias.
- [ ] Corregir las fallas detectadas y repetir los pasos afectados.
- [ ] Integrar el informe final preliminar y realizar el ensayo de defensa.

La existencia de este documento no acredita por sí misma la reproducción por un tercero. Dicha validación debe quedar respaldada por una bitácora y evidencias reales antes de cerrar la semana 11.

## 12. Documentación y apoyo

Consultar los entregables de las semanas 1 a 10 en `documentacion/` y sus evidencias en `evidencias/`. Los resultados de pruebas controladas se conservan en `pruebas/`.

Se utilizó asistencia de inteligencia artificial para organizar y redactar este README a partir del paquete y la documentación del equipo. Las instrucciones y resultados deben verificarse mediante la reproducción técnica antes de la entrega final.
