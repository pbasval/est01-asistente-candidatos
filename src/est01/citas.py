"""Verificación de citas (regla R3, CA2).

Una cita es válida solo si aparece literalmente en la nota original y no contiene
marcadores de anonimización. Además, los números que el extractor declara deben estar
escritos dentro de su propia cita: así un LLM no puede "leer" un valor que no está.
Un criterio con cita inválida se vacía y termina como `sin_info`.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from pydantic import BaseModel

from .datos import CRITERIOS
from .modelos import Extraccion
from .pii import contiene_marcador

CAMPOS_NUMERICOS = {
    "edad": ("anios",),
    "diagnostico": ("anio", "anios_atras"),
    "hba1c": ("valor",),
    "renal": ("vfg",),
    "otro_estudio": ("anio_fin",),
}


@dataclass
class Incidencia:
    criterio: str
    motivo: str


def cita_literal(cita: str, texto_original: str) -> bool:
    return bool(cita) and len(cita.strip()) >= 3 and cita in texto_original and not contiene_marcador(cita)


def numero_en_texto(valor: float, texto: str) -> bool:
    entero, _, dec = f"{valor:.2f}".rstrip("0").rstrip(".").partition(".")
    if dec:
        patron = rf"(?<![\d.,]){entero}[.,]{dec}0*(?!\d)"
    else:
        patron = rf"(?<![\d.,]){entero}(?:[.,]0+)?(?!\d|[.,]\d)"
    return re.search(patron, texto) is not None


def verificar(extraccion: Extraccion, texto_original: str) -> tuple[Extraccion, list[Incidencia]]:
    """Devuelve una copia con los criterios no verificables vaciados y la lista de incidencias."""
    verificada = extraccion.model_copy(deep=True)
    incidencias: list[Incidencia] = []
    for criterio in CRITERIOS:
        campo: BaseModel = getattr(verificada, criterio)
        datos = campo.model_dump(exclude={"cita"})
        tiene_valor = any(v is not None for v in datos.values())
        if campo.cita is None:
            if tiene_valor:
                incidencias.append(Incidencia(criterio, "Valor sin cita: se descarta."))
                setattr(verificada, criterio, type(campo)())
            continue
        if not cita_literal(campo.cita, texto_original):
            incidencias.append(Incidencia(criterio, "La cita no aparece literalmente en la nota."))
            setattr(verificada, criterio, type(campo)())
            continue
        for nombre in CAMPOS_NUMERICOS.get(criterio, ()):
            valor = getattr(campo, nombre)
            if valor is not None and not numero_en_texto(valor, campo.cita):
                incidencias.append(Incidencia(criterio, f"El valor {nombre}={valor} no está escrito en la cita."))
                setattr(verificada, criterio, type(campo)())
                break
    return verificada, incidencias
