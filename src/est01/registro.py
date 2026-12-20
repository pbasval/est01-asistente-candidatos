"""Registro de lo que hace el médico con cada aviso (regla R7).

Es un archivo JSONL de solo agregar: cada acción queda como una línea nueva con fecha
y hora; no hay operación para editar ni borrar. El sistema nunca contacta al paciente.
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

from .datos import DIR_SALIDAS

ACCIONES = ("visto", "acepta_evaluar", "descarta")
RUTA_REGISTRO = DIR_SALIDAS / "registro_avisos.jsonl"


def registrar(
    aviso_id: str,
    paciente_id: str,
    medico_id: str,
    accion: str,
    comentario: str = "",
    ruta: Path = RUTA_REGISTRO,
    ahora: datetime | None = None,
) -> dict:
    if accion not in ACCIONES:
        raise ValueError(f"Acción inválida: {accion!r}. Opciones: {', '.join(ACCIONES)}.")
    if not re.fullmatch(r"PAC-\d{3}", paciente_id):
        raise ValueError("Solo se registra el código PAC-###.")
    evento = {
        "fecha_hora": (ahora or datetime.now()).isoformat(timespec="seconds"),
        "aviso_id": aviso_id,
        "paciente_id": paciente_id,
        "medico_id": medico_id,
        "accion": accion,
        "comentario": comentario[:200],
    }
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with open(ruta, "a", encoding="utf-8") as f:
        f.write(json.dumps(evento, ensure_ascii=False) + "\n")
    return evento


def leer(ruta: Path = RUTA_REGISTRO) -> list[dict]:
    if not ruta.exists():
        return []
    with open(ruta, encoding="utf-8") as f:
        return [json.loads(linea) for linea in f if linea.strip()]


def estado_actual(aviso_id: str, ruta: Path = RUTA_REGISTRO) -> str | None:
    """Última acción registrada para un aviso."""
    eventos = [e for e in leer(ruta) if e["aviso_id"] == aviso_id]
    return eventos[-1]["accion"] if eventos else None
