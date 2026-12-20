"""CA6 (aviso de 60 palabras o menos, solo PAC-###) y registro de acciones del médico (R7)."""

import re

import pytest

from est01 import registro
from est01.aviso import contar_palabras, generar
from est01.modelos import EvaluacionCriterio
from est01.pii import detectar_pii
from est01.pipeline import procesar_todas


def test_ca6_todos_los_avisos_cumplen(notas):
    avisos = [r["aviso"] for r in procesar_todas(list(notas.values())) if r["aviso"]]
    assert avisos
    for a in avisos:
        assert contar_palabras(a["texto"]) <= 60
        assert detectar_pii(a["texto"]) == []
        assert re.findall(r"PAC-\d{3}", a["texto"]) == [a["paciente_id"]]


def test_no_candidato_no_genera_aviso(notas):
    r = [r for r in procesar_todas(list(notas.values())) if r["resultado"] == "no_candidato"]
    assert r and all(x["aviso"] is None for x in r)


def test_peor_caso_de_largo_no_supera_60_palabras():
    todos_sin_info = {c: EvaluacionCriterio(estado="sin_info", motivo="") for c in
                      ("edad", "diagnostico", "hba1c", "embarazo", "renal", "insulina", "otro_estudio")}
    a = generar("PAC-001", "MED-01", "revisar", todos_sin_info)
    assert a["palabras"] <= 60


def test_aviso_rechaza_identificadores_distintos_a_pac():
    with pytest.raises(ValueError):
        generar("Juan Pérez", "MED-01", "candidato", {})


def test_registro_solo_agrega(tmp_path):
    ruta = tmp_path / "registro.jsonl"
    registro.registrar("AV-PAC-303", "PAC-303", "MED-04", "visto", ruta=ruta)
    registro.registrar("AV-PAC-303", "PAC-303", "MED-04", "acepta_evaluar", ruta=ruta)
    assert [e["accion"] for e in registro.leer(ruta)] == ["visto", "acepta_evaluar"]
    assert registro.estado_actual("AV-PAC-303", ruta) == "acepta_evaluar"
    assert not hasattr(registro, "borrar")


def test_registro_valida_accion_y_codigo(tmp_path):
    with pytest.raises(ValueError):
        registro.registrar("AV-PAC-303", "PAC-303", "MED-04", "llamar_paciente", ruta=tmp_path / "r.jsonl")
    with pytest.raises(ValueError):
        registro.registrar("AV-1", "12.345.678-9", "MED-04", "visto", ruta=tmp_path / "r.jsonl")
