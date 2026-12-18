BEGIN;

DO $$
BEGIN
    IF current_database() <> 'papeleria_naly_3fn' THEN
        RAISE EXCEPTION 'Base de datos incorrecta';
    END IF;
END $$;

-- 1. Dimension producto
CREATE VIEW dim_producto AS
SELECT
    p.id_producto,
    p.nombre_producto,
    c.id_categoria,
    c.nombre_categoria,
    c.tipo,
    p.unidad_medida,
    p.precio_base,
    p.costo_unitario,
    tp.control_inventario
FROM productos p
JOIN categorias c
    ON p.id_categoria = c.id_categoria
JOIN tipos_producto tp
    ON c.tipo = tp.tipo;

-- 2. Dimension fecha
CREATE VIEW dim_fecha AS
SELECT
    TO_CHAR(f.fecha, 'YYYYMMDD')::INTEGER AS id_fecha,
    f.fecha,
    EXTRACT(YEAR FROM f.fecha)::SMALLINT AS anio,

    CASE
        WHEN EXTRACT(MONTH FROM f.fecha) <= 6
        THEN 1 ELSE 2
    END::SMALLINT AS semestre,

    EXTRACT(QUARTER FROM f.fecha)::SMALLINT
        AS trimestre,

    EXTRACT(MONTH FROM f.fecha)::SMALLINT AS mes,

    (ARRAY[
        'Enero', 'Febrero', 'Marzo', 'Abril',
        'Mayo', 'Junio', 'Julio', 'Agosto',
        'Septiembre', 'Octubre', 'Noviembre',
        'Diciembre'
    ])[EXTRACT(MONTH FROM f.fecha)::INTEGER]
        ::VARCHAR(20) AS nombre_mes,

    EXTRACT(DAY FROM f.fecha)::SMALLINT AS dia,

    EXTRACT(ISODOW FROM f.fecha)::SMALLINT
        AS dia_semana,

    (ARRAY[
        'Lunes', 'Martes', 'Miercoles',
        'Jueves', 'Viernes', 'Sabado', 'Domingo'
    ])[EXTRACT(ISODOW FROM f.fecha)::INTEGER]
        ::VARCHAR(20) AS nombre_dia,

    CASE
        WHEN EXTRACT(MONTH FROM f.fecha)
            IN (2, 7, 8, 9, 10, 11)
        THEN 'Mayor demanda'
        ELSE 'Demanda normal'
    END::VARCHAR(30) AS temporada,

    EXTRACT(ISODOW FROM f.fecha) <> 7
        AS es_dia_operativo

FROM (
    SELECT fecha::DATE AS fecha
    FROM GENERATE_SERIES(
        TIMESTAMP '2025-09-01',
        TIMESTAMP '2026-08-31',
        INTERVAL '1 day'
    ) AS g(fecha)
) f;

-- 3. Dimension hora
CREATE VIEW dim_hora AS
SELECT DISTINCT
    TO_CHAR(hora, 'HH24MISS')::INTEGER AS id_hora,
    hora,

    EXTRACT(HOUR FROM hora)::SMALLINT
        AS hora_del_dia,

    EXTRACT(MINUTE FROM hora)::SMALLINT
        AS minuto,

    EXTRACT(SECOND FROM hora)::SMALLINT
        AS segundo,

    CASE
        WHEN EXTRACT(HOUR FROM hora) < 12
            THEN 'Manana'
        WHEN EXTRACT(HOUR FROM hora) < 17
            THEN 'Tarde'
        ELSE 'Cierre'
    END::VARCHAR(30) AS franja_horaria

FROM tickets;

-- 4. Dimension modalidad
CREATE VIEW dim_modalidad AS
SELECT
    id_modalidad,
    modalidad_impresion,
    tamano_papel
FROM modalidades;

-- 5. Vista de hechos
CREATE VIEW hechos_ventas AS
SELECT
    id_venta,
    id_ticket,

    TO_CHAR(fecha, 'YYYYMMDD')::INTEGER
        AS id_fecha,

    id_producto,

    TO_CHAR(hora, 'HH24MISS')::INTEGER
        AS id_hora,

    id_modalidad,
    cantidad,
    precio_unitario,
    descuento,
    costo_unitario,
    importe_total::NUMERIC(14,2),
    costo_total::NUMERIC(14,2),
    utilidad_bruta::NUMERIC(14,2),
    hojas_consumidas,
    costo_papel_total::NUMERIC(14,4),
    costo_toner_total,
    origen_dato

FROM vw_ventas_calculadas;

COMMIT;

-- 6. Verificar las vistas
SELECT 'dim_fecha' AS vista,
    COUNT(*) AS registros FROM dim_fecha

UNION ALL

SELECT 'dim_producto',
    COUNT(*) FROM dim_producto

UNION ALL

SELECT 'dim_hora',
    COUNT(*) FROM dim_hora

UNION ALL

SELECT 'dim_modalidad',
    COUNT(*) FROM dim_modalidad

UNION ALL

SELECT 'hechos_ventas',
    COUNT(*) FROM hechos_ventas;