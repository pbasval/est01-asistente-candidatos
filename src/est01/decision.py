"""Decisión por paciente (reglas R4 y R5)."""

from __future__ import annotations

from .datos import CRITERIOS_EXCLUSION, CRITERIOS_INCLUSION
from .modelos import EvaluacionCriterio, Resultado

NOMBRES = {
    "edad": "edad 40-75",
    "diagnostico": "DM2 hace 1 año o más",
    "hba1c": "HbA1c 7,5-10 %",
    "embarazo": "embarazo",
    "renal": "insuficiencia renal grave",
    "insulina": "uso de insulina",
    "otro_estudio": "otro estudio reciente",
}


def decidir(evals: dict[str, EvaluacionCriterio]) -> tuple[Resultado, list[str]]:
    """Devuelve el resultado y los motivos que lo explican.

    Un `no_candidato` solo puede salir de un criterio con cita verificada (cumple/no_cumple),
    nunca de la falta de información.
    """
    descartes = [
        f"No cumple inclusión: {NOMBRES[c]}." for c in CRITERIOS_INCLUSION if evals[c].estado == "no_cumple"
    ] + [
        f"Exclusión presente: {NOMBRES[c]}." for c in CRITERIOS_EXCLUSION if evals[c].estado == "cumple"
    ]
    if descartes:
        return "no_candidato", descartes
    faltantes = [f"Sin información: {NOMBRES[c]}." for c, e in evals.items() if e.estado == "sin_info"]
    if faltantes:
        return "revisar", faltantes
    return "candidato", ["Cumple las tres inclusiones y ninguna exclusión."]
