BEGIN;

DO $$
BEGIN
    IF current_database() <> 'papeleria_naly_3fn' THEN
        RAISE EXCEPTION 'Base de datos incorrecta';
    END IF;
END $$;

CREATE VIEW vw_ventas_calculadas AS

WITH ventas_base AS (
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
        ) AS importe_total,

        ROUND(
            d.cantidad * d.costo_unitario, 2
        ) AS costo_total,

        m.modalidad_impresion,
        m.tamano_papel,

        CASE
            WHEN d.id_producto = 'S001'
                AND m.modalidad_impresion = 'Doble cara'
                THEN (d.cantidad + 1) / 2

            WHEN d.id_producto IN (
                'S001', 'P008', 'P009', 'P012'
            )
                THEN d.cantidad

            ELSE 0
        END AS hojas_consumidas,

        cp.costo_por_hoja,
        d.costo_toner_total,
        d.origen_dato

    FROM detalle_venta d

    JOIN tickets t
        ON d.id_ticket = t.id_ticket

    JOIN modalidades m
        ON d.id_modalidad = m.id_modalidad

    LEFT JOIN costos_papel cp
        ON d.id_costo_papel = cp.id_costo_papel
)

SELECT
    id_venta,
    id_ticket,
    fecha,
    hora,
    id_producto,
    id_modalidad,
    cantidad,
    precio_unitario,
    descuento,
    costo_unitario,
    importe_total,
    costo_total,

    importe_total - costo_total AS utilidad_bruta,

    modalidad_impresion,
    tamano_papel,
    hojas_consumidas,

    CASE
        WHEN id_producto = 'S001'
            THEN ROUND(
                hojas_consumidas * costo_por_hoja, 4
            )

        WHEN id_producto IN (
            'P008', 'P009', 'P012'
        )
            THEN costo_total

        ELSE NULL
    END AS costo_papel_total,

    costo_toner_total,
    origen_dato

FROM ventas_base;

-- Validar los valores reconstruidos
DO $$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM detalle_venta d
        JOIN vw_ventas_calculadas v
            ON d.id_venta = v.id_venta
        WHERE
            d.hojas_consumidas
                IS DISTINCT FROM v.hojas_consumidas
            OR d.costo_papel_total
                IS DISTINCT FROM v.costo_papel_total
    ) THEN
        RAISE EXCEPTION 'Diferencias en valores calculados';
    END IF;
END $$;

COMMIT;

-- Comprobar indicadores
SELECT
    COUNT(*) AS registros,
    COUNT(DISTINCT id_ticket) AS tickets,
    SUM(importe_total) AS ingresos,
    SUM(hojas_consumidas) AS hojas_totales,

    SUM(hojas_consumidas) FILTER (
        WHERE tamano_papel IN ('Carta', 'Oficio')
    ) AS hojas_blancas,

    COUNT(*) FILTER (
        WHERE costo_total IS NULL
    ) AS costos_incompletos

FROM vw_ventas_calculadas;