BEGIN;

-- 1. Proteger la base original
DO $$
BEGIN
    IF current_database() <> 'papeleria_naly_3fn' THEN
        RAISE EXCEPTION 'Base de datos incorrecta';
    END IF;
END $$;

-- 2. Verificar dependencias funcionales
DO $$
BEGIN
    IF EXISTS (
        SELECT id_categoria
        FROM productos
        GROUP BY id_categoria
        HAVING COUNT(DISTINCT tipo) > 1
    ) THEN
        RAISE EXCEPTION 'Categorias con tipos diferentes';
    END IF;

    IF EXISTS (
        SELECT tipo
        FROM productos
        GROUP BY tipo
        HAVING COUNT(DISTINCT control_inventario) > 1
    ) THEN
        RAISE EXCEPTION 'Control de inventario inconsistente';
    END IF;
END $$;

-- 3. Crear catalogo de tipos
CREATE TABLE tipos_producto (
    tipo VARCHAR(30) PRIMARY KEY,
    control_inventario BOOLEAN NOT NULL
);

INSERT INTO tipos_producto (
    tipo,
    control_inventario
)
SELECT DISTINCT
    tipo,
    control_inventario
FROM productos;

-- 4. Incorporar el tipo en categorias
ALTER TABLE categorias
ADD COLUMN tipo VARCHAR(30);

UPDATE categorias c
SET tipo = p.tipo
FROM (
    SELECT DISTINCT id_categoria, tipo
    FROM productos
) p
WHERE c.id_categoria = p.id_categoria;

ALTER TABLE categorias
ALTER COLUMN tipo SET NOT NULL;

ALTER TABLE categorias
ADD CONSTRAINT fk_categoria_tipo
FOREIGN KEY (tipo)
REFERENCES tipos_producto(tipo);

-- 5. Eliminar atributos redundantes
ALTER TABLE productos
DROP COLUMN tipo,
DROP COLUMN control_inventario;

-- 6. Documentar las relaciones
COMMENT ON TABLE tipos_producto IS
'Clasificacion de productos y servicios y politica de inventario';

COMMENT ON COLUMN categorias.tipo IS
'Tipo asociado a la categoria';

-- 7. Validar que se conservaron los registros
DO $$
BEGIN
    IF (SELECT COUNT(*) FROM productos) <> 15
        OR (SELECT COUNT(*) FROM categorias) <> 6
        OR (SELECT COUNT(*) FROM tipos_producto) <> 2
        OR (SELECT COUNT(*) FROM tickets) <> 11503
        OR (SELECT COUNT(*) FROM detalle_venta) <> 16307
    THEN
        RAISE EXCEPTION 'Diferencia en los registros';
    END IF;
END $$;

COMMIT;

-- 8. Verificar el catalogo normalizado
SELECT
    p.id_producto,
    p.nombre_producto,
    c.nombre_categoria,
    t.tipo,
    t.control_inventario
FROM productos p
JOIN categorias c
    ON p.id_categoria = c.id_categoria
JOIN tipos_producto t
    ON c.tipo = t.tipo
ORDER BY p.id_producto;