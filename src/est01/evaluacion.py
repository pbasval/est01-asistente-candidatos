"""Evaluación contra las notas etiquetadas (regla R8, CA1, CA7).

Métrica principal: errores críticos (un candidato etiquetado que el sistema deja como
`no_candidato`) y sensibilidad de candidatos. Se eligen porque el costo de los errores es
asimétrico: perder un candidato no se recupera, mientras que un `revisar` de más solo cuesta
minutos de revisión humana. Se reportan además exactitud global y por criterio, validez de
citas, fugas de datos personales y la proporción enviada a revisar.
"""

from __future__ import annotations

import json
from collections import Counter

from . import baseline
from .datos import CRITERIOS, Etiqueta, Nota
from .pii import anonimizar, detectar_pii

CLASES = ("candidato", "revisar", "no_candidato")


def resultados_baseline(notas: list[Nota]) -> list[dict]:
    salida = []
    for n in notas:
        resultado, ev = baseline.clasificar(anonimizar(n.texto).texto, n.sexo_biologico_codigo)
        salida.append({
            "nota_id": n.nota_id,
            "resultado": resultado,
            "criterios": {c: {"estado": e.estado, "cita": None} for c, e in ev.items()},
        })
    return salida


def metricas(resultados: list[dict], etiquetas: dict[str, Etiqueta], textos: dict[str, str]) -> dict:
    evaluados = [r for r in resultados if r["nota_id"] in etiquetas]
    n = len(evaluados)
    matriz = {real: {pred: 0 for pred in CLASES} for real in CLASES}
    aciertos_criterio: Counter[str] = Counter()
    citas_total = citas_validas = 0
    criticos, falsos_candidatos = [], []
    for r in evaluados:
        et = etiquetas[r["nota_id"]]
        matriz[et.resultado][r["resultado"]] += 1
        if et.resultado == "candidato" and r["resultado"] == "no_candidato":
            criticos.append(r["nota_id"])
        if r["resultado"] == "candidato" and et.resultado != "candidato":
            falsos_candidatos.append(r["nota_id"])
        for c in CRITERIOS:
            aciertos_criterio[c] += r["criterios"][c]["estado"] == et.criterios[c]
            cita = r["criterios"][c].get("cita")
            if cita:
                citas_total += 1
                citas_validas += cita in textos[r["nota_id"]]
    candidatos_reales = sum(matriz["candidato"].values())
    pred_candidato = sum(matriz[real]["candidato"] for real in CLASES)
    aciertos = sum(matriz[c][c] for c in CLASES)
    return {
        "n": n,
        "errores_criticos": len(criticos),
        "notas_error_critico": criticos,
        "sensibilidad_candidatos": round(matriz["candidato"]["candidato"] / candidatos_reales, 3) if candidatos_reales else None,
        "precision_candidatos": round(matriz["candidato"]["candidato"] / pred_candidato, 3) if pred_candidato else None,
        "falsos_candidatos": falsos_candidatos,
        "exactitud": round(aciertos / n, 3) if n else None,
        "enviados_a_revisar": round(sum(matriz[real]["revisar"] for real in CLASES) / n, 3) if n else None,
        "exactitud_por_criterio": {c: round(aciertos_criterio[c] / n, 3) for c in CRITERIOS} if n else {},
        "exactitud_criterios_global": round(sum(aciertos_criterio.values()) / (n * len(CRITERIOS)), 3) if n else None,
        "citas_validas": f"{citas_validas}/{citas_total}",
        "fugas_datos_personales": len(detectar_pii(json.dumps(evaluados, ensure_ascii=False))),
        "matriz_confusion": matriz,
    }


def errores(resultados: list[dict], etiquetas: dict[str, Etiqueta]) -> list[dict]:
    lista = []
    for r in resultados:
        et = etiquetas.get(r["nota_id"])
        if not et or r["resultado"] == et.resultado:
            continue
        lista.append({
            "nota_id": r["nota_id"],
            "esperado": et.resultado,
            "obtenido": r["resultado"],
            "criterios_distintos": [
                {
                    "criterio": c,
                    "esperado": et.criterios[c],
                    "obtenido": r["criterios"][c]["estado"],
                    "cita": r["criterios"][c].get("cita"),
                    "motivo": r["criterios"][c].get("motivo"),
                }
                for c in CRITERIOS
                if r["criterios"][c]["estado"] != et.criterios[c]
            ],
            "motivos": r.get("motivos", []),
        })
    return lista


def costos(resultados: list[dict], precios: dict[str, dict[str, float]]) -> dict:
    con_tokens = [r["tokens"] for r in resultados if r.get("tokens")]
    if not con_tokens:
        return {"notas_con_llm": 0}
    entrada = sum(t["entrada"] for t in con_tokens)
    salida = sum(t["salida"] for t in con_tokens)
    modelo = con_tokens[0]["modelo"]
    precio = precios.get(modelo)
    n = len(con_tokens)
    costo_pagado = (entrada * precio["entrada"] + salida * precio["salida"]) / 1e6 if precio else None
    return {
        "modelo": modelo,
        "notas_con_llm": n,
        "tokens_entrada_promedio": round(entrada / n),
        "tokens_salida_promedio": round(salida / n),
        "costo_nivel_gratuito_usd": 0.0,
        "costo_equivalente_nivel_pagado_usd_por_nota": round(costo_pagado / n, 6) if precio else None,
        "costo_equivalente_nivel_pagado_usd_1000_notas": round(costo_pagado / n * 1000, 3) if precio else None,
    }


def tabla_comparativa(variantes: dict[str, list[dict]], etiquetas: dict[str, Etiqueta]) -> list[dict]:
    filas = []
    ids = [r["nota_id"] for r in next(iter(variantes.values())) if r["nota_id"] in etiquetas]
    por_variante: dict[str, dict[str, str]] = {v: {r["nota_id"]: r["resultado"] for r in rs} for v, rs in variantes.items()}
    for nota_id in ids:
        fila = {"nota_id": nota_id, "esperado": etiquetas[nota_id].resultado}
        fila.update({v: por_variante[v][nota_id] for v in variantes})
        filas.append(fila)
    return filas
