"""Extractor determinista basado en patrones.

Sirve como respaldo cuando el LLM no responde y como verificación cruzada. Cita siempre
la oración completa de la nota donde encontró la evidencia, por lo que sus citas son
literales por construcción.
"""

from __future__ import annotations

import re

from .modelos import Diagnostico, Edad, Embarazo, Extraccion, HbA1c, Insulina, OtroEstudio, Renal

MESES = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7,
    "agosto": 8, "septiembre": 9, "setiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12,
}
_MES = "|".join(MESES)

_RE_ORACION = re.compile(r"(?:[^.;]|[.;](?=\d))+(?:[.;]|$)")


def oraciones(texto: str) -> list[str]:
    """Divide en oraciones sin romper decimales con punto (8.4)."""
    return [o.strip() for o in _RE_ORACION.findall(texto) if o.strip()]


def _num(s: str) -> float:
    return float(s.replace(",", "."))


def _primera(texto: str, patron: re.Pattern[str]) -> tuple[str, re.Match[str]] | None:
    for o in oraciones(texto):
        m = patron.search(o)
        if m:
            return o, m
    return None


RE_EDAD = re.compile(
    r"(?i)(?:paciente|pcte\.?|edad|hombre|mujer|var[oó]n|sexo \w+)[^.\d]{0,40}?(\d{1,3})\s*(?:años|a\.)"
    r"|(\d{1,3})\s*años de edad"
)

RE_TIPO = re.compile(
    r"(?i)diabetes(?:\s+mellitus)?\s+tipo\s*(2|II|1|I)\b|\bDM\s?(?:T|tipo\s)?(2|1)\b|\bDM(II|I)\b"
)
RE_FECHA_DG = re.compile(
    rf"(?i)(?:diagnosticad[ao]|diagn[oó]stico|dg\.?|desde)\s+(?:en\s+|el\s+a[ñn]o\s+)?(?:(?P<mes>{_MES})\s+(?:de\s+|del\s+)?)?(?P<anio>(?:19|20)\d{{2}})"
)
RE_HACE = re.compile(r"(?i)hace\s+(\d{1,2})\s+años|(\d{1,2})\s+años de evoluci[oó]n")

RE_HBA1C = re.compile(
    r"(?i)(?:hba1c|hb\s?a1c|hemoglobina\s+glicosilada|hemoglobina\s+glicada|a1c)\D{0,15}?(\d{1,2}(?:[.,]\d{1,2})?)\s*%?"
)

RE_VFG = re.compile(
    r"(?i)(?:vfg|tfg|vfge|filtraci[oó]n\s+glomerular)\D{0,30}?(\d{1,3}(?:[.,]\d+)?)\s*ml"
)
RE_RENAL_GRAVE = re.compile(
    r"(?i)insuficiencia renal (?:cr[oó]nica )?grave|(?:erc|enfermedad renal cr[oó]nica) (?:etapa|estadio) (?:4|5|iv|v)\b|hemodi[aá]lisis|di[aá]lisis"
)

RE_EMB_NEG = re.compile(
    r"(?i)test de embarazo negativo|prueba de embarazo negativa|\bβ?-?hcg negativ\w*|no (?:est[aá] )?embarazada|niega embarazo|sin embarazo|embarazo descartado"
)
RE_EMB_POS = re.compile(
    r"(?i)cursa embarazo|embarazada|embarazo de \d+ semanas|gestaci[oó]n de \d+|\d+ semanas de gestaci[oó]n"
)

RE_INS_NEG = re.compile(
    r"(?i)sin insulina|no usa insulina|no utiliza insulina|niega (?:uso de )?insulina|sin uso de insulina|no requiere insulina|no ha usado insulina"
)
RE_INS_POS = re.compile(
    r"(?i)insulina\s+(?:glargina|nph|detemir|degludec|aspart|lispro|glulisina|r[aá]pida|cristalina|basal)|usa insulina|con insulina|insulinoterapia|insulinizad[ao]"
)
RE_MEDICAMENTOS = re.compile(r"(?i)^(?:medicamentos|f[aá]rmacos|tratamiento actual)\s*:")

RE_EST_NO = re.compile(r"(?i)no participa en (?:otros? )?(?:estudios?|ensayos?)|no ha participado en (?:otros? )?(?:estudios?|ensayos?)")
RE_EST_ACTUAL = re.compile(r"(?i)participa actualmente en|actualmente (?:en|participa en) (?:el |un )?(?:estudio|ensayo)")
RE_EST_PASADO = re.compile(r"(?i)particip[oó] en (?:un|el|otro)\s+(?:estudio|ensayo)")
RE_EST_FIN = re.compile(rf"(?i)(?:termin[oó]|finaliz[oó]|hasta)\s+(?:en\s+)?(?:(?P<mes>{_MES})\s+(?:de\s+|del\s+)?)?(?P<anio>(?:19|20)\d{{2}})")


def _edad(texto: str) -> Edad:
    r = _primera(texto, RE_EDAD)
    if not r:
        return Edad()
    o, m = r
    return Edad(cita=o, anios=int(m.group(1) or m.group(2)))


def _diagnostico(texto: str) -> Diagnostico:
    r = _primera(texto, RE_TIPO)
    if not r:
        return Diagnostico()
    o, m = r
    valor = next(g for g in m.groups() if g)
    tipo = "tipo_2" if valor.upper() in ("2", "II") else "tipo_1"
    d = Diagnostico(cita=o, tipo=tipo)
    f = RE_FECHA_DG.search(o)
    if f:
        d.anio = int(f.group("anio"))
        if f.group("mes"):
            d.mes = MESES[f.group("mes").lower()]
    else:
        h = RE_HACE.search(o)
        if h:
            d.anios_atras = int(h.group(1) or h.group(2))
    return d


def _hba1c(texto: str) -> HbA1c:
    r = _primera(texto, RE_HBA1C)
    if not r:
        return HbA1c()
    o, m = r
    return HbA1c(cita=o, valor=_num(m.group(1)))


def _renal(texto: str) -> Renal:
    r = _primera(texto, RE_VFG)
    if r:
        o, m = r
        return Renal(cita=o, vfg=_num(m.group(1)))
    r = _primera(texto, RE_RENAL_GRAVE)
    if r:
        return Renal(cita=r[0], grave_explicita=True)
    return Renal()


def _embarazo(texto: str) -> Embarazo:
    for o in oraciones(texto):
        if RE_EMB_NEG.search(o):
            return Embarazo(cita=o, estado="no_embarazada")
        if RE_EMB_POS.search(o):
            return Embarazo(cita=o, estado="embarazada")
    return Embarazo()


def _insulina(texto: str) -> Insulina:
    lista_meds: str | None = None
    for o in oraciones(texto):
        if RE_INS_NEG.search(o):
            return Insulina(cita=o, estado="no_usa")
        if RE_INS_POS.search(o):
            return Insulina(cita=o, estado="usa")
        if RE_MEDICAMENTOS.search(o) and lista_meds is None:
            lista_meds = o
    if lista_meds and "insulin" not in lista_meds.lower():
        return Insulina(cita=lista_meds, estado="no_usa")
    return Insulina()


def _otro_estudio(texto: str) -> OtroEstudio:
    for o in oraciones(texto):
        if RE_EST_NO.search(o):
            return OtroEstudio(cita=o, estado="no_participa")
        if RE_EST_ACTUAL.search(o):
            return OtroEstudio(cita=o, estado="actual")
        if RE_EST_PASADO.search(o):
            e = OtroEstudio(cita=o, estado="terminado")
            f = RE_EST_FIN.search(o)
            if f:
                e.anio_fin = int(f.group("anio"))
                if f.group("mes"):
                    e.mes_fin = MESES[f.group("mes").lower()]
            return e
    return OtroEstudio()


def extraer(texto: str) -> Extraccion:
    """Extrae evidencia de un texto ya anonimizado."""
    return Extraccion(
        edad=_edad(texto),
        diagnostico=_diagnostico(texto),
        hba1c=_hba1c(texto),
        embarazo=_embarazo(texto),
        renal=_renal(texto),
        insulina=_insulina(texto),
        otro_estudio=_otro_estudio(texto),
    )
