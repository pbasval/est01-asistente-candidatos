"""Carga del paquete de datos EST-01."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
DIR_DATOS = RAIZ / "data"
DIR_SALIDAS = RAIZ / "outputs"

FECHA_REFERENCIA = date(2026, 12, 16)

CRITERIOS_INCLUSION = ("edad", "diagnostico", "hba1c")
CRITERIOS_EXCLUSION = ("embarazo", "renal", "insulina", "otro_estudio")
CRITERIOS = CRITERIOS_INCLUSION + CRITERIOS_EXCLUSION

SEXO_HOMBRE = 1
SEXO_MUJER = 2


@dataclass(frozen=True)
class Nota:
    nota_id: str
    paciente_id: str
    tipo_identificador: int
    sexo_biologico_codigo: int
    medico_id: str
    texto: str


@dataclass(frozen=True)
class Etiqueta:
    nota_id: str
    resultado: str
    criterios: dict[str, str]


def cargar_notas(ruta: Path | None = None) -> list[Nota]:
    ruta = ruta or DIR_DATOS / "notas_clinicas.csv"
    with open(ruta, encoding="utf-8-sig", newline="") as f:
        return [
            Nota(
                nota_id=fila["nota_id"],
                paciente_id=fila["paciente_id"],
                tipo_identificador=int(fila["tipo_identificador"]),
                sexo_biologico_codigo=int(fila["sexo_biologico_codigo"]),
                medico_id=fila["medico_id"],
                texto=fila["texto"],
            )
            for fila in csv.DictReader(f)
        ]


def cargar_etiquetas(ruta: Path | None = None) -> dict[str, Etiqueta]:
    ruta = ruta or DIR_DATOS / "etiquetas.csv"
    with open(ruta, encoding="utf-8-sig", newline="") as f:
        return {
            fila["nota_id"]: Etiqueta(
                nota_id=fila["nota_id"],
                resultado=fila["resultado"],
                criterios={c: fila[c] for c in CRITERIOS},
            )
            for fila in csv.DictReader(f)
        }
