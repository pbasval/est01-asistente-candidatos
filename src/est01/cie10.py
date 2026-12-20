"""Codificación CIE-10 del diagnóstico (exigida por la Norma Técnica N°231)."""

from __future__ import annotations

CIE10 = {
    "tipo_2": ("E11", "Diabetes mellitus tipo 2"),
    "tipo_1": ("E10", "Diabetes mellitus tipo 1"),
}


def codificar(tipo: str | None) -> dict[str, str] | None:
    if tipo not in CIE10:
        return None
    codigo, glosa = CIE10[tipo]
    return {"codigo": codigo, "glosa": glosa}
