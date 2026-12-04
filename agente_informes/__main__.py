"""Línea de comandos: python -m agente_informes datos.xlsx -o informe.docx"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from .analisis import EDAD_DISENO_DIAS, analizar
from .carga import ErrorDatos, cargar_ensayos
from .informe import generar_informe
from .redactor import redactar


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="agente_informes",
        description="Genera un informe de control de calidad del concreto a partir de un Excel de ensayos.",
    )
    parser.add_argument("datos", help="Archivo .xlsx o .csv con los ensayos")
    parser.add_argument("-o", "--salida", default="informe.docx", help="Ruta del informe .docx")
    parser.add_argument("--proyecto", default="Proyecto de ejemplo", help="Nombre del proyecto")
    parser.add_argument("--autor", default="Agente de informes", help="Nombre de quien elabora")
    parser.add_argument("--edad", type=int, default=EDAD_DISENO_DIAS, help="Edad de diseño en días")
    parser.add_argument("--sin-ia", action="store_true", help="No usar IA; redacción por reglas")
    args = parser.parse_args(argv)

    inicio = time.perf_counter()
    try:
        df = cargar_ensayos(args.datos)
    except ErrorDatos as error:
        print(f"Error en los datos: {error}", file=sys.stderr)
        return 1

    res = analizar(df, edad_diseno=args.edad)
    if not res.mezclas:
        print(f"No hay ensayos a {args.edad} días para evaluar.", file=sys.stderr)
        return 1

    secciones, origen = redactar(res, usar_ia=not args.sin_ia)
    salida = generar_informe(
        df, res, secciones, Path(args.salida),
        proyecto=args.proyecto, autor=args.autor, origen_redaccion=origen,
    )
    print(
        f"Informe generado: {salida} | {res.total_ensayos} ensayos, {len(res.mezclas)} mezcla(s), "
        f"redacción: {origen}, tiempo: {time.perf_counter() - inicio:.1f} s"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
