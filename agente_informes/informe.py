"""Construcción del informe en Word (.docx)."""

from __future__ import annotations

import tempfile
from datetime import date
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from .analisis import ResultadoAnalisis, limite_individual
from .graficas import grafica_promedios, grafica_tendencia


def _sombrear(celda, color_hex: str) -> None:
    tc_pr = celda._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color_hex)
    tc_pr.append(shd)


def _tabla(doc: Document, encabezados: list[str], filas: list[list[str]]) -> None:
    tabla = doc.add_table(rows=1, cols=len(encabezados))
    tabla.style = "Table Grid"
    tabla.alignment = WD_TABLE_ALIGNMENT.CENTER
    for celda, texto in zip(tabla.rows[0].cells, encabezados):
        celda.text = texto
        celda.paragraphs[0].runs[0].bold = True
        celda.paragraphs[0].runs[0].font.size = Pt(9)
        _sombrear(celda, "D9E2F3")
    for fila in filas:
        celdas = tabla.add_row().cells
        for celda, texto in zip(celdas, fila):
            celda.text = texto
            celda.paragraphs[0].runs[0].font.size = Pt(9)
            if texto in ("Cumple", "No cumple"):
                celda.paragraphs[0].runs[0].font.color.rgb = (
                    RGBColor(0x2E, 0x7D, 0x32) if texto == "Cumple" else RGBColor(0xC6, 0x28, 0x28)
                )
                celda.paragraphs[0].runs[0].bold = True


def generar_informe(
    df: pd.DataFrame,
    res: ResultadoAnalisis,
    secciones: dict[str, list[str]],
    salida: str | Path,
    proyecto: str = "Proyecto de ejemplo",
    autor: str = "Agente de informes",
    origen_redaccion: str = "reglas",
) -> Path:
    salida = Path(salida)
    salida.parent.mkdir(parents=True, exist_ok=True)
    doc = Document()

    estilo = doc.styles["Normal"]
    estilo.font.name = "Calibri"
    estilo.font.size = Pt(11)
    for seccion in doc.sections:
        seccion.left_margin = seccion.right_margin = Cm(2.2)

    titulo = doc.add_heading("Informe de control de calidad del concreto", level=0)
    titulo.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run(f"{proyecto}\n").bold = True
    p.add_run(f"Resistencia a compresión de cilindros · Fecha: {date.today():%d/%m/%Y} · Elaborado por: {autor}")

    doc.add_heading("1. Objeto y alcance", level=1)
    fechas = df["fecha_vaciado"]
    doc.add_paragraph(
        f"Este informe evalúa {len(df)} resultados de ensayos de resistencia a compresión de "
        f"{df['mezcla'].nunique()} mezcla(s) de concreto, vaciadas entre el {fechas.min():%d/%m/%Y} y el "
        f"{fechas.max():%d/%m/%Y}. Se analiza el cumplimiento de la resistencia especificada (f'c) a "
        f"{res.edad_diseno} días con el criterio de aceptación basado en NSR-10 C.5.6.3.3."
    )

    doc.add_heading("2. Criterio de aceptación", level=1)
    doc.add_paragraph(
        "a) Cada promedio de tres ensayos consecutivos debe ser igual o superior a f'c.", style="List Bullet"
    )
    doc.add_paragraph(
        "b) Ningún ensayo individual debe ser inferior a f'c − 3,5 MPa (f'c ≤ 35 MPa) o a 0,90·f'c (f'c > 35 MPa).",
        style="List Bullet",
    )

    doc.add_heading("3. Resumen de resultados", level=1)
    _tabla(
        doc,
        ["Mezcla", "f'c (MPa)", "N.º ensayos", "Promedio (MPa)", "Desv. (MPa)", "CV (%)", "Mín. (MPa)", "Límite ind.", "Resultado"],
        [
            [
                m.mezcla, f"{m.fc:.1f}", str(m.n_ensayos), f"{m.promedio:.1f}", f"{m.desviacion:.2f}",
                f"{m.coef_variacion:.1f}", f"{m.minimo:.1f}", f"{limite_individual(m.fc):.1f}",
                "Cumple" if m.cumple else "No cumple",
            ]
            for m in res.mezclas
        ],
    )

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        doc.add_paragraph()
        doc.add_picture(str(grafica_promedios(res, tmp / "promedios.png")), width=Cm(15.5))
        doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER

        doc.add_heading("4. Control por mezcla", level=1)
        for i, m in enumerate(res.mezclas):
            doc.add_heading(f"4.{i + 1} Mezcla {m.mezcla}", level=2)
            doc.add_picture(str(grafica_tendencia(df, res, m.mezcla, tmp / f"tendencia_{i}.png")), width=Cm(15.5))
            doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
            if m.cumple:
                doc.add_paragraph("No se encontraron incumplimientos del criterio de aceptación.")
            for f in m.fallas_promedio + m.fallas_individuales:
                doc.add_paragraph(f, style="List Bullet")

    doc.add_heading("5. Análisis de resultados", level=1)
    for parrafo in secciones["ANÁLISIS DE RESULTADOS"]:
        doc.add_paragraph(parrafo)
    doc.add_heading("6. Conclusiones", level=1)
    for c in secciones["CONCLUSIONES"]:
        doc.add_paragraph(c, style="List Bullet")
    doc.add_heading("7. Recomendaciones", level=1)
    for r in secciones["RECOMENDACIONES"]:
        doc.add_paragraph(r, style="List Bullet")

    doc.add_heading("Anexo A. Resultados individuales", level=1)
    _tabla(
        doc,
        ["Muestra", "Elemento", "Mezcla", "Vaciado", "Edad (d)", "f'c (MPa)", "Resistencia (MPa)"],
        [
            [
                str(f.muestra), str(f.elemento), str(f.mezcla), f"{f.fecha_vaciado:%d/%m/%Y}",
                str(int(f.edad_dias)), f"{f.fc_especificado_mpa:.1f}", f"{f.resistencia_mpa:.1f}",
            ]
            for f in df.itertuples()
        ],
    )

    nota = doc.add_paragraph()
    nota.add_run(
        "\nNota: informe generado automáticamente"
        + (" con redacción asistida por IA" if origen_redaccion == "ia" else "")
        + ". Debe ser revisado y firmado por el ingeniero responsable."
    ).italic = True

    doc.save(salida)
    return salida
