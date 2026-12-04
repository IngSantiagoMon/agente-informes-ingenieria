"""Gráficas del informe."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from .analisis import ResultadoAnalisis, limite_individual  # noqa: E402

COLOR_OK = "#2e7d32"
COLOR_FALLA = "#c62828"
COLOR_FC = "#37474f"


def grafica_promedios(res: ResultadoAnalisis, salida: Path) -> Path:
    """Barras de resistencia promedio por mezcla frente a f'c."""
    fig, ax = plt.subplots(figsize=(7, 3.8), dpi=150)
    nombres = [m.mezcla for m in res.mezclas]
    promedios = [m.promedio for m in res.mezclas]
    colores = [COLOR_OK if m.cumple else COLOR_FALLA for m in res.mezclas]
    barras = ax.bar(nombres, promedios, color=colores, width=0.55)
    for i, m in enumerate(res.mezclas):
        ax.hlines(m.fc, i - 0.35, i + 0.35, colors=COLOR_FC, linestyles="--", linewidth=1.5)
        ax.text(i + 0.37, m.fc, f"f'c {m.fc:.0f}", va="center", fontsize=8, color=COLOR_FC)
    ax.bar_label(barras, fmt="%.1f", fontsize=8, padding=2)
    ax.set_ylabel("Resistencia promedio (MPa)")
    ax.set_title(f"Resistencia promedio a {res.edad_diseno} días por mezcla")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(salida)
    plt.close(fig)
    return salida


def grafica_tendencia(df: pd.DataFrame, res: ResultadoAnalisis, mezcla: str, salida: Path) -> Path:
    """Ensayos individuales en el tiempo con promedio móvil de 3 y límites."""
    datos = df[(df["mezcla"] == mezcla) & (df["edad_dias"] == res.edad_diseno)].sort_values(
        ["fecha_vaciado", "muestra"]
    )
    fc = float(datos["fc_especificado_mpa"].iloc[0])
    lim = limite_individual(fc)
    x = range(1, len(datos) + 1)

    fig, ax = plt.subplots(figsize=(7, 3.6), dpi=150)
    colores = [COLOR_FALLA if v < lim else "#1565c0" for v in datos["resistencia_mpa"]]
    ax.scatter(x, datos["resistencia_mpa"], c=colores, s=22, zorder=3, label="Ensayo individual")
    ax.plot(x, datos["resistencia_mpa"].rolling(3).mean(), color="#ef6c00", linewidth=1.8,
            label="Promedio de 3 consecutivos")
    ax.axhline(fc, color=COLOR_FC, linestyle="--", linewidth=1.2, label=f"f'c = {fc:.0f} MPa")
    ax.axhline(lim, color=COLOR_FALLA, linestyle=":", linewidth=1.2, label=f"Límite individual = {lim:.1f} MPa")
    ax.set_xlabel("Ensayo (orden cronológico)")
    ax.set_ylabel("Resistencia (MPa)")
    ax.set_title(f"Mezcla {mezcla}: control de resistencia")
    ax.legend(fontsize=7, loc="lower right", frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(salida)
    plt.close(fig)
    return salida
