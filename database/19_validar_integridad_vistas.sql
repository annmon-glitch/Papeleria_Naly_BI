SELECT
    COUNT(*) AS registros,
    COUNT(*) - COUNT(DISTINCT v.id_venta)
        AS duplicados,
    COUNT(*) FILTER (
        WHERE f.id_fecha IS NULL
    ) AS fechas_sin_correspondencia,
    COUNT(*) FILTER (
        WHERE p.id_producto IS NULL
    ) AS productos_sin_correspondencia,
    COUNT(*) FILTER (
        WHERE h.id_hora IS NULL
    ) AS horas_sin_correspondencia,
    COUNT(*) FILTER (
        WHERE m.id_modalidad IS NULL
    ) AS modalidades_sin_correspondencia
FROM hechos_ventas v
LEFT JOIN dim_fecha f
    ON v.id_fecha = f.id_fecha
LEFT JOIN dim_producto p
    ON v.id_producto = p.id_producto
LEFT JOIN dim_hora h
    ON v.id_hora = h.id_hora
LEFT JOIN dim_modalidad m
    ON v.id_modalidad = m.id_modalidad;