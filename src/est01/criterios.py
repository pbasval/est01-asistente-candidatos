"""Motor determinista de criterios EST-01 (regla R1).

Recibe una extracción ya verificada y aplica umbrales y fechas. Cuando la granularidad
de la fecha no permite decidir, el criterio queda en `sin_info` (regla R5: ante la duda, revisar).
"""

from __future__ import annotations

from datetime import date

from .datos import FECHA_REFERENCIA, SEXO_HOMBRE
from .modelos import EvaluacionCriterio as Ev
from .modelos import Extraccion

EDAD_MIN, EDAD_MAX = 40, 75
HBA1C_MIN, HBA1C_MAX = 7.5, 10.0
VFG_GRAVE = 30.0
EDAD_SIN_EMBARAZO = 50
MESES_DIAGNOSTICO = 12
MESES_OTRO_ESTUDIO = 6


def _meses_desde(anio: int, mes: int, ref: date) -> int:
    return (ref.year - anio) * 12 + (ref.month - mes)


def evaluar_edad(x: Extraccion) -> Ev:
    e = x.edad
    if e.anios is None:
        return Ev(estado="sin_info", motivo="La nota no indica la edad.")
    if EDAD_MIN <= e.anios <= EDAD_MAX:
        return Ev(estado="cumple", cita=e.cita, motivo=f"{e.anios} años está entre {EDAD_MIN} y {EDAD_MAX}.")
    return Ev(estado="no_cumple", cita=e.cita, motivo=f"{e.anios} años está fuera del rango {EDAD_MIN}-{EDAD_MAX}.")


def evaluar_diagnostico(x: Extraccion, ref: date) -> Ev:
    d = x.diagnostico
    if d.tipo is None:
        return Ev(estado="sin_info", motivo="La nota no menciona el tipo de diabetes.")
    if d.tipo != "tipo_2":
        return Ev(estado="no_cumple", cita=d.cita, motivo="La diabetes registrada no es tipo 2.")
    if d.anio is not None and d.mes is not None:
        meses = _meses_desde(d.anio, d.mes, ref)
        if meses > MESES_DIAGNOSTICO:
            return Ev(estado="cumple", cita=d.cita, motivo=f"DM2 diagnosticada hace {meses} meses.")
        if meses < MESES_DIAGNOSTICO:
            return Ev(estado="no_cumple", cita=d.cita, motivo=f"DM2 diagnosticada hace {meses} meses (menos de 1 año).")
        return Ev(estado="sin_info", cita=d.cita, motivo="Diagnóstico hace justo 12 meses: el mes no basta para saber si cumple 1 año.")
    if d.anio is not None:
        anios = ref.year - d.anio
        if anios >= 2:
            return Ev(estado="cumple", cita=d.cita, motivo=f"DM2 diagnosticada en {d.anio}.")
        if anios <= 0:
            return Ev(estado="no_cumple", cita=d.cita, motivo=f"DM2 diagnosticada en {d.anio} (menos de 1 año).")
        return Ev(estado="sin_info", cita=d.cita, motivo=f"Diagnóstico en {d.anio} sin mes: no se puede saber si cumple 1 año.")
    if d.anios_atras is not None:
        if d.anios_atras >= 1:
            return Ev(estado="cumple", cita=d.cita, motivo=f"DM2 de {d.anios_atras} año(s) de evolución.")
        return Ev(estado="no_cumple", cita=d.cita, motivo="DM2 de menos de 1 año de evolución.")
    return Ev(estado="sin_info", cita=d.cita, motivo="DM2 mencionada sin fecha de diagnóstico.")


def evaluar_hba1c(x: Extraccion) -> Ev:
    h = x.hba1c
    if h.valor is None:
        return Ev(estado="sin_info", motivo="La nota no informa HbA1c.")
    v = f"{h.valor:g}".replace(".", ",")
    if HBA1C_MIN <= h.valor <= HBA1C_MAX:
        return Ev(estado="cumple", cita=h.cita, motivo=f"HbA1c {v} % está entre 7,5 y 10,0 %.")
    return Ev(estado="no_cumple", cita=h.cita, motivo=f"HbA1c {v} % está fuera del rango 7,5-10,0 %.")


def evaluar_embarazo(x: Extraccion, sexo: int) -> Ev:
    if sexo == SEXO_HOMBRE:
        return Ev(estado="no_aplica", motivo="No aplica: hombre (sexo biológico 1).")
    if x.edad.anios is not None and x.edad.anios > EDAD_SIN_EMBARAZO:
        return Ev(estado="no_aplica", motivo=f"No aplica: mayor de {EDAD_SIN_EMBARAZO} años.")
    e = x.embarazo
    if e.estado == "embarazada":
        return Ev(estado="cumple", cita=e.cita, motivo="La nota registra embarazo.")
    if e.estado == "no_embarazada":
        return Ev(estado="no_cumple", cita=e.cita, motivo="La nota descarta embarazo.")
    return Ev(estado="sin_info", motivo="Mujer de 50 años o menos sin registro de embarazo o test.")


def evaluar_renal(x: Extraccion) -> Ev:
    r = x.renal
    if r.vfg is not None:
        v = f"{r.vfg:g}"
        if r.vfg < VFG_GRAVE:
            return Ev(estado="cumple", cita=r.cita, motivo=f"VFG {v} mL/min es menor a 30: insuficiencia renal grave.")
        return Ev(estado="no_cumple", cita=r.cita, motivo=f"VFG {v} mL/min no es menor a 30.")
    if r.grave_explicita:
        return Ev(estado="cumple", cita=r.cita, motivo="La nota describe insuficiencia renal grave.")
    return Ev(estado="sin_info", motivo="La nota no informa función renal.")


def evaluar_insulina(x: Extraccion) -> Ev:
    i = x.insulina
    if i.estado == "usa":
        return Ev(estado="cumple", cita=i.cita, motivo="Usa insulina.")
    if i.estado == "no_usa":
        return Ev(estado="no_cumple", cita=i.cita, motivo="No usa insulina.")
    return Ev(estado="sin_info", motivo="La nota no permite saber si usa insulina.")


def evaluar_otro_estudio(x: Extraccion, ref: date) -> Ev:
    o = x.otro_estudio
    if o.estado == "actual":
        return Ev(estado="cumple", cita=o.cita, motivo="Participa actualmente en otro estudio.")
    if o.estado == "no_participa":
        return Ev(estado="no_cumple", cita=o.cita, motivo="No participa en otros estudios.")
    if o.estado == "terminado":
        if o.anio_fin is not None and o.mes_fin is not None:
            meses = _meses_desde(o.anio_fin, o.mes_fin, ref)
            if meses > MESES_OTRO_ESTUDIO:
                return Ev(estado="no_cumple", cita=o.cita, motivo=f"El estudio anterior terminó hace {meses} meses (más de 6).")
            if meses < MESES_OTRO_ESTUDIO:
                return Ev(estado="cumple", cita=o.cita, motivo=f"El estudio anterior terminó hace {meses} meses (menos de 6).")
            return Ev(estado="sin_info", cita=o.cita, motivo="Terminó hace justo 6 meses: el mes no basta para decidir.")
        if o.anio_fin is not None and o.anio_fin < ref.year:
            return Ev(estado="no_cumple", cita=o.cita, motivo=f"El estudio anterior terminó en {o.anio_fin} (más de 6 meses).")
        return Ev(estado="sin_info", cita=o.cita, motivo="Participó en otro estudio sin fecha de término clara.")
    return Ev(estado="sin_info", motivo="La nota no menciona participación en otros estudios.")


def evaluar(x: Extraccion, sexo: int, ref: date = FECHA_REFERENCIA) -> dict[str, Ev]:
    return {
        "edad": evaluar_edad(x),
        "diagnostico": evaluar_diagnostico(x, ref),
        "hba1c": evaluar_hba1c(x),
        "embarazo": evaluar_embarazo(x, sexo),
        "renal": evaluar_renal(x),
        "insulina": evaluar_insulina(x),
        "otro_estudio": evaluar_otro_estudio(x, ref),
    }
