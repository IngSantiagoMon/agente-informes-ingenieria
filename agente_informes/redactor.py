"""Redacción de las conclusiones del informe.

Si hay una clave de API de Anthropic (variable ANTHROPIC_API_KEY), un modelo de
Claude redacta el análisis y las conclusiones a partir del resumen numérico.
Si no hay clave, o la llamada falla, se usa una redacción basada en reglas, de
modo que el informe siempre se genera.
"""

from __future__ import annotations

import os

from .analisis import ResultadoAnalisis, resumen_texto

MODELO_POR_DEFECTO = os.getenv("MODELO_IA", "claude-sonnet-5-5")

INSTRUCCIONES = """Eres un ingeniero civil que redacta informes de control de calidad del concreto.
Con el resumen de resultados que te doy, escribe en español técnico y claro:
1. "Análisis de resultados": 1 o 2 párrafos que interpreten los valores (promedios,
   dispersión, coeficiente de variación) de cada mezcla.
2. "Conclusiones": lista de 3 a 5 viñetas, cada una de una oración.
3. "Recomendaciones": lista de 2 a 4 viñetas accionables (p. ej. ensayos de núcleos,
   revisión del control en obra) solo si hay incumplimientos o alta dispersión.
Usa únicamente los datos del resumen; no inventes valores. No uses Markdown con
asteriscos; separa las secciones con los títulos exactos:
ANÁLISIS DE RESULTADOS, CONCLUSIONES, RECOMENDACIONES."""


def _redaccion_reglas(res: ResultadoAnalisis) -> dict[str, list[str]]:
    analisis, conclusiones, recomendaciones = [], [], []
    for m in res.mezclas:
        dispersion = (
            "baja" if m.coef_variacion < 7 else "moderada" if m.coef_variacion < 12 else "alta"
        )
        analisis.append(
            f"La mezcla {m.mezcla} (f'c = {m.fc:.1f} MPa) registró {m.n_ensayos} ensayos a "
            f"{res.edad_diseno} días, con una resistencia promedio de {m.promedio:.1f} MPa "
            f"({m.promedio / m.fc * 100:.0f}% de f'c) y un coeficiente de variación de "
            f"{m.coef_variacion:.1f}%, lo que indica una dispersión {dispersion}. "
            f"El {m.pct_sobre_fc:.0f}% de los ensayos alcanzó o superó la resistencia especificada."
        )
        if m.cumple:
            conclusiones.append(
                f"La mezcla {m.mezcla} cumple el criterio de aceptación por promedios de tres "
                f"ensayos consecutivos y por resistencia individual mínima."
            )
        else:
            motivos = []
            if m.fallas_promedio:
                motivos.append(f"{len(m.fallas_promedio)} promedio(s) de tres ensayos por debajo de f'c")
            if m.fallas_individuales:
                motivos.append(f"{len(m.fallas_individuales)} ensayo(s) individual(es) por debajo del límite")
            conclusiones.append(
                f"La mezcla {m.mezcla} no cumple el criterio de aceptación: " + " y ".join(motivos) + "."
            )
            recomendaciones.append(
                f"Investigar los resultados bajos de la mezcla {m.mezcla} (p. ej. extracción y ensayo "
                f"de núcleos en los elementos afectados) y revisar los registros de producción y curado."
            )
        if m.coef_variacion >= 12:
            recomendaciones.append(
                f"Revisar el control de producción de la mezcla {m.mezcla}, cuya dispersión es alta."
            )
    if res.cumple_todo:
        conclusiones.append("En conjunto, el concreto evaluado satisface la resistencia especificada.")
    return {
        "ANÁLISIS DE RESULTADOS": analisis,
        "CONCLUSIONES": conclusiones,
        "RECOMENDACIONES": recomendaciones or ["No se requieren acciones adicionales con los resultados actuales."],
    }


def _parsear(texto: str) -> dict[str, list[str]]:
    secciones: dict[str, list[str]] = {"ANÁLISIS DE RESULTADOS": [], "CONCLUSIONES": [], "RECOMENDACIONES": []}
    actual = None
    for linea in texto.splitlines():
        limpia = linea.strip().strip("#").strip()
        titulo = limpia.upper().rstrip(":")
        if titulo in secciones:
            actual = titulo
            continue
        if actual and limpia:
            secciones[actual].append(limpia.lstrip("-•*0123456789. ").strip())
    if not secciones["ANÁLISIS DE RESULTADOS"] or not secciones["CONCLUSIONES"]:
        raise ValueError("La respuesta de la IA no tiene el formato esperado.")
    return secciones


def redactar(res: ResultadoAnalisis, usar_ia: bool = True) -> tuple[dict[str, list[str]], str]:
    """Devuelve las secciones redactadas y el origen ('ia' o 'reglas')."""
    clave = os.getenv("ANTHROPIC_API_KEY")
    if usar_ia and clave:
        try:
            import anthropic

            cliente = anthropic.Anthropic(api_key=clave)
            respuesta = cliente.messages.create(
                model=MODELO_POR_DEFECTO,
                max_tokens=1500,
                system=INSTRUCCIONES,
                messages=[{"role": "user", "content": resumen_texto(res)}],
            )
            texto = "".join(b.text for b in respuesta.content if getattr(b, "type", "") == "text")
            return _parsear(texto), "ia"
        except Exception as error:  # noqa: BLE001 - cualquier fallo vuelve a la redacción por reglas
            print(f"[aviso] No se pudo usar la IA ({error}). Se usa la redacción por reglas.")
    return _redaccion_reglas(res), "reglas"
