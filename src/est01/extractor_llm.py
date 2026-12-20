"""Extractor con LLM (Gemini, nivel gratuito) y un simulador sin red.

El LLM solo extrae citas y valores con salida JSON validada por pydantic. Nunca recibe
texto sin anonimizar: si detecta un dato personal, se niega a enviarlo.
Cada respuesta se guarda en una caché versionada (`outputs/cache_llm/`) junto con el
texto enviado, para que la evaluación sea reproducible sin clave y auditable.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from dataclasses import dataclass
from pathlib import Path

from .datos import DIR_SALIDAS
from .extractor_reglas import extraer as extraer_reglas
from .modelos import Extraccion
from .pii import detectar_pii

VERSION_PROMPT = "v1"
MODELO_POR_DEFECTO = "gemini-3.5-flash-lite"
DIR_CACHE = DIR_SALIDAS / "cache_llm"

# Precio de referencia del nivel pagado (USD por millón de tokens), solo para estimar
# cuánto costaría fuera del nivel gratuito. Fuente: ai.google.dev/gemini-api/docs/pricing (dic-2026).
PRECIOS_USD_MILLON = {
    "gemini-3.5-flash-lite": {"entrada": 0.30, "salida": 2.50},
    "gemini-3.1-flash-lite": {"entrada": 0.25, "salida": 1.50},
    "gemini-2.5-flash-lite": {"entrada": 0.10, "salida": 0.40},
}

INSTRUCCIONES = """\
Eres un asistente que extrae evidencia de notas clínicas para el estudio ficticio EST-01.
No decides si la persona es candidata: solo extraes datos con su evidencia.

Para cada criterio devuelve:
- "cita": un fragmento COPIADO EXACTAMENTE de la nota (mismas palabras, tildes, comas, mayúsculas
  y unidades), lo más corto posible pero que contenga el dato. No resumas ni reescribas.
- los valores que se leen en esa cita.
Si la nota no menciona el dato, deja la cita y los valores en null. No inventes ni supongas.

Criterios:
- edad: edad actual en años, escrita con números en la nota.
- diagnostico: tipo de diabetes ("tipo 2", "DM2", "DM tipo II" = tipo_2; "tipo 1" = tipo_1) y fecha
  del diagnóstico. Usa anio/mes solo si están escritos. Si dice "hace N años" o "N años de evolución",
  usa anios_atras = N. No calcules fechas.
- hba1c: hemoglobina glicosilada/HbA1c en %. Si hay varias, usa la más reciente. La glicemia no es HbA1c.
- embarazo: "embarazada" si cursa embarazo; "no_embarazada" si se descarta (por ejemplo, test negativo).
- renal: VFG/TFG en mL/min. Si no hay número pero dice explícitamente insuficiencia renal grave,
  etapa 4-5 o diálisis, usa grave_explicita = true.
- insulina: uso ACTUAL. "usa" si hoy la recibe. "no_usa" si se niega ("Sin insulina", "No usa insulina")
  o si hay una lista de medicamentos actuales que no la incluye (cita esa lista).
- otro_estudio: "actual" si participa hoy; "terminado" si participó antes (con mes_fin y anio_fin si
  están escritos); "no_participa" si se niega.

Atención a negaciones, abreviaturas y valores antiguos. Los marcadores [NOMBRE], [TELEFONO], [CORREO]
y [RUT] son datos ocultos por privacidad: nunca los incluyas en una cita.
"""


class ErrorLLM(Exception):
    """El servicio de IA no respondió o respondió algo inválido."""


@dataclass
class RespuestaLLM:
    extraccion: Extraccion
    modelo: str
    tokens_entrada: int = 0
    tokens_salida: int = 0
    desde_cache: bool = False


def _clave_cache(modelo: str, texto: str) -> str:
    return hashlib.sha256(f"{modelo}|{VERSION_PROMPT}|{texto}".encode("utf-8")).hexdigest()[:24]


def _contenido(texto: str) -> str:
    return f"Nota clínica anonimizada:\n<<<\n{texto}\n>>>"


class ExtractorGemini:
    nombre = "gemini"

    def __init__(
        self,
        modelo: str | None = None,
        api_key: str | None = None,
        dir_cache: Path = DIR_CACHE,
        solo_cache: bool = False,
        reintentos: int = 2,
        rpm: int = 10,
    ) -> None:
        self.modelo = modelo or os.getenv("GEMINI_MODEL") or MODELO_POR_DEFECTO
        claves = [api_key or os.getenv("GEMINI_API_KEY"), None if api_key else os.getenv("GEMINI_API_KEY_2")]
        self.claves = [c for c in claves if c]
        self.api_key = self.claves[0] if self.claves else None
        self.dir_cache = dir_cache
        self.solo_cache = solo_cache
        self.reintentos = reintentos
        self.pausa = 60.0 / rpm if rpm else 0.0
        self._ultima_llamada = 0.0
        self._cliente = None

    def _cliente_genai(self):
        if self._cliente is None:
            if not self.api_key:
                raise ErrorLLM("Falta GEMINI_API_KEY (ver .env.example).")
            from google import genai

            self._cliente = genai.Client(api_key=self.api_key)
        return self._cliente

    def _rotar_clave(self) -> bool:
        """Ante cuota agotada pasa a la clave secundaria (solo suma cuota si es de otro proyecto)."""
        restantes = [c for c in self.claves if c != self.api_key]
        if not restantes:
            return False
        self.claves = restantes
        self.api_key, self._cliente = restantes[0], None
        return True

    def _leer_cache(self, clave: str) -> RespuestaLLM | None:
        ruta = self.dir_cache / f"{clave}.json"
        if not ruta.exists():
            return None
        d = json.loads(ruta.read_text(encoding="utf-8"))
        return RespuestaLLM(
            extraccion=Extraccion.model_validate(d["salida"]),
            modelo=d["modelo"],
            tokens_entrada=d["tokens_entrada"],
            tokens_salida=d["tokens_salida"],
            desde_cache=True,
        )

    def _guardar_cache(self, clave: str, texto: str, r: RespuestaLLM) -> None:
        self.dir_cache.mkdir(parents=True, exist_ok=True)
        registro = {
            "modelo": r.modelo,
            "version_prompt": VERSION_PROMPT,
            "entrada_enviada": _contenido(texto),
            "salida": r.extraccion.model_dump(),
            "tokens_entrada": r.tokens_entrada,
            "tokens_salida": r.tokens_salida,
        }
        (self.dir_cache / f"{clave}.json").write_text(
            json.dumps(registro, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def _esperar_turno(self) -> None:
        espera = self._ultima_llamada + self.pausa - time.monotonic()
        if espera > 0:
            time.sleep(espera)
        self._ultima_llamada = time.monotonic()

    def _llamar(self, texto: str) -> RespuestaLLM:
        from google.genai import types

        config = types.GenerateContentConfig(
            system_instruction=INSTRUCCIONES,
            temperature=0,
            response_mime_type="application/json",
            response_schema=Extraccion,
        )
        respuesta = self._cliente_genai().models.generate_content(
            model=self.modelo, contents=_contenido(texto), config=config
        )
        extraccion = respuesta.parsed if isinstance(respuesta.parsed, Extraccion) else None
        if extraccion is None:
            try:
                extraccion = Extraccion.model_validate_json(respuesta.text or "")
            except ValueError as e:
                raise ErrorLLM(f"Respuesta no válida del modelo: {e}") from e
        uso = respuesta.usage_metadata
        salida = (uso.candidates_token_count or 0) + (uso.thoughts_token_count or 0) if uso else 0
        return RespuestaLLM(
            extraccion=extraccion,
            modelo=self.modelo,
            tokens_entrada=(uso.prompt_token_count or 0) if uso else 0,
            tokens_salida=salida,
        )

    def extraer(self, texto_anonimizado: str) -> RespuestaLLM:
        fugas = detectar_pii(texto_anonimizado)
        if fugas:
            raise ErrorLLM(f"Envío bloqueado: el texto aún contiene datos personales ({fugas}).")
        clave = _clave_cache(self.modelo, texto_anonimizado)
        cacheada = self._leer_cache(clave)
        if cacheada:
            return cacheada
        if self.solo_cache:
            raise ErrorLLM("Sin respuesta en caché y modo solo-caché activo.")
        ultimo_error: Exception | None = None
        for intento in range(self.reintentos + 1):
            try:
                self._esperar_turno()
                r = self._llamar(texto_anonimizado)
                self._guardar_cache(clave, texto_anonimizado, r)
                return r
            except ErrorLLM as e:
                ultimo_error = e
            except Exception as e:  # red, cuota (429), servicio caído
                ultimo_error = e
                if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                    if not self._rotar_clave():
                        time.sleep(20 * (intento + 1))
                else:
                    time.sleep(2 * (intento + 1))
        raise ErrorLLM(f"Gemini no respondió tras {self.reintentos + 1} intentos: {ultimo_error}")


class ExtractorSimulado:
    """Modelo simulado y sin red, para pruebas y para demostrar el respaldo.

    modo="ok" devuelve la extracción de reglas; "caido" simula el servicio sin respuesta;
    "cita_inventada" altera las citas para probar la verificación literal.
    """

    nombre = "simulado"

    def __init__(self, modo: str = "ok") -> None:
        self.modo = modo
        self.modelo = f"simulado-{modo}"
        self.enviados: list[str] = []

    def extraer(self, texto_anonimizado: str) -> RespuestaLLM:
        fugas = detectar_pii(texto_anonimizado)
        if fugas:
            raise ErrorLLM(f"Envío bloqueado: el texto aún contiene datos personales ({fugas}).")
        self.enviados.append(_contenido(texto_anonimizado))
        if self.modo == "caido":
            raise ErrorLLM("Servicio simulado sin respuesta.")
        x = extraer_reglas(texto_anonimizado)
        if self.modo == "cita_inventada":
            for criterio in Extraccion.model_fields:
                campo = getattr(x, criterio)
                if campo.cita:
                    campo.cita = campo.cita.upper() + " (resumen)"
        return RespuestaLLM(extraccion=x, modelo=self.modelo)
