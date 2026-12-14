# Sistema de Inteligencia de Negocios — Papelería NALY

## 1. Información del proyecto

Universidad Autónoma de Guerrero  
Facultad de Ingeniería  
Ingeniería en Computación  
Unidad de aprendizaje: Inteligencia de Negocios  
Docente: Dr. Valentín Álvarez Hilario  

### Integrantes

- Ana Laura Medel Bibiano
- Edgar Omar Soto Garcia
- Alexis Obed Vazquez Vazquez
- Bryan Alexis De La Cruz Rendon

## 2. Descripción

Sistema de inteligencia de negocios desarrollado para apoyar
la toma de decisiones relacionadas con las ventas, la demanda
de productos y la reposición estimada de materiales de
Papelería NALY.

La solución integra Python, PostgreSQL y Power BI Desktop
mediante un proceso de extracción, transformación, carga,
modelado dimensional, análisis y visualización de datos.

## 3. Alcance y origen de los datos

Los datos utilizados son sintéticos, generados mediante
Python con una semilla reproducible de valor 42.

Periodo analizado:

- Fecha inicial: 01/09/2025.
- Fecha final: 31/08/2026.

Los resultados representan escenarios simulados y no
constituyen registros históricos reales de la papelería.

No se dispone de registros históricos de existencias.
Las necesidades de reposición se estiman mediante el
consumo simulado de papel.

## 4. Arquitectura del sistema

Datos CSV
    ↓
Procesamiento y transformación con Python
    ↓
Modelo dimensional en PostgreSQL
    ↓
Cálculo y validación de indicadores
    ↓
Dashboard interactivo en Power BI

## 5. Herramientas utilizadas

| Herramienta | Versión de referencia |
|---|---|
| Windows | Windows 11 |
| Python | 3.14.3 |
| pip | 26.3.1 |
| PostgreSQL | 17.12 |
| pgAdmin 4 | 9.19 |
| Power BI Desktop | 2.160.1233.0 (64 bits) |
| Git | 2.45.1.windows.1 |

Las versiones corresponden al entorno de desarrollo
y validación del proyecto.

## 6. Estructura del repositorio

| Carpeta | Contenido |
|---|---|
| dashboard | Archivos nativos de Power BI |
| database | Scripts SQL, carga y respaldo |
| datos_originales | Fuentes de datos sintéticos |
| datos_procesados | Resultados del procesamiento ETL |
| documentacion | Entregables y documentación |
| evidencias | Capturas de validación |
| muestras | Muestras de los datos |
| pruebas | Resultados de pruebas |
| scripts | Generación, transformación y validación |

## 7. Instalación

### 7.1 Obtener el proyecto

Clonar el repositorio autorizado o extraer el paquete
entregado por el equipo.

Abrir una terminal PowerShell en la carpeta raíz.

### 7.2 Crear el entorno virtual

```powershell
python -m venv .venv
```

Activar el entorno:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 7.3 Instalar las dependencias

```powershell
python -m pip install -r requirements.txt
```

Verificar las dependencias:

```powershell
python -m pip check
```

Resultado esperado:

```text
No broken requirements found.
```

IMPORTANTE: No copiar un entorno virtual de otra
computadora. Cada instalación debe generar su propio
entorno virtual.

## 8. Generación y procesamiento de datos

El repositorio incluye los datos originales y procesados.

Para reproducir la generación de datos sintéticos:

```powershell
python scripts/generar_datos.py
```

Para ejecutar el proceso ETL:

```powershell
python scripts/etl_datos.py
```

Para comprobar las reglas de calidad:

```powershell
python scripts/pruebas_calidad_etl.py
```

Para verificar la repetibilidad del ETL:

```powershell
python scripts/prueba_repetibilidad_etl.py
```

Realizar las pruebas de reproducción sobre una copia
de trabajo para conservar las evidencias originales.

## 9. Configuración de PostgreSQL

Parámetros de referencia:

- Servidor: localhost
- Puerto: 5432
- Base de datos: papeleria_naly_bi
- Usuario: postgres

Cada usuario deberá utilizar sus propias credenciales.

### 9.1 Restauración mediante respaldo

1. Abrir pgAdmin 4.
2. Conectarse al servidor PostgreSQL.
3. Crear una base de datos vacía llamada papeleria_naly_bi.
4. Seleccionar la opción Restore.
5. Seleccionar el archivo:

   database/backups/papeleria_naly_bi.backup

6. Ejecutar la restauración.
7. Verificar las tablas y los resultados obtenidos.

### 9.2 Reconstrucción mediante scripts

Como alternativa a la restauración del respaldo:

1. Crear una base de datos vacía.
2. Ejecutar database/02_modelo_dimensional.sql.
3. Ejecutar database/03_cargar_datos.py.
4. Ejecutar database/04_validar_modelo.sql.

Los scripts SQL deben ejecutarse sobre la base
correspondiente mediante pgAdmin o psql.

No ejecutar ambas alternativas de carga sobre una
misma base sin verificar previamente su estado.

## 10. Modelo dimensional

El sistema utiliza un esquema estrella integrado por:

- hechos_ventas
- dim_fecha
- dim_producto
- dim_hora
- dim_modalidad

La granularidad corresponde a una línea de venta
simulada.

## 11. Indicadores de negocio

1. Ingresos por categoría.
2. Unidades vendidas por producto.
3. Ingreso promedio diario.
4. Participación de ingresos de servicios.
5. Operaciones por servicio.
6. Consumo estimado de papel blanco.

Las consultas de referencia se encuentran en:

database/09_calcular_indicadores.sql

Las pruebas de indicadores se encuentran en:

database/10_probar_indicadores.py

## 12. Apertura del dashboard

Abrir con Power BI Desktop:

dashboard/Papeleria_NALY_BI.pbix

El tablero contiene tres páginas:

1. Resumen ejecutivo.
2. Ventas y abastecimiento.
3. Calidad y limitaciones.

Para actualizar los datos:

1. Revisar la configuración de origen de datos.
2. Confirmar el servidor y la base de datos.
3. Introducir las credenciales locales cuando se soliciten.
4. Presionar Actualizar.
5. Verificar los indicadores y la fecha de actualización.

## 13. Resultados esperados

Sin filtros y utilizando la base original:

| Indicador | Resultado esperado |
|---|---:|
| Registros válidos | 16,307 |
| Tickets simulados | 11,503 |
| Ingresos totales | $276,631.35 MXN |
| Ingreso promedio diario | $883.81 MXN |
| Unidades físicas vendidas | 47,133 |
| Operaciones de servicios | 5,140 |
| Consumo estimado de papel blanco | 212,352 hojas |
| Registros duplicados | 0 |
| Datos sintéticos | 100% |

## 14. Prueba de segunda carga

La segunda carga se realiza exclusivamente sobre
una base de datos independiente:

papeleria_naly_bi_pruebas

Crear esta base y restaurar en ella el respaldo original.

Ejecutar:

```powershell
python database/10_segunda_carga.py
```

Abrir el dashboard de pruebas:

dashboard/Papeleria_NALY_BI_Pruebas.pbix

Confirmar que esté conectado a la base de pruebas
y actualizar sus datos.

### Resultados esperados

| Indicador | Inicial | Segunda carga |
|---|---:|---:|
| Registros | 16307 | 16317 |
| Tickets | 11503 | 11513 |
| Ingresos MXN | 276631.35 | 277126.35 |
| Duplicados | 0 | 0 |

La repetición del lote controlado debe conservar
los resultados sin generar registros duplicados.

Esta prueba comprueba la carga incremental directa
en el modelo dimensional y su actualización en Power BI.
No representa una segunda ejecución completa del ETL.

## 15. Limitaciones

- Los datos son sintéticos.
- No existen registros históricos de inventario.
- La reposición se estima mediante el consumo simulado.
- El rendimiento exacto del tóner no está disponible.
- Los costos incompletos limitan el análisis de rentabilidad.
- Los resultados no sustituyen registros contables reales.

## 16. Seguridad y mantenimiento

- No compartir contraseñas ni credenciales.
- Mantener respaldos de PostgreSQL.
- Conservar los archivos originales.
- Separar las bases de pruebas y producción.
- Validar los datos antes de actualizar el tablero.
- Mantener documentados los cambios del sistema.

## 17. Estado del proyecto

Versión candidata en preparación — Semana 11.

Proyecto académico de Inteligencia de Negocios.
Universidad Autónoma de Guerrero, 2026.