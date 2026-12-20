"""Flujo completo por nota: anonimizar, extraer, verificar, evaluar, decidir y avisar."""

from __future__ import annotations

from typing import Protocol

from . import aviso as avisos
from .citas import verificar
from .cie10 import codificar
from .criterios import evaluar
from .datos import Nota
from .decision import decidir
from .extractor_llm import ErrorLLM, RespuestaLLM
from .extractor_reglas import extraer as extraer_reglas
from .pii import anonimizar

SEXO = {1: "Hombre", 2: "Mujer"}


class Extractor(Protocol):
    nombre: str
    modelo: str

    def extraer(self, texto_anonimizado: str) -> RespuestaLLM: ...


def procesar(nota: Nota, extractor: Extractor | None = None, verificacion_cruzada: bool = True) -> dict:
    """Procesa una nota. Sin extractor (o si el LLM falla) usa el extractor de reglas."""
    anon = anonimizar(nota.texto)
    ext_reglas = extraer_reglas(anon.texto)

    origen, respaldo, motivo_respaldo, tokens = "reglas", False, None, None
    extraccion = ext_reglas
    if extractor is not None:
        try:
            r = extractor.extraer(anon.texto)
            extraccion, origen = r.extraccion, extractor.nombre
            tokens = {"entrada": r.tokens_entrada, "salida": r.tokens_salida, "desde_cache": r.desde_cache, "modelo": r.modelo}
        except ErrorLLM as e:
            origen, respaldo, motivo_respaldo = "reglas_respaldo", True, str(e)

    verificada, incidencias = verificar(extraccion, nota.texto)
    evals = evaluar(verificada, nota.sexo_biologico_codigo)
    resultado, motivos = decidir(evals)

    discrepancias: list[str] = []
    if not origen.startswith("reglas"):
        evals_reglas = evaluar(verificar(ext_reglas, nota.texto)[0], nota.sexo_biologico_codigo)
        discrepancias = [c for c in evals if evals[c].estado != evals_reglas[c].estado]
        if verificacion_cruzada and resultado == "no_candidato" and decidir(evals_reglas)[0] != "no_candidato":
            resultado = "revisar"
            motivos = motivos + [
                "Verificación cruzada: el extractor de reglas no confirma el descarte; se deriva a revisión humana."
            ]

    return {
        "nota_id": nota.nota_id,
        "paciente_id": nota.paciente_id,
        "medico_id": nota.medico_id,
        "tipo_identificador": nota.tipo_identificador,
        "sexo_biologico": {"codigo": nota.sexo_biologico_codigo, "valor": SEXO.get(nota.sexo_biologico_codigo)},
        "texto_anonimizado": anon.texto,
        "datos_personales_ocultados": anon.conteo,
        "criterios": {c: e.model_dump() for c, e in evals.items()},
        "resultado": resultado,
        "motivos": motivos,
        "cie10": codificar(verificada.diagnostico.tipo),
        "aviso": avisos.generar(nota.paciente_id, nota.medico_id, resultado, evals),
        "extractor": origen,
        "respaldo": {"usado": respaldo, "motivo": motivo_respaldo} if respaldo else {"usado": False},
        "citas_descartadas": [{"criterio": i.criterio, "motivo": i.motivo} for i in incidencias],
        "discrepancias_con_reglas": discrepancias,
        "tokens": tokens,
    }


def procesar_todas(notas: list[Nota], extractor: Extractor | None = None, verificacion_cruzada: bool = True) -> list[dict]:
    return [procesar(n, extractor, verificacion_cruzada) for n in notas]
