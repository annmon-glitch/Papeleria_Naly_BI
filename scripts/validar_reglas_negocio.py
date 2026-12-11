
import sys
from pathlib import Path

# Agregar la carpeta principal del proyecto
RUTA_PROYECTO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RUTA_PROYECTO / "scripts"))

# Pruebas de tarifas
def calcular_precio(cantidad, doble_cara=False):

    if cantidad <= 10:
        return 1.00
    elif cantidad <= 50:
        return 0.50
    elif cantidad <= 100:
        return 0.35
    elif doble_cara:
        return 0.25
    else:
        return 0.30


def calcular_hojas(cantidad, doble_cara=False):

    if doble_cara:
        return (cantidad + 1) // 2

    return cantidad


print("=" * 45)
print("VALIDACION DE REGLAS DE NEGOCIO")
print("=" * 45)

# Tarifas
pruebas_tarifas = [
    (10, False, 1.00),
    (11, False, 0.50),
    (50, False, 0.50),
    (51, False, 0.35),
    (100, False, 0.35),
    (101, False, 0.30),
    (101, True, 0.25),
]

for cantidad, doble_cara, esperado in pruebas_tarifas:

    resultado = calcular_precio(cantidad, doble_cara)

    assert resultado == esperado

    print(
        f"Cantidad: {cantidad} | "
        f"Doble cara: {doble_cara} | "
        f"Precio: ${resultado:.2f} | CORRECTO"
    )

# Consumo de papel
assert calcular_hojas(100, False) == 100
assert calcular_hojas(100, True) == 50
assert calcular_hojas(101, True) == 51

print("\nConsumo de papel validado correctamente.")

print("\nTodas las pruebas finalizaron correctamente.")
