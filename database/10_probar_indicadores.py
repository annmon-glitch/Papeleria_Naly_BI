import csv
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import getpass
import psycopg

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "pruebas" / "semana_6"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def r2(val):
    return Decimal(str(val)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def main():
    password = getpass.getpass("Introduce la contrasena de PostgreSQL: ")
    conn_str = f"host=localhost port=5432 dbname=papeleria_naly_bi user=postgres password={password}"

    resultados_pruebas = []

    with psycopg.connect(conn_str) as conn:
        with conn.cursor() as cur:
            # T01 (KPI01): Muestra manual Sep 2025 - Categoria Papel
            cur.execute("""
                SELECT v.importe_total
                FROM hechos_ventas v
                JOIN dim_producto p ON v.id_producto = p.id_producto
                JOIN dim_fecha f ON v.id_fecha = f.id_fecha
                WHERE p.nombre_categoria = 'Papel' AND f.anio = 2025 AND f.mes = 9
            """)
            manual_kpi01 = r2(sum(row[0] for row in cur.fetchall()))

            cur.execute("""
                SELECT COALESCE(ROUND(SUM(v.importe_total), 2), 0.00)
                FROM hechos_ventas v
                JOIN dim_producto p ON v.id_producto = p.id_producto
                JOIN dim_fecha f ON v.id_fecha = f.id_fecha
                WHERE p.nombre_categoria = 'Papel' AND f.anio = 2025 AND f.mes = 9
            """)
            sistema_kpi01 = cur.fetchone()[0]
            resultados_pruebas.append({
                "id_prueba": "T01", "kpi": "KPI01 - Ingresos por categoria",
                "tipo_prueba": "Muestra manual (Sep 2025 - Papel)",
                "esperado": str(manual_kpi01), "obtenido": str(sistema_kpi01),
                "diferencia": str(manual_kpi01 - sistema_kpi01),
                "estado": "APROBADA" if manual_kpi01 == sistema_kpi01 else "FALLIDA"
            })

            # T02 (KPI02): Muestra manual Oct 2025 - Producto P008
            cur.execute("""
                SELECT v.cantidad
                FROM hechos_ventas v
                JOIN dim_fecha f ON v.id_fecha = f.id_fecha
                WHERE v.id_producto = 'P008' AND f.anio = 2025 AND f.mes = 10
            """)
            manual_kpi02 = sum(row[0] for row in cur.fetchall())

            cur.execute("""
                SELECT COALESCE(SUM(v.cantidad), 0)
                FROM hechos_ventas v
                JOIN dim_fecha f ON v.id_fecha = f.id_fecha
                WHERE v.id_producto = 'P008' AND f.anio = 2025 AND f.mes = 10
            """)
            sistema_kpi02 = cur.fetchone()[0]
            resultados_pruebas.append({
                "id_prueba": "T02", "kpi": "KPI02 - Unidades vendidas",
                "tipo_prueba": "Muestra manual (Oct 2025 - P008)",
                "esperado": str(manual_kpi02), "obtenido": str(sistema_kpi02),
                "diferencia": str(manual_kpi02 - sistema_kpi02),
                "estado": "APROBADA" if manual_kpi02 == sistema_kpi02 else "FALLIDA"
            })

            # T03 (KPI03): Muestra manual Sep 2025 (31347.80 / 26 dias)
            cur.execute("""
                SELECT f.fecha, v.importe_total
                FROM hechos_ventas v
                JOIN dim_fecha f ON v.id_fecha = f.id_fecha
                WHERE f.anio = 2025 AND f.mes = 9
            """)
            rows_t03 = cur.fetchall()
            manual_kpi03 = r2(sum(r[1] for r in rows_t03) / len(set(r[0] for r in rows_t03)))

            cur.execute("""
                SELECT ROUND(SUM(v.importe_total) / COUNT(DISTINCT f.fecha), 2)
                FROM hechos_ventas v
                JOIN dim_fecha f ON v.id_fecha = f.id_fecha
                WHERE f.anio = 2025 AND f.mes = 9
            """)
            sistema_kpi03 = cur.fetchone()[0]
            resultados_pruebas.append({
                "id_prueba": "T03", "kpi": "KPI03 - Ingreso promedio diario",
                "tipo_prueba": "Muestra manual (Sep 2025: 31347.80 / 26 dias)",
                "esperado": str(manual_kpi03), "obtenido": str(sistema_kpi03),
                "diferencia": str(manual_kpi03 - sistema_kpi03),
                "estado": "APROBADA" if manual_kpi03 == sistema_kpi03 else "FALLIDA"
            })

            # T04 (KPI04): Participacion Servicios vs Productos = 100.00%
            cur.execute("""
                WITH tot AS (SELECT SUM(importe_total) AS g FROM hechos_ventas)
                SELECT p.tipo, ROUND((SUM(v.importe_total) / t.g) * 100, 2)
                FROM hechos_ventas v
                JOIN dim_producto p ON v.id_producto = p.id_producto
                CROSS JOIN tot t
                GROUP BY p.tipo, t.g
            """)
            suma_pct = sum(r[1] for r in cur.fetchall())
            resultados_pruebas.append({
                "id_prueba": "T04", "kpi": "KPI04 - Participacion ingresos",
                "tipo_prueba": "Suma participaciones Productos + Servicios",
                "esperado": "100.00", "obtenido": str(suma_pct),
                "diferencia": str(Decimal("100.00") - suma_pct),
                "estado": "APROBADA" if suma_pct == Decimal("100.00") else "FALLIDA"
            })

            # T05 (KPI05): Conteo operaciones S001 Ago 2026
            cur.execute("""
                SELECT v.id_venta FROM hechos_ventas v
                JOIN dim_fecha f ON v.id_fecha = f.id_fecha
                WHERE v.id_producto = 'S001' AND f.anio = 2026 AND f.mes = 8
            """)
            manual_kpi05 = len(cur.fetchall())

            cur.execute("""
                SELECT COUNT(v.id_venta) FROM hechos_ventas v
                JOIN dim_fecha f ON v.id_fecha = f.id_fecha
                WHERE v.id_producto = 'S001' AND f.anio = 2026 AND f.mes = 8
            """)
            sistema_kpi05 = cur.fetchone()[0]
            resultados_pruebas.append({
                "id_prueba": "T05", "kpi": "KPI05 - Operaciones por servicio",
                "tipo_prueba": "Muestra manual (Conteo S001 Ago 2026)",
                "esperado": str(manual_kpi05), "obtenido": str(sistema_kpi05),
                "diferencia": str(manual_kpi05 - sistema_kpi05),
                "estado": "APROBADA" if manual_kpi05 == sistema_kpi05 else "FALLIDA"
            })

            # T06 (KPI06): Consumo hojas Carta Sep 2025
            cur.execute("""
                SELECT v.hojas_consumidas FROM hechos_ventas v
                JOIN dim_modalidad m ON v.id_modalidad = m.id_modalidad
                JOIN dim_fecha f ON v.id_fecha = f.id_fecha
                WHERE m.tamano_papel = 'Carta' AND f.anio = 2025 AND f.mes = 9
                  AND v.hojas_consumidas IS NOT NULL
            """)
            manual_kpi06 = sum(r[0] for r in cur.fetchall())

            cur.execute("""
                SELECT COALESCE(SUM(v.hojas_consumidas), 0) FROM hechos_ventas v
                JOIN dim_modalidad m ON v.id_modalidad = m.id_modalidad
                JOIN dim_fecha f ON v.id_fecha = f.id_fecha
                WHERE m.tamano_papel = 'Carta' AND f.anio = 2025 AND f.mes = 9
            """)
            sistema_kpi06 = cur.fetchone()[0]
            resultados_pruebas.append({
                "id_prueba": "T06", "kpi": "KPI06 - Consumo papel blanco",
                "tipo_prueba": "Muestra manual (Hojas Carta Sep 2025)",
                "esperado": str(manual_kpi06), "obtenido": str(sistema_kpi06),
                "diferencia": str(manual_kpi06 - sistema_kpi06),
                "estado": "APROBADA" if manual_kpi06 == sistema_kpi06 else "FALLIDA"
            })

            # CL01: Ausencia de datos
            cur.execute("""
                SELECT CASE WHEN COUNT(v.id_venta) = 0 THEN 'Sin datos'
                            ELSE TO_CHAR(ROUND(SUM(v.importe_total), 2), 'FM999,999.00') END
                FROM hechos_ventas v
                JOIN dim_producto p ON v.id_producto = p.id_producto
                WHERE p.nombre_categoria = 'Categoria_Inexistente'
            """)
            cl01_res = cur.fetchone()[0]
            resultados_pruebas.append({
                "id_prueba": "CL01", "kpi": "KPI01 (Caso Limite 1)",
                "tipo_prueba": "Ausencia de datos (categoria inexistente)",
                "esperado": "Sin datos", "obtenido": cl01_res, "diferencia": "0",
                "estado": "APROBADA" if cl01_res == "Sin datos" else "FALLIDA"
            })

            # CL02: Denominador cero
            cur.execute("""
                SELECT CASE WHEN COUNT(DISTINCT f.fecha) = 0 THEN 'No calculable'
                            ELSE TO_CHAR(ROUND(SUM(v.importe_total) / COUNT(DISTINCT f.fecha), 2), 'FM999,999.00') END
                FROM hechos_ventas v
                JOIN dim_fecha f ON v.id_fecha = f.id_fecha
                WHERE f.es_dia_operativo = FALSE
            """)
            cl02_res = cur.fetchone()[0]
            resultados_pruebas.append({
                "id_prueba": "CL02", "kpi": "KPI03 y KPI04 (Caso Limite 2)",
                "tipo_prueba": "Denominador cero (dias no operativos)",
                "esperado": "No calculable", "obtenido": cl02_res, "diferencia": "0",
                "estado": "APROBADA" if cl02_res == "No calculable" else "FALLIDA"
            })

            # CL03: Filtros combinados
            cur.execute("""
                SELECT COUNT(v.id_venta), COALESCE(SUM(v.hojas_consumidas), 0)
                FROM hechos_ventas v
                JOIN dim_fecha f ON v.id_fecha = f.id_fecha
                JOIN dim_modalidad m ON v.id_modalidad = m.id_modalidad
                JOIN dim_producto p ON v.id_producto = p.id_producto
                WHERE f.anio = 2026 AND f.mes = 8
                  AND m.tamano_papel = 'Oficio'
                  AND p.nombre_categoria = 'Centro de copiado'
            """)
            cl03_cnt, cl03_hojas = cur.fetchone()

            cur.execute("""
                SELECT COUNT(*), COALESCE(SUM(hojas_consumidas), 0)
                FROM hechos_ventas
                WHERE id_fecha IN (SELECT id_fecha FROM dim_fecha WHERE anio = 2026 AND mes = 8)
                  AND id_modalidad IN (SELECT id_modalidad FROM dim_modalidad WHERE tamano_papel = 'Oficio')
                  AND id_producto IN (SELECT id_producto FROM dim_producto WHERE nombre_categoria = 'Centro de copiado')
            """)
            exp_cnt, exp_hojas = cur.fetchone()
            resultados_pruebas.append({
                "id_prueba": "CL03", "kpi": "KPI06 (Caso Limite 3)",
                "tipo_prueba": "Filtros combinados (Ago 2026 + Oficio + Copiado)",
                "esperado": f"{exp_cnt} ops / {exp_hojas} hojas",
                "obtenido": f"{cl03_cnt} ops / {cl03_hojas} hojas",
                "diferencia": f"{exp_cnt - cl03_cnt} ops / {exp_hojas - cl03_hojas} hojas",
                "estado": "APROBADA" if (exp_cnt == cl03_cnt and exp_hojas == cl03_hojas) else "FALLIDA"
            })

    out_csv = OUT_DIR / "resultados_pruebas_indicadores.csv"
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=resultados_pruebas[0].keys())
        writer.writeheader()
        writer.writerows(resultados_pruebas)

    print("\n=== RESUMEN DE PRUEBAS SEMANA 6 ===")
    for r in resultados_pruebas:
        print(f"{r['id_prueba']} | {r['kpi']} | Esperado: {r['esperado']} | Obtenido: {r['obtenido']} | {r['estado']}")
    print(f"\nArchivo guardado en: {out_csv}")


if __name__ == "__main__":
    main()
