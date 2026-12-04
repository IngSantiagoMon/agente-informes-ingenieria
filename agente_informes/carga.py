"""Carga y validación de los datos de ensayos."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

COLUMNAS_REQUERIDAS = {
    "muestra": "Identificador de la muestra (cilindro)",
    "elemento": "Elemento estructural (p. ej. Columna C-3)",
    "mezcla": "Tipo de mezcla o diseño",
    "fecha_vaciado": "Fecha de vaciado del concreto",
    "edad_dias": "Edad del cilindro al ensayo (días)",
    "fc_especificado_mpa": "Resistencia especificada f'c (MPa)",
    "resistencia_mpa": "Resistencia obtenida en el ensayo (MPa)",
}


class ErrorDatos(ValueError):
    """Error en el formato o contenido del archivo de entrada."""


def cargar_ensayos(ruta: str | Path, hoja: str | int = 0) -> pd.DataFrame:
    """Lee el archivo Excel o CSV y devuelve un DataFrame limpio y validado."""
    ruta = Path(ruta)
    if not ruta.exists():
        raise ErrorDatos(f"No existe el archivo: {ruta}")

    if ruta.suffix.lower() == ".csv":
        df = pd.read_csv(ruta)
    else:
        df = pd.read_excel(ruta, sheet_name=hoja)

    df.columns = [str(c).strip().lower() for c in df.columns]
    faltantes = [c for c in COLUMNAS_REQUERIDAS if c not in df.columns]
    if faltantes:
        raise ErrorDatos(
            "Faltan columnas en el archivo: " + ", ".join(faltantes)
        )

    df = df[list(COLUMNAS_REQUERIDAS)].copy()
    df["fecha_vaciado"] = pd.to_datetime(df["fecha_vaciado"], errors="coerce")
    for col in ("edad_dias", "fc_especificado_mpa", "resistencia_mpa"):
        df[col] = pd.to_numeric(df[col], errors="coerce")

    invalidas = df[df[["fecha_vaciado", "edad_dias", "fc_especificado_mpa", "resistencia_mpa"]].isna().any(axis=1)]
    if not invalidas.empty:
        raise ErrorDatos(
            f"Hay {len(invalidas)} fila(s) con datos vacíos o no numéricos: "
            + ", ".join(invalidas["muestra"].astype(str).head(10))
        )
    if (df["resistencia_mpa"] <= 0).any():
        raise ErrorDatos("Hay resistencias menores o iguales a cero.")

    return df.sort_values(["mezcla", "fecha_vaciado", "edad_dias", "muestra"]).reset_index(drop=True)
