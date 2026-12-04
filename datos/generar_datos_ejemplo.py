"""Genera un Excel de ensayos ficticios para probar el agente.

Uso: python datos/generar_datos_ejemplo.py
Crea datos/ensayos_ejemplo.xlsx con tres mezclas; una de ellas incluye
resultados bajos para que el informe muestre incumplimientos.
"""

from pathlib import Path

import numpy as np
import pandas as pd

SEMILLA = 7
MEZCLAS = [
    # (nombre, f'c MPa, media real a 28 d, desviación, elementos)
    ("C21-Losas", 21.0, 25.5, 1.8, ["Losa N1", "Losa N2", "Losa N3"]),
    ("C28-Columnas", 28.0, 30.2, 2.6, ["Columna C-1", "Columna C-3", "Columna C-5"]),
    ("C35-Pilotes", 35.0, 35.8, 3.4, ["Pilote P-2", "Pilote P-4"]),
]


def generar(n_por_mezcla: int = 15) -> pd.DataFrame:
    rng = np.random.default_rng(SEMILLA)
    filas = []
    for nombre, fc, media, desv, elementos in MEZCLAS:
        fechas = pd.date_range("2025-08-04", periods=n_por_mezcla, freq="3D")
        for i, fecha in enumerate(fechas):
            r28 = rng.normal(media, desv)
            if nombre.startswith("C35") and i in (6, 7):
                r28 = fc - rng.uniform(3.8, 5.0)  # caso de incumplimiento intencional
            elemento = elementos[i % len(elementos)]
            base = f"{nombre.split('-')[0]}-{i + 1:02d}"
            filas.append([f"{base}-7", elemento, nombre, fecha, 7, fc, round(r28 * rng.uniform(0.64, 0.72), 1)])
            filas.append([f"{base}-28", elemento, nombre, fecha, 28, fc, round(r28, 1)])
    return pd.DataFrame(
        filas,
        columns=["muestra", "elemento", "mezcla", "fecha_vaciado", "edad_dias", "fc_especificado_mpa", "resistencia_mpa"],
    )


if __name__ == "__main__":
    salida = Path(__file__).parent / "ensayos_ejemplo.xlsx"
    generar().to_excel(salida, index=False)
    print(f"Datos de ejemplo guardados en {salida}")
