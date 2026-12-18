SELECT
    COUNT(*) AS registros,
    COUNT(DISTINCT v.id_ticket) AS tickets,
    SUM(v.importe_total) AS ingresos,
    SUM(v.hojas_consumidas) AS hojas_totales,
    SUM(v.hojas_consumidas) FILTER (
        WHERE m.tamano_papel IN ('Carta', 'Oficio')
    ) AS hojas_blancas,
    COUNT(*) FILTER (
        WHERE v.costo_total IS NULL
    ) AS costos_incompletos
FROM hechos_ventas v
JOIN dim_modalidad m
    ON v.id_modalidad = m.id_modalidad;