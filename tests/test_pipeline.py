"""Flujo completo: respaldo, verificación literal (CA2), privacidad hacia el LLM (CA3) y seguridad (R5)."""

import pytest

from est01.datos import Nota
from est01.extractor_llm import ErrorLLM, ExtractorGemini, ExtractorSimulado, RespuestaLLM
from est01.modelos import Extraccion, Insulina
from est01.pii import detectar_pii
from est01.pipeline import procesar, procesar_todas


def test_llm_caido_usa_reglas_y_lo_indica(notas):
    r = procesar(notas["NOTA-003"], ExtractorSimulado("caido"))
    assert r["extractor"] == "reglas_respaldo"
    assert r["respaldo"]["usado"] is True
    assert r["resultado"] == "candidato"


def test_citas_inventadas_terminan_en_revisar_nunca_en_no_candidato(notas, etiquetas):
    for nota_id, et in etiquetas.items():
        r = procesar(notas[nota_id], ExtractorSimulado("cita_inventada"))
        assert r["resultado"] == "revisar", nota_id
        assert r["citas_descartadas"]
        for c in r["criterios"].values():
            assert c["cita"] is None


def test_ca2_todas_las_citas_son_literales(notas):
    for r in procesar_todas(list(notas.values()), ExtractorSimulado("ok")):
        for c in r["criterios"].values():
            if c["cita"]:
                assert c["cita"] in notas[r["nota_id"]].texto


def test_ca3_al_llm_no_llegan_datos_personales(notas):
    sim = ExtractorSimulado("ok")
    procesar_todas(list(notas.values()), sim)
    assert len(sim.enviados) == 60
    for enviado in sim.enviados:
        assert detectar_pii(enviado) == []


def test_extractor_se_niega_a_enviar_datos_personales():
    with pytest.raises(ErrorLLM):
        ExtractorSimulado("ok").extraer("Contacto: Ana Soto Rojas, correo ana@correo-ficticio.cl")
    with pytest.raises(ErrorLLM):
        ExtractorGemini(api_key="x", solo_cache=True).extraer("Llamar al +56 9 5550 1234.")


def test_gemini_sin_cache_en_modo_solo_cache_falla_y_hay_respaldo(tmp_path, notas):
    g = ExtractorGemini(api_key="x", dir_cache=tmp_path, solo_cache=True)
    r = procesar(notas["NOTA-001"], g)
    assert r["respaldo"]["usado"] and r["extractor"] == "reglas_respaldo"


def test_gemini_usa_cache_y_registra_lo_enviado(tmp_path, notas, monkeypatch):
    g = ExtractorGemini(api_key="x", dir_cache=tmp_path, rpm=0)
    llamadas = []

    def falso_llamar(texto):
        llamadas.append(texto)
        return RespuestaLLM(extraccion=Extraccion(), modelo=g.modelo, tokens_entrada=500, tokens_salida=200)

    monkeypatch.setattr(g, "_llamar", falso_llamar)
    texto = "Paciente hombre de 60 años."
    g.extraer(texto)
    segunda = g.extraer(texto)
    assert len(llamadas) == 1 and segunda.desde_cache
    guardado = next(tmp_path.glob("*.json")).read_text(encoding="utf-8")
    assert texto in guardado


def test_cuota_agotada_rota_a_la_clave_secundaria(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "clave-1")
    monkeypatch.setenv("GEMINI_API_KEY_2", "clave-2")
    g = ExtractorGemini(dir_cache=tmp_path, rpm=0)
    usadas = []

    def llamar(texto):
        usadas.append(g.api_key)
        if g.api_key == "clave-1":
            raise RuntimeError("429 RESOURCE_EXHAUSTED")
        return RespuestaLLM(extraccion=Extraccion(), modelo=g.modelo)

    monkeypatch.setattr(g, "_llamar", llamar)
    g.extraer("Paciente hombre de 60 años.")
    assert usadas == ["clave-1", "clave-2"]


class _LLMQueDescarta:
    """LLM que afirma (con cita literal) un uso de insulina que no es actual."""

    nombre = "falso"
    modelo = "falso"

    def extraer(self, texto):
        from est01.extractor_reglas import extraer

        x = extraer(texto)
        x.insulina = Insulina(cita="Sin insulina.", estado="usa")
        return RespuestaLLM(extraccion=x, modelo="falso")


def test_verificacion_cruzada_evita_descartar_un_candidato(notas):
    r = procesar(notas["NOTA-003"], _LLMQueDescarta())
    assert r["resultado"] == "revisar"
    assert "insulina" in r["discrepancias_con_reglas"]
    sin_cruce = procesar(notas["NOTA-003"], _LLMQueDescarta(), verificacion_cruzada=False)
    assert sin_cruce["resultado"] == "no_candidato"


def test_salida_no_contiene_datos_personales(notas):
    import json

    salida = json.dumps(procesar_todas(list(notas.values())), ensure_ascii=False)
    assert detectar_pii(salida) == []
    assert "correo-ficticio" not in salida and "5550" not in salida


def test_cie10_e11(notas):
    assert procesar(notas["NOTA-001"])["cie10"]["codigo"] == "E11"
    assert procesar(notas["NOTA-014"])["cie10"]["codigo"] == "E10"


def test_nota_vacia_queda_en_revisar():
    r = procesar(Nota("NOTA-X", "PAC-999", 7, 2, "MED-01", ""))
    assert r["resultado"] == "revisar"
