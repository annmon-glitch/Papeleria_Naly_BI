
-- ==========================================
-- PROYECTO INTEGRADOR BI - PAPELERIA NALY
-- SEMANA 5: VERIFICACION DE DIEZ REGISTROS
-- ==========================================

-- 1. Seleccion reproducible de diez registros
-- distribuidos a lo largo del conjunto de datos.

WITH muestra AS (
    SELECT
        *,
        ROW_NUMBER() OVER (
            ORDER BY id_venta
        ) AS posicion
    FROM hechos_ventas
)

SELECT
    v.id_venta,
    v.id_ticket,
    f.fecha,
    h.hora,
    p.id_producto,
    p.nombre_producto,
    p.nombre_categoria,
    m.modalidad_impresion,
    m.tamano_papel,
    v.cantidad,
    v.precio_unitario,
    v.descuento,
    v.importe_total,
    v.costo_total,
    v.utilidad_bruta,
    v.hojas_consumidas,
    v.origen_dato
FROM muestra v

JOIN dim_fecha f
    ON v.id_fecha = f.id_fecha

JOIN dim_producto p
    ON v.id_producto = p.id_producto

JOIN dim_hora h
    ON v.id_hora = h.id_hora

JOIN dim_modalidad m
    ON v.id_modalidad = m.id_modalidad

WHERE v.posicion IN (
    1, 1800, 3600, 5400, 7200,
    9000, 10800, 12600, 14400, 16307
)

ORDER BY v.posicion;


-- 2. Comprobacion de los calculos financieros
-- de los mismos diez registros.

WITH muestra AS (
    SELECT
        *,
        ROW_NUMBER() OVER (
            ORDER BY id_venta
        ) AS posicion
    FROM hechos_ventas
)

SELECT
    id_venta,
    cantidad,
    precio_unitario,
    descuento,

    importe_total AS importe_almacenado,

    ROUND(
        cantidad * precio_unitario - descuento,
        2
    ) AS importe_calculado,

    importe_total - ROUND(
        cantidad * precio_unitario - descuento,
        2
    ) AS diferencia,

    CASE
        WHEN ABS(
            importe_total - ROUND(
                cantidad * precio_unitario - descuento,
                2
            )
        ) <= 0.01
        THEN 'CORRECTO'
        ELSE 'ERROR'
    END AS validacion_importe,

    costo_total,
    utilidad_bruta,

    CASE
        WHEN costo_total IS NULL
        THEN 'COSTO INCOMPLETO'

        WHEN ABS(
            utilidad_bruta -
            (importe_total - costo_total)
        ) <= 0.01
        THEN 'CORRECTO'

        ELSE 'ERROR'
    END AS validacion_utilidad

FROM muestra

WHERE posicion IN (
    1, 1800, 3600, 5400, 7200,
    9000, 10800, 12600, 14400, 16307
)

ORDER BY posicion;
