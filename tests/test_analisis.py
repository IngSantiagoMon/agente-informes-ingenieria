from pathlib import Path

import pandas as pd
import pytest

from agente_informes.analisis import analizar, limite_individual
from agente_informes.carga import ErrorDatos, cargar_ensayos
from agente_informes.informe import generar_informe
from agente_informes.redactor import redactar


def _df(resistencias, fc=21.0, mezcla="M1", edad=28):
    n = len(resistencias)
    return pd.DataFrame(
        {
            "muestra": [f"S{i}" for i in range(n)],
            "elemento": ["Losa"] * n,
            "mezcla": [mezcla] * n,
            "fecha_vaciado": pd.date_range("2025-01-01", periods=n),
            "edad_dias": [edad] * n,
            "fc_especificado_mpa": [fc] * n,
            "resistencia_mpa": resistencias,
        }
    )


def test_limite_individual():
    assert limite_individual(21) == pytest.approx(17.5)
    assert limite_individual(42) == pytest.approx(37.8)


def test_mezcla_que_cumple():
    res = analizar(_df([24, 23, 25, 22, 24]))
    assert res.mezclas[0].cumple
    assert res.cumple_todo


def test_falla_por_promedio_de_tres():
    m = analizar(_df([22, 19, 19.5, 20, 23])).mezclas[0]
    assert m.fallas_promedio and not m.fallas_individuales
    assert not m.cumple


def test_falla_individual():
    m = analizar(_df([25, 26, 17.0, 27, 26])).mezclas[0]
    assert len(m.fallas_individuales) == 1


def test_solo_evalua_edad_de_diseno():
    df = pd.concat([_df([10, 11, 12], edad=7), _df([24, 25, 26])])
    res = analizar(df)
    assert res.total_ensayos == 3
    assert len(res.ensayos_tempranos) == 3


def test_carga_valida_columnas(tmp_path: Path):
    ruta = tmp_path / "malo.csv"
    pd.DataFrame({"muestra": ["A"]}).to_csv(ruta, index=False)
    with pytest.raises(ErrorDatos):
        cargar_ensayos(ruta)


def test_informe_de_extremo_a_extremo(tmp_path: Path):
    ruta = tmp_path / "datos.csv"
    _df([24, 23, 18, 22, 24, 25]).to_csv(ruta, index=False)
    df = cargar_ensayos(ruta)
    res = analizar(df)
    secciones, origen = redactar(res, usar_ia=False)
    salida = generar_informe(df, res, secciones, tmp_path / "informe.docx", origen_redaccion=origen)
    assert origen == "reglas"
    assert salida.exists() and salida.stat().st_size > 10_000
