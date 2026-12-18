BEGIN;

-- 1. Proteger la base original
DO $$
BEGIN
    IF current_database() <> 'papeleria_naly_3fn' THEN
        RAISE EXCEPTION 'Base de datos incorrecta';
    END IF;
END $$;

-- 2. Verificar los valores antes de eliminarlos
DO $$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM detalle_venta d
        JOIN vw_ventas_calculadas v
            ON d.id_venta = v.id_venta
        WHERE d.hojas_consumidas
            IS DISTINCT FROM v.hojas_consumidas
        OR d.costo_papel_total
            IS DISTINCT FROM v.costo_papel_total
    ) THEN
        RAISE EXCEPTION 'Existen diferencias';
    END IF;
END $$;

-- 3. Exigir costo de papel para el copiado
ALTER TABLE detalle_venta
ADD CONSTRAINT chk_costo_papel_aplicable
CHECK (
    (id_producto = 'S001'
        AND id_costo_papel IS NOT NULL)
    OR
    (id_producto <> 'S001'
        AND id_costo_papel IS NULL)
);

-- 4. Verificar correspondencia del papel
CREATE FUNCTION validar_costo_papel()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    IF NEW.id_producto = 'S001' THEN
        IF NOT EXISTS (
            SELECT 1
            FROM modalidades m
            JOIN costos_papel c
                ON m.tamano_papel = c.tamano_papel
            WHERE m.id_modalidad = NEW.id_modalidad
            AND c.id_costo_papel = NEW.id_costo_papel
            AND m.tamano_papel IN ('Carta', 'Oficio')
            AND m.modalidad_impresion IN (
                'Una cara', 'Doble cara'
            )
        ) THEN
            RAISE EXCEPTION
                'Modalidad o costo de papel incompatible';
        END IF;
    END IF;

    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_validar_costo_papel
BEFORE INSERT OR UPDATE
ON detalle_venta
FOR EACH ROW
EXECUTE FUNCTION validar_costo_papel();

-- 5. Proteger los costos historicos
CREATE FUNCTION proteger_catalogo_historico()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    RAISE EXCEPTION
        'Registro historico inmutable: cree uno nuevo';
END;
$$;

CREATE TRIGGER trg_proteger_costos_papel
BEFORE UPDATE OR DELETE
ON costos_papel
FOR EACH ROW
EXECUTE FUNCTION proteger_catalogo_historico();

CREATE TRIGGER trg_proteger_modalidades
BEFORE UPDATE OR DELETE
ON modalidades
FOR EACH ROW
EXECUTE FUNCTION proteger_catalogo_historico();

-- 6. Eliminar atributos calculados
ALTER TABLE detalle_venta
DROP COLUMN hojas_consumidas,
DROP COLUMN costo_papel_total;

-- 7. Validacion final
DO $$
BEGIN
    IF (SELECT COUNT(*)
        FROM vw_ventas_calculadas) <> 16307

    OR (SELECT SUM(importe_total)
        FROM vw_ventas_calculadas) <> 276631.35

    OR (SELECT SUM(hojas_consumidas)
        FROM vw_ventas_calculadas) <> 221514

    THEN
        RAISE EXCEPTION
            'Los indicadores no coinciden';
    END IF;
END $$;

COMMIT;

-- 8. Consultar estructura fisica definitiva
SELECT
    column_name,
    data_type
FROM information_schema.columns
WHERE table_schema = 'public'
AND table_name = 'detalle_venta'
ORDER BY ordinal_position;