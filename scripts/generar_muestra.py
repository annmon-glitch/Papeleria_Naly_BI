
import pandas as pd
from pathlib import Path

RUTA = Path(__file__).resolve().parent.parent
DATOS = RUTA / "datos_originales"
SALIDA = RUTA / "muestras"

SALIDA.mkdir(exist_ok=True)

archivos = [
    "categorias.csv",
    "productos.csv",
    "ventas.csv"
]

for archivo in archivos:

    df = pd.read_csv(DATOS / archivo)

    muestra = df.head(10)

    muestra.to_csv(
        SALIDA / f"muestra_{archivo}",
        index=False,
        encoding="utf-8-sig"
    )

    print(f"\nMuestra generada: {archivo}")
    print("Registros:", len(muestra))

print("\nTodas las muestras fueron generadas.")
