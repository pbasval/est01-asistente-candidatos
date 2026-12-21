"""CA1 (ningún candidato queda como no candidato) y CA7 (README con métricas y errores)."""

from pathlib import Path

from est01.datos import RAIZ
from est01.evaluacion import metricas, resultados_baseline
from est01.extractor_llm import DIR_CACHE, ExtractorGemini
from est01.pipeline import procesar_todas


def _textos(notas):
    return {n.nota_id: n.texto for n in notas.values()}


def test_ca1_reglas_sin_errores_criticos(notas, etiquetas):
    m = metricas(procesar_todas(list(notas.values())), etiquetas, _textos(notas))
    assert m["n"] == 30
    assert m["errores_criticos"] == 0
    assert m["sensibilidad_candidatos"] == 1.0
    assert m["fugas_datos_personales"] == 0


def test_ca1_gemini_desde_cache_sin_errores_criticos(notas, etiquetas):
    """Usa las respuestas reales de Gemini guardadas en la caché versionada (sin red)."""
    if not any(DIR_CACHE.glob("*.json")):
        import pytest

        pytest.skip("Aún no hay respuestas de Gemini en caché.")
    g = ExtractorGemini(api_key="sin-red", solo_cache=True)
    resultados = procesar_todas(list(notas.values()), g)
    m = metricas(resultados, etiquetas, _textos(notas))
    assert m["errores_criticos"] == 0
    assert m["fugas_datos_personales"] == 0
    assert m["citas_validas"].split("/")[0] == m["citas_validas"].split("/")[1]


def test_la_regla_simple_es_peor(notas, etiquetas):
    base = metricas(resultados_baseline(list(notas.values())), etiquetas, _textos(notas))
    assert base["exactitud"] < 1.0


def test_ca7_readme_muestra_metricas_y_errores():
    readme = (RAIZ / "README.md")
    if not readme.exists():
        import pytest

        pytest.skip("README aún no generado.")
    texto = readme.read_text(encoding="utf-8")
    assert "Regla simple" in texto
    assert "Errores explicados" in texto
    assert texto.count("#### Error") >= 3


def test_cache_del_llm_no_contiene_datos_personales():
    from est01.pii import detectar_pii

    for archivo in Path(DIR_CACHE).glob("*.json"):
        assert detectar_pii(archivo.read_text(encoding="utf-8")) == [], archivo.name


ARCHIVOS_VISOR = ("resultados.json", "metricas.json", "costos.json")


def test_visor_publica_lo_mismo_que_outputs():
    import pytest

    if not (RAIZ / "visor" / "datos" / "resultados.json").exists():
        pytest.skip("Visor aún no exportado.")
    for nombre in ARCHIVOS_VISOR:
        publicado = (RAIZ / "visor" / "datos" / nombre).read_bytes()
        assert publicado == (RAIZ / "outputs" / nombre).read_bytes(), f"{nombre} desfasado: correr exportar-visor"


def test_visor_no_contiene_datos_personales(notas):
    import pytest

    from est01.pii import detectar_pii
    from test_pii import _datos_personales

    if not (RAIZ / "visor" / "datos" / "resultados.json").exists():
        pytest.skip("Visor aún no exportado.")
    personales = [v for valores in _datos_personales(notas).values() for v in valores]
    assert len(personales) == 20
    for nombre in ARCHIVOS_VISOR:
        texto = (RAIZ / "visor" / "datos" / nombre).read_text(encoding="utf-8")
        assert detectar_pii(texto) == [], nombre
        for v in personales:
            assert v not in texto, f"{nombre} filtra {v!r}"
