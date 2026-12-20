"""Reglas de EST-01, trampas del paquete y CA4/CA5 con el extractor de reglas."""

from datetime import date

import pytest

from est01.criterios import evaluar
from est01.datos import CRITERIOS
from est01.decision import decidir
from est01.extractor_reglas import extraer, oraciones
from est01.modelos import Diagnostico, Edad, Extraccion, HbA1c, OtroEstudio, Renal

REF = date(2026, 12, 16)


def _evaluar_nota(nota):
    return evaluar(extraer(nota.texto), nota.sexo_biologico_codigo)


def test_las_30_etiquetadas_coinciden_criterio_a_criterio(notas, etiquetas):
    for nota_id, et in etiquetas.items():
        ev = _evaluar_nota(notas[nota_id])
        for c in CRITERIOS:
            assert ev[c].estado == et.criterios[c], f"{nota_id} {c}"
        assert decidir(ev)[0] == et.resultado, nota_id


def test_ca4_sin_hba1c_queda_sin_info_y_revisar(notas):
    ev = _evaluar_nota(notas["NOTA-025"])
    assert ev["hba1c"].estado == "sin_info"
    assert decidir(ev)[0] == "revisar"


def test_ca5_insulina_excluye_con_cita(notas):
    nota = notas["NOTA-028"]
    ev = _evaluar_nota(nota)
    assert ev["insulina"].estado == "cumple"
    assert "insulina glargina" in ev["insulina"].cita
    assert ev["insulina"].cita in nota.texto
    assert decidir(ev)[0] == "no_candidato"


@pytest.mark.parametrize(
    "nota_id, criterio, esperado",
    [
        ("NOTA-017", "embarazo", "sin_info"),      # mujer de 42 sin test
        ("NOTA-028", "embarazo", "no_cumple"),     # 50 años exactos: sí aplica
        ("NOTA-002", "embarazo", "no_aplica"),     # mujer de 59
        ("NOTA-001", "embarazo", "no_aplica"),     # hombre
        ("NOTA-015", "otro_estudio", "sin_info"),  # no lo menciona
        ("NOTA-012", "otro_estudio", "cumple"),    # participa actualmente
        ("NOTA-035", "otro_estudio", "no_cumple"), # terminó en enero de 2025
        ("NOTA-014", "diagnostico", "no_cumple"),  # tipo 1
        ("NOTA-024", "diagnostico", "sin_info"),   # "en control regular"
        ("NOTA-020", "diagnostico", "no_cumple"),  # septiembre de 2026
        ("NOTA-047", "renal", "cumple"),           # VFG 28
        ("NOTA-045", "renal", "sin_info"),         # sin función renal
        ("NOTA-019", "insulina", "sin_info"),      # sin lista de medicamentos
    ],
)
def test_trampas_del_paquete(notas, nota_id, criterio, esperado):
    assert _evaluar_nota(notas[nota_id])[criterio].estado == esperado


@pytest.mark.parametrize("valor, esperado", [(7.4, "no_cumple"), (7.5, "cumple"), (10.0, "cumple"), (10.1, "no_cumple")])
def test_limites_hba1c(valor, esperado):
    x = Extraccion(hba1c=HbA1c(cita="HbA1c", valor=valor))
    assert evaluar(x, 1, REF)["hba1c"].estado == esperado


@pytest.mark.parametrize("anios, esperado", [(39, "no_cumple"), (40, "cumple"), (75, "cumple"), (76, "no_cumple")])
def test_limites_edad(anios, esperado):
    assert evaluar(Extraccion(edad=Edad(cita="x", anios=anios)), 1, REF)["edad"].estado == esperado


@pytest.mark.parametrize("vfg, esperado", [(29.9, "cumple"), (30, "no_cumple")])
def test_limite_vfg(vfg, esperado):
    assert evaluar(Extraccion(renal=Renal(cita="x", vfg=vfg)), 1, REF)["renal"].estado == esperado


@pytest.mark.parametrize(
    "anio, mes, esperado",
    [(2025, 11, "cumple"), (2025, 12, "sin_info"), (2026, 1, "no_cumple")],
)
def test_diagnostico_hace_un_anio_con_granularidad_de_mes(anio, mes, esperado):
    x = Extraccion(diagnostico=Diagnostico(cita="x", tipo="tipo_2", anio=anio, mes=mes))
    assert evaluar(x, 1, REF)["diagnostico"].estado == esperado


@pytest.mark.parametrize(
    "anio, mes, esperado",
    [(2026, 5, "no_cumple"), (2026, 6, "sin_info"), (2026, 8, "cumple")],
)
def test_otro_estudio_seis_meses(anio, mes, esperado):
    x = Extraccion(otro_estudio=OtroEstudio(cita="x", estado="terminado", anio_fin=anio, mes_fin=mes))
    assert evaluar(x, 1, REF)["otro_estudio"].estado == esperado


def test_sin_informacion_no_es_no_cumple():
    ev = evaluar(Extraccion(), 2, REF)
    assert all(e.estado == "sin_info" for e in ev.values())
    assert decidir(ev)[0] == "revisar"


def test_oraciones_no_rompen_decimales_con_punto():
    assert oraciones("HbA1c 8.4 %. VFG 72 mL/min.") == ["HbA1c 8.4 %.", "VFG 72 mL/min."]


def test_negaciones_y_abreviaturas():
    x = extraer("Pcte. mujer de 45 años. DM2 diagnosticada en 2015. Niega uso de insulina. TFG 25 ml/min.")
    assert x.edad.anios == 45
    assert x.diagnostico.tipo == "tipo_2" and x.diagnostico.anio == 2015
    assert x.insulina.estado == "no_usa"
    assert x.renal.vfg == 25
