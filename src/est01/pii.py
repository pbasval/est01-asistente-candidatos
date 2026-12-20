"""Ocultamiento de datos personales (regla R6).

Se ejecuta antes de cualquier otro procesamiento. Detecta por formato, nunca validando
el dígito verificador del RUT: los RUT del paquete son inventados y su DV es inválido.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

MARCADORES = {
    "correo": "[CORREO]",
    "rut": "[RUT]",
    "telefono": "[TELEFONO]",
    "nombre": "[NOMBRE]",
}

_LETRA_MAY = "A-ZÁÉÍÓÚÑÜ"
_LETRA_MIN = "a-záéíóúñü"
_PALABRA_NOMBRE = rf"[{_LETRA_MAY}][{_LETRA_MIN}]+"
_NOMBRE = rf"{_PALABRA_NOMBRE}(?:\s+(?:de\s+(?:la\s+|los\s+)?)?{_PALABRA_NOMBRE}){{1,4}}"

_DISPARADORES_NOMBRE = (
    r"datos de contacto\s*:"
    r"|contacto\s*:"
    r"|nombre(?: completo)?\s*:"
    r"|paciente\s*:"
    r"|acompañante\s*:"
    r"|tutor(?:a)?\s*:"
    r"|familiar\s*:"
    r"|sr\.|sra\.|srta\.|don\b|doña\b"
)

PATRONES: dict[str, re.Pattern[str]] = {
    "correo": re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"),
    "rut": re.compile(
        r"(?<![\w.])\d{1,2}(?:\.\d{3}){2}\s*-\s*[\dkK](?![\w])"
        r"|(?<![\w.])\d{7,8}\s*-\s*[\dkK](?![\w])"
        r"|(?i:\brut\b\s*:?\s*)\d{1,2}\.?\d{3}\.?\d{3}\s*-?\s*[\dkK]\b"
    ),
    "telefono": re.compile(
        r"(?<![\w])\+?\s?56[\s-]?(?:\(?\d{1,2}\)?[\s-]?)?\d{4}[\s-]?\d{4}(?![\w])"
        r"|(?<![\w,.])9[\s-]?\d{4}[\s-]?\d{4}(?![\w])"
        r"|(?<![\w,.])\(?0?2\)?[\s-]?2\d{3}[\s-]?\d{4}(?![\w])"
    ),
    "nombre": re.compile(rf"(?i:(?:{_DISPARADORES_NOMBRE}))\s*(?P<nombre>{_NOMBRE})"),
}


@dataclass
class Anonimizacion:
    texto: str
    conteo: dict[str, int] = field(default_factory=dict)

    @property
    def total(self) -> int:
        return sum(self.conteo.values())


def anonimizar(texto: str) -> Anonimizacion:
    """Reemplaza correos, RUT, teléfonos y nombres por marcadores. No conserva los originales."""
    conteo: dict[str, int] = {}
    resultado = texto
    for tipo in ("correo", "rut", "telefono"):
        resultado, n = PATRONES[tipo].subn(MARCADORES[tipo], resultado)
        if n:
            conteo[tipo] = n

    def _reemplazar_nombre(m: re.Match[str]) -> str:
        inicio = m.start("nombre") - m.start()
        return m.group(0)[:inicio] + MARCADORES["nombre"]

    resultado, n = PATRONES["nombre"].subn(_reemplazar_nombre, resultado)
    if n:
        conteo["nombre"] = n
    return Anonimizacion(texto=resultado, conteo=conteo)


def detectar_pii(texto: str) -> list[str]:
    """Tipos de dato personal que aún aparecen en un texto (para auditar salidas)."""
    return [tipo for tipo, patron in PATRONES.items() if patron.search(texto)]


def contiene_marcador(texto: str) -> bool:
    return any(m in texto for m in MARCADORES.values())
