
-- ==========================================
-- PROYECTO INTEGRADOR BI - PAPELERIA NALY
-- SEMANA 5: VALIDACION DEL MODELO DIMENSIONAL
-- ==========================================

-- 1. Conteo de registros por tabla

SELECT 'dim_fecha' AS tabla, COUNT(*) AS registros
FROM dim_fecha
UNION ALL
SELECT 'dim_producto', COUNT(*) FROM dim_producto
UNION ALL
SELECT 'dim_hora', COUNT(*) FROM dim_hora
UNION ALL
SELECT 'dim_modalidad', COUNT(*) FROM dim_modalidad
UNION ALL
SELECT 'hechos_ventas', COUNT(*) FROM hechos_ventas;


-- 2. Validacion de claves primarias

SELECT
    'dim_fecha' AS tabla,
    COUNT(*) AS registros,
    COUNT(DISTINCT id_fecha) AS claves_unicas,
    COUNT(*) - COUNT(DISTINCT id_fecha) AS duplicados
FROM dim_fecha

UNION ALL

SELECT
    'dim_producto',
    COUNT(*),
    COUNT(DISTINCT id_producto),
    COUNT(*) - COUNT(DISTINCT id_producto)
FROM dim_producto

UNION ALL

SELECT
    'dim_hora',
    COUNT(*),
    COUNT(DISTINCT id_hora),
    COUNT(*) - COUNT(DISTINCT id_hora)
FROM dim_hora

UNION ALL

SELECT
    'dim_modalidad',
    COUNT(*),
    COUNT(DISTINCT id_modalidad),
    COUNT(*) - COUNT(DISTINCT id_modalidad)
FROM dim_modalidad

UNION ALL

SELECT
    'hechos_ventas',
    COUNT(*),
    COUNT(DISTINCT id_venta),
    COUNT(*) - COUNT(DISTINCT id_venta)
FROM hechos_ventas;


-- 3. Validacion de claves foraneas

SELECT
    'Fecha' AS dimension,
    COUNT(*) AS registros_huerfanos
FROM hechos_ventas v
LEFT JOIN dim_fecha f
    ON v.id_fecha = f.id_fecha
WHERE f.id_fecha IS NULL

UNION ALL

SELECT
    'Producto',
    COUNT(*)
FROM hechos_ventas v
LEFT JOIN dim_producto p
    ON v.id_producto = p.id_producto
WHERE p.id_producto IS NULL

UNION ALL

SELECT
    'Hora',
    COUNT(*)
FROM hechos_ventas v
LEFT JOIN dim_hora h
    ON v.id_hora = h.id_hora
WHERE h.id_hora IS NULL

UNION ALL

SELECT
    'Modalidad',
    COUNT(*)
FROM hechos_ventas v
LEFT JOIN dim_modalidad m
    ON v.id_modalidad = m.id_modalidad
WHERE m.id_modalidad IS NULL;


-- 4. Relaciones definidas en PostgreSQL

SELECT
    tc.constraint_name AS restriccion,
    tc.table_name AS tabla_origen,
    kcu.column_name AS clave_foranea,
    ccu.table_name AS tabla_destino,
    ccu.column_name AS clave_primaria
FROM information_schema.table_constraints tc

JOIN information_schema.key_column_usage kcu
    ON tc.constraint_name = kcu.constraint_name
    AND tc.constraint_schema = kcu.constraint_schema

JOIN information_schema.constraint_column_usage ccu
    ON tc.constraint_name = ccu.constraint_name
    AND tc.constraint_schema = ccu.constraint_schema

WHERE tc.constraint_type = 'FOREIGN KEY'
    AND tc.table_schema = 'public'
    AND tc.table_name = 'hechos_ventas'

ORDER BY tabla_destino;


-- 5. Cardinalidad observada de las relaciones

SELECT
    'Fecha' AS dimension,
    (SELECT COUNT(*) FROM dim_fecha)
        AS registros_dimension,
    COUNT(DISTINCT id_fecha) AS claves_utilizadas,
    COUNT(*) AS registros_hechos
FROM hechos_ventas

UNION ALL

SELECT
    'Producto',
    (SELECT COUNT(*) FROM dim_producto),
    COUNT(DISTINCT id_producto),
    COUNT(*)
FROM hechos_ventas

UNION ALL

SELECT
    'Hora',
    (SELECT COUNT(*) FROM dim_hora),
    COUNT(DISTINCT id_hora),
    COUNT(*)
FROM hechos_ventas

UNION ALL

SELECT
    'Modalidad',
    (SELECT COUNT(*) FROM dim_modalidad),
    COUNT(DISTINCT id_modalidad),
    COUNT(*)
FROM hechos_ventas;


-- 6. Validacion de integracion dimensional

WITH original AS (
    SELECT
        COUNT(*) AS registros,
        SUM(importe_total) AS ingresos
    FROM hechos_ventas
),
integrado AS (
    SELECT
        COUNT(*) AS registros,
        SUM(v.importe_total) AS ingresos
    FROM hechos_ventas v

    JOIN dim_fecha f
        ON v.id_fecha = f.id_fecha

    JOIN dim_producto p
        ON v.id_producto = p.id_producto

    JOIN dim_hora h
        ON v.id_hora = h.id_hora

    JOIN dim_modalidad m
        ON v.id_modalidad = m.id_modalidad
)

SELECT
    o.registros AS registros_originales,
    i.registros AS registros_integrados,
    i.registros - o.registros AS diferencia_registros,
    o.ingresos AS ingresos_originales,
    i.ingresos AS ingresos_integrados,
    i.ingresos - o.ingresos AS diferencia_ingresos
FROM original o
CROSS JOIN integrado i;


-- 7. Validacion financiera

SELECT
    COUNT(*) AS lineas_venta,
    COUNT(DISTINCT id_ticket) AS tickets_simulados,
    SUM(importe_total) AS ingresos_simulados,

    COUNT(*) FILTER (
        WHERE costo_total IS NOT NULL
    ) AS costos_completos,

    COUNT(*) FILTER (
        WHERE costo_total IS NULL
    ) AS costos_incompletos,

    COUNT(*) FILTER (
        WHERE ABS(
            importe_total -
            ROUND(cantidad * precio_unitario - descuento, 2)
        ) > 0.01
    ) AS importes_inconsistentes,

    COUNT(*) FILTER (
        WHERE costo_total IS NOT NULL
        AND ABS(
            utilidad_bruta -
            (importe_total - costo_total)
        ) > 0.01
    ) AS utilidades_inconsistentes

FROM hechos_ventas;


-- 8. Cobertura temporal

SELECT
    MIN(f.fecha) AS primera_venta,
    MAX(f.fecha) AS ultima_venta,
    COUNT(DISTINCT f.fecha) AS dias_con_ventas,
    COUNT(*) AS lineas_venta
FROM hechos_ventas v
JOIN dim_fecha f
    ON v.id_fecha = f.id_fecha;


-- 9. Verificacion del origen de los datos

SELECT
    origen_dato,
    COUNT(*) AS registros,
    SUM(importe_total) AS ingresos
FROM hechos_ventas
GROUP BY origen_dato;
