-- KPI01: Ingresos simulados por categoria (MXN) -> P01
SELECT
    p.id_categoria,
    p.nombre_categoria,
    COUNT(v.id_venta) AS operaciones,
    ROUND(SUM(v.importe_total), 2) AS ingresos_simulados_mxn
FROM hechos_ventas v
JOIN dim_producto p ON v.id_producto = p.id_producto
JOIN dim_fecha f ON v.id_fecha = f.id_fecha
GROUP BY p.id_categoria, p.nombre_categoria
ORDER BY ingresos_simulados_mxn DESC;

-- KPI01 mensual:
SELECT
    f.anio,
    f.mes,
    f.nombre_mes,
    p.nombre_categoria,
    ROUND(SUM(v.importe_total), 2) AS ingresos_simulados_mxn
FROM hechos_ventas v
JOIN dim_producto p ON v.id_producto = p.id_producto
JOIN dim_fecha f ON v.id_fecha = f.id_fecha
GROUP BY f.anio, f.mes, f.nombre_mes, p.nombre_categoria
ORDER BY f.anio, f.mes, ingresos_simulados_mxn DESC;

-- KPI02: Unidades vendidas por producto -> P02
SELECT
    p.id_producto,
    p.nombre_producto,
    p.tipo,
    p.unidad_medida,
    COUNT(v.id_venta) AS operaciones,
    SUM(v.cantidad) AS unidades_vendidas,
    ROUND(SUM(v.importe_total), 2) AS ingresos_simulados_mxn
FROM hechos_ventas v
JOIN dim_producto p ON v.id_producto = p.id_producto
GROUP BY p.id_producto, p.nombre_producto, p.tipo, p.unidad_medida
ORDER BY unidades_vendidas DESC;

-- KPI03: Ingreso promedio diario (MXN por dia de operacion) -> P03
SELECT
    f.anio,
    f.mes,
    f.nombre_mes,
    ROUND(SUM(v.importe_total), 2) AS ingresos_mes_mxn,
    COUNT(DISTINCT f.fecha) AS dias_con_operacion,
    CASE
        WHEN COUNT(DISTINCT f.fecha) = 0 THEN NULL
        ELSE ROUND(SUM(v.importe_total) / COUNT(DISTINCT f.fecha), 2)
    END AS ingreso_promedio_diario_mxn,
    CASE
        WHEN COUNT(DISTINCT f.fecha) = 0 THEN 'No calculable'
        ELSE TO_CHAR(ROUND(SUM(v.importe_total) / COUNT(DISTINCT f.fecha), 2), 'FM999,999.00')
    END AS estado_kpi03
FROM hechos_ventas v
JOIN dim_fecha f ON v.id_fecha = f.id_fecha
GROUP BY f.anio, f.mes, f.nombre_mes
ORDER BY f.anio, f.mes;

-- KPI04: Participacion de ingresos de servicios y productos (%) -> P04
WITH totales AS (
    SELECT SUM(importe_total) AS gran_total
    FROM hechos_ventas
)
SELECT
    p.tipo,
    COUNT(v.id_venta) AS operaciones,
    ROUND(SUM(v.importe_total), 2) AS ingresos_tipo_mxn,
    CASE
        WHEN t.gran_total IS NULL OR t.gran_total = 0 THEN NULL
        ELSE ROUND((SUM(v.importe_total) / t.gran_total) * 100, 2)
    END AS participacion_porcentual
FROM hechos_ventas v
JOIN dim_producto p ON v.id_producto = p.id_producto
CROSS JOIN totales t
GROUP BY p.tipo, t.gran_total
ORDER BY ingresos_tipo_mxn DESC;

-- KPI05: Operaciones por servicio -> P05
SELECT
    p.id_producto,
    p.nombre_servicio,
    COUNT(v.id_venta) AS total_operaciones,
    SUM(v.cantidad) AS total_paginas_o_unidades,
    ROUND(SUM(v.importe_total), 2) AS ingresos_simulados_mxn
FROM (
    SELECT id_producto, nombre_producto AS nombre_servicio, tipo
    FROM dim_producto
    WHERE LOWER(tipo) = 'servicio'
) p
LEFT JOIN hechos_ventas v ON v.id_producto = p.id_producto
GROUP BY p.id_producto, p.nombre_servicio
ORDER BY total_operaciones DESC;

-- KPI06: Consumo estimado de papel blanco (Hojas) -> P07 y P08
SELECT
    m.tamano_papel,
    f.anio,
    f.mes,
    f.nombre_mes,
    f.temporada,
    SUM(v.hojas_consumidas) AS total_hojas_consumidas,
    ROUND(SUM(v.hojas_consumidas) / 500.0, 2) AS paquetes_500_equivalentes
FROM hechos_ventas v
JOIN dim_modalidad m ON v.id_modalidad = m.id_modalidad
JOIN dim_fecha f ON v.id_fecha = f.id_fecha
WHERE m.tamano_papel IN ('Carta', 'Oficio')
  AND v.hojas_consumidas IS NOT NULL
GROUP BY m.tamano_papel, f.anio, f.mes, f.nombre_mes, f.temporada
ORDER BY m.tamano_papel, f.anio, f.mes;
