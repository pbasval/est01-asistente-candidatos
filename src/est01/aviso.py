"""Aviso breve al médico tratante (regla R7, CA6).

Se arma con una plantilla determinista, no con el LLM: así se garantiza que tenga 60
palabras o menos, que use solo el código PAC-### y que no pueda arrastrar datos personales.
"""

from __future__ import annotations

import re

from .modelos import EvaluacionCriterio

MAX_PALABRAS = 60

ETIQUETAS = {
    "edad": "edad",
    "diagnostico": "DM2 (E11) de 1 año o más",
    "hba1c": "HbA1c en rango",
    "embarazo": "embarazo",
    "renal": "función renal",
    "insulina": "uso de insulina",
    "otro_estudio": "otros estudios",
}
INCLUSIONES = ("edad", "diagnostico", "hba1c")


def contar_palabras(texto: str) -> int:
    return len(re.findall(r"\S+", texto))


def generar(paciente_id: str, medico_id: str, resultado: str, evals: dict[str, EvaluacionCriterio]) -> dict | None:
    """Devuelve el aviso o None si no corresponde avisar (no candidato)."""
    if not re.fullmatch(r"PAC-\d{3}", paciente_id):
        raise ValueError("El aviso solo puede usar el código PAC-###.")
    if resultado == "no_candidato":
        return None

    cumple = [ETIQUETAS[c] for c in INCLUSIONES if evals[c].estado == "cumple"]
    faltan = [ETIQUETAS[c] for c, e in evals.items() if e.estado == "sin_info"]

    if resultado == "candidato":
        texto = (
            f"EST-01: {paciente_id} podría ser candidato. "
            f"Cumple {', '.join(cumple)}; sin exclusiones en la nota. "
            "Revise la evidencia y decida si conversa con la persona."
        )
    else:
        texto = (
            f"EST-01: {paciente_id} podría calificar. "
            f"Cumple {', '.join(cumple) if cumple else 'ningún criterio verificado'}. "
            f"Falta confirmar: {', '.join(faltan)}. "
            "Revise la evidencia antes de decidir."
        )
    palabras = contar_palabras(texto)
    if palabras > MAX_PALABRAS:
        raise ValueError(f"Aviso de {palabras} palabras supera el máximo de {MAX_PALABRAS}.")
    return {
        "aviso_id": f"AV-{paciente_id}",
        "para": medico_id,
        "paciente_id": paciente_id,
        "texto": texto,
        "palabras": palabras,
        "cumple": cumple,
        "faltan": faltan,
    }
