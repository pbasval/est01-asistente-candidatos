"""Esquema común de extracción.

Lo usan el extractor de reglas y el LLM: cada criterio trae la cita textual (o null) y el
valor que se lee en ella. La evaluación de umbrales no está aquí, sino en `criterios.py`.
"""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field

EstadoCriterio = Literal["cumple", "no_cumple", "sin_info", "no_aplica"]
Resultado = Literal["candidato", "no_candidato", "revisar"]


class Edad(BaseModel):
    cita: Optional[str] = Field(None, description="Frase literal de la nota con la edad.")
    anios: Optional[int] = Field(None, description="Edad en años.")


class Diagnostico(BaseModel):
    cita: Optional[str] = Field(None, description="Frase literal con el tipo de diabetes y su fecha de diagnóstico.")
    tipo: Optional[Literal["tipo_2", "tipo_1", "otro"]] = Field(None, description="Tipo de diabetes mencionado.")
    anio: Optional[int] = Field(None, description="Año del diagnóstico, solo si aparece escrito.")
    mes: Optional[int] = Field(None, description="Mes del diagnóstico (1-12), solo si aparece escrito.")
    anios_atras: Optional[int] = Field(None, description="Años desde el diagnóstico si la nota dice 'hace N años' o 'de N años de evolución'.")


class HbA1c(BaseModel):
    cita: Optional[str] = Field(None, description="Frase literal con el valor de HbA1c o hemoglobina glicosilada.")
    valor: Optional[float] = Field(None, description="Valor de HbA1c en %.")


class Embarazo(BaseModel):
    cita: Optional[str] = Field(None, description="Frase literal sobre embarazo o test de embarazo.")
    estado: Optional[Literal["embarazada", "no_embarazada"]] = None


class Renal(BaseModel):
    cita: Optional[str] = Field(None, description="Frase literal con la VFG/TFG o con la insuficiencia renal.")
    vfg: Optional[float] = Field(None, description="Velocidad de filtración glomerular en mL/min.")
    grave_explicita: Optional[bool] = Field(None, description="True si la nota dice explícitamente insuficiencia renal grave, etapa 4-5 o diálisis, sin dar la VFG.")


class Insulina(BaseModel):
    cita: Optional[str] = Field(None, description="Frase literal sobre insulina o, si no se menciona, la lista de medicamentos.")
    estado: Optional[Literal["usa", "no_usa"]] = None


class OtroEstudio(BaseModel):
    cita: Optional[str] = Field(None, description="Frase literal sobre participación en estudios clínicos.")
    estado: Optional[Literal["actual", "terminado", "no_participa"]] = None
    anio_fin: Optional[int] = Field(None, description="Año en que terminó el estudio anterior, si aparece.")
    mes_fin: Optional[int] = Field(None, description="Mes (1-12) en que terminó el estudio anterior, si aparece.")


class Extraccion(BaseModel):
    edad: Edad = Field(default_factory=Edad)
    diagnostico: Diagnostico = Field(default_factory=Diagnostico)
    hba1c: HbA1c = Field(default_factory=HbA1c)
    embarazo: Embarazo = Field(default_factory=Embarazo)
    renal: Renal = Field(default_factory=Renal)
    insulina: Insulina = Field(default_factory=Insulina)
    otro_estudio: OtroEstudio = Field(default_factory=OtroEstudio)


class EvaluacionCriterio(BaseModel):
    estado: EstadoCriterio
    cita: Optional[str] = None
    motivo: str
