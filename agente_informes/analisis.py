"""Análisis estadístico y criterio de aceptación de la resistencia del concreto.

Criterio de aceptación usado (basado en NSR-10 C.5.6.3.3 / ACI 318), aplicado a
los ensayos a la edad de diseño (28 días por defecto):

a) Cada promedio aritmético de 3 ensayos consecutivos debe ser >= f'c.
b) Ningún ensayo individual puede estar por debajo de:
   - f'c - 3.5 MPa, si f'c <= 35 MPa
   - 0.90 * f'c,    si f'c >  35 MPa

Nota: es una herramienta de apoyo. La evaluación final corresponde al
ingeniero responsable según la norma vigente.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

EDAD_DISENO_DIAS = 28


def limite_individual(fc: float) -> float:
    """Resistencia mínima admisible para un ensayo individual."""
    return fc - 3.5 if fc <= 35 else 0.90 * fc


@dataclass
class ResultadoMezcla:
    mezcla: str
    fc: float
    n_ensayos: int
    promedio: float
    desviacion: float
    coef_variacion: float
    minimo: float
    maximo: float
    pct_sobre_fc: float
    promedios_moviles: list[float] = field(default_factory=list)
    fallas_promedio: list[str] = field(default_factory=list)
    fallas_individuales: list[str] = field(default_factory=list)

    @property
    def cumple(self) -> bool:
        return not self.fallas_promedio and not self.fallas_individuales


@dataclass
class ResultadoAnalisis:
    mezclas: list[ResultadoMezcla]
    ensayos_tempranos: pd.DataFrame
    edad_diseno: int

    @property
    def total_ensayos(self) -> int:
        return sum(m.n_ensayos for m in self.mezclas)

    @property
    def cumple_todo(self) -> bool:
        return all(m.cumple for m in self.mezclas)


def analizar(df: pd.DataFrame, edad_diseno: int = EDAD_DISENO_DIAS) -> ResultadoAnalisis:
    """Evalúa cada mezcla con los ensayos a la edad de diseño."""
    diseno = df[df["edad_dias"] == edad_diseno]
    tempranos = df[df["edad_dias"] < edad_diseno]
    resultados: list[ResultadoMezcla] = []

    for mezcla, grupo in diseno.groupby("mezcla", sort=True):
        grupo = grupo.sort_values(["fecha_vaciado", "muestra"])
        fc = float(grupo["fc_especificado_mpa"].iloc[0])
        r = grupo["resistencia_mpa"].astype(float)
        promedio = float(r.mean())
        desviacion = float(r.std(ddof=1)) if len(r) > 1 else 0.0

        moviles = r.rolling(3).mean().dropna()
        fallas_prom = [
            f"Ensayos {grupo['muestra'].iloc[i - 2]} a {grupo['muestra'].iloc[i]}: "
            f"promedio {valor:.1f} MPa < f'c {fc:.1f} MPa"
            for i, valor in zip(moviles.index.map(grupo.index.get_loc), moviles)
            if valor < fc
        ]
        lim = limite_individual(fc)
        fallas_ind = [
            f"{fila.muestra} ({fila.elemento}): {fila.resistencia_mpa:.1f} MPa < límite {lim:.1f} MPa"
            for fila in grupo.itertuples()
            if fila.resistencia_mpa < lim
        ]

        resultados.append(
            ResultadoMezcla(
                mezcla=str(mezcla),
                fc=fc,
                n_ensayos=len(r),
                promedio=promedio,
                desviacion=desviacion,
                coef_variacion=(desviacion / promedio * 100) if promedio else 0.0,
                minimo=float(r.min()),
                maximo=float(r.max()),
                pct_sobre_fc=float((r >= fc).mean() * 100),
                promedios_moviles=[float(v) for v in moviles],
                fallas_promedio=fallas_prom,
                fallas_individuales=fallas_ind,
            )
        )

    return ResultadoAnalisis(mezclas=resultados, ensayos_tempranos=tempranos, edad_diseno=edad_diseno)


def resumen_texto(res: ResultadoAnalisis) -> str:
    """Resumen estructurado de los resultados, usado como contexto para la IA."""
    lineas = [
        f"Edad de diseño evaluada: {res.edad_diseno} días. Total de ensayos evaluados: {res.total_ensayos}.",
    ]
    for m in res.mezclas:
        lineas.append(
            f"- Mezcla {m.mezcla} (f'c = {m.fc:.1f} MPa): {m.n_ensayos} ensayos, promedio {m.promedio:.1f} MPa, "
            f"desviación {m.desviacion:.2f} MPa, CV {m.coef_variacion:.1f}%, mínimo {m.minimo:.1f}, máximo {m.maximo:.1f}, "
            f"{m.pct_sobre_fc:.0f}% de ensayos >= f'c. Cumple criterio: {'sí' if m.cumple else 'no'}."
        )
        for f in m.fallas_promedio:
            lineas.append(f"  * Falla por promedio de 3 consecutivos: {f}")
        for f in m.fallas_individuales:
            lineas.append(f"  * Falla individual: {f}")
    if not res.ensayos_tempranos.empty:
        t = res.ensayos_tempranos.groupby(["mezcla", "edad_dias"])["resistencia_mpa"].mean()
        lineas.append("Ensayos tempranos (informativos): " + "; ".join(
            f"{mz} a {int(ed)} días: {v:.1f} MPa" for (mz, ed), v in t.items()
        ))
    return "\n".join(lineas)
