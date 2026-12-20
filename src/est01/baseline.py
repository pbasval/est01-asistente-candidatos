"""Regla simple de palabras clave (línea base de la regla R8).

Busca las frases típicas que el propio documento de criterios da como ejemplo
("No usa insulina", "No participa en otros estudios"...), sin leer números ni fechas.
Si una palabra de exclusión no aparece, asume que la exclusión no se da.
"""

from __future__ import annotations

from .datos import SEXO_HOMBRE
from .decision import decidir
from .modelos import EvaluacionCriterio as Ev
from .modelos import Resultado


def _tiene(texto: str, *claves: str) -> bool:
    return any(c in texto for c in claves)


def evaluar(texto: str, sexo: int) -> dict[str, Ev]:
    t = texto.lower()
    m = "regla simple"
    ev: dict[str, Ev] = {}
    ev["edad"] = Ev(estado="cumple" if "años" in t else "sin_info", motivo=m)
    if _tiene(t, "tipo 2", "dm2"):
        ev["diagnostico"] = Ev(estado="cumple", motivo=m)
    elif _tiene(t, "tipo 1", "dm1"):
        ev["diagnostico"] = Ev(estado="no_cumple", motivo=m)
    else:
        ev["diagnostico"] = Ev(estado="sin_info", motivo=m)
    ev["hba1c"] = Ev(estado="cumple" if _tiene(t, "hba1c", "glicosilada") else "sin_info", motivo=m)
    if sexo == SEXO_HOMBRE:
        ev["embarazo"] = Ev(estado="no_aplica", motivo=m)
    else:
        ev["embarazo"] = Ev(estado="cumple" if _tiene(t, "cursa embarazo", "embarazada") else "no_cumple", motivo=m)
    ev["renal"] = Ev(estado="cumple" if _tiene(t, "insuficiencia renal grave", "diálisis") else "no_cumple", motivo=m)
    if _tiene(t, "sin insulina", "no usa insulina"):
        ev["insulina"] = Ev(estado="no_cumple", motivo=m)
    else:
        ev["insulina"] = Ev(estado="cumple" if "insulina" in t else "no_cumple", motivo=m)
    if "no participa" in t:
        ev["otro_estudio"] = Ev(estado="no_cumple", motivo=m)
    else:
        ev["otro_estudio"] = Ev(estado="cumple" if "particip" in t else "no_cumple", motivo=m)
    return ev


def clasificar(texto: str, sexo: int) -> tuple[Resultado, dict[str, Ev]]:
    ev = evaluar(texto, sexo)
    resultado, _ = decidir(ev)
    return resultado, ev
