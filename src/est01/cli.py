"""Línea de comandos del asistente EST-01.

    python -m est01 evaluar --proveedor gemini        # usa Gemini (o su caché) y regenera outputs/
    python -m est01 evaluar --proveedor gemini --solo-cache   # reproducible sin clave
    python -m est01 evaluar --proveedor reglas        # sin IA
    python -m est01 aviso NOTA-003
    python -m est01 registrar AV-PAC-303 visto
    python -m est01 exportar-visor
"""

from __future__ import annotations

import argparse
import csv
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

from . import registro
from .datos import DIR_DATOS, DIR_SALIDAS, FECHA_REFERENCIA, RAIZ, cargar_etiquetas, cargar_notas
from .evaluacion import costos, errores, metricas, resultados_baseline, tabla_comparativa
from .extractor_llm import PRECIOS_USD_MILLON, ExtractorGemini, ExtractorSimulado
from .pipeline import procesar, procesar_todas

DIR_ADV = DIR_DATOS / "adversarial"
DIR_VISOR_DATOS = RAIZ / "visor" / "datos"


def _conjuntos():
    return {
        "paquete": (cargar_notas(), cargar_etiquetas()),
        "adversarial": (
            cargar_notas(DIR_ADV / "notas_adversariales.csv"),
            cargar_etiquetas(DIR_ADV / "etiquetas_adversariales.csv"),
        ),
    }


def _extractor(proveedor: str, solo_cache: bool):
    if proveedor == "gemini":
        return ExtractorGemini(solo_cache=solo_cache)
    if proveedor == "simulado":
        return ExtractorSimulado("ok")
    return None


def _guardar_json(ruta: Path, datos) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")


def _md_errores(errs: list[dict], titulo: str) -> str:
    lineas = [f"## {titulo}", ""]
    if not errs:
        return "\n".join(lineas + ["Sin errores.", ""])
    for e in errs:
        lineas.append(f"### {e['nota_id']}: esperado `{e['esperado']}`, obtenido `{e['obtenido']}`")
        for c in e["criterios_distintos"]:
            cita = f" Cita: «{c['cita']}»." if c["cita"] else ""
            lineas.append(f"- {c['criterio']}: esperado `{c['esperado']}`, obtenido `{c['obtenido']}`. {c['motivo'] or ''}{cita}")
        for m in e["motivos"]:
            if m.startswith("Verificación cruzada"):
                lineas.append(f"- {m}")
        lineas.append("")
    return "\n".join(lineas)


def cmd_evaluar(args) -> int:
    extractor = _extractor(args.proveedor, args.solo_cache)
    nombre_llm = extractor.nombre if extractor else None
    todas_metricas, todos_resultados, filas_tabla, md = {}, [], [], ["# Errores por conjunto", ""]
    resultados_llm_para_costos: list[dict] = []

    for conjunto, (notas, etiquetas) in _conjuntos().items():
        textos = {n.nota_id: n.texto for n in notas}
        variantes = {
            "regla_simple": resultados_baseline(notas),
            "reglas": procesar_todas(notas),
        }
        if extractor:
            variantes[f"{nombre_llm}_sin_cruce"] = procesar_todas(notas, extractor, verificacion_cruzada=False)
            variantes["sistema_final"] = procesar_todas(notas, extractor, verificacion_cruzada=True)
            resultados_llm_para_costos += variantes["sistema_final"]
        else:
            variantes["sistema_final"] = variantes["reglas"]

        todas_metricas[conjunto] = {v: metricas(rs, etiquetas, textos) for v, rs in variantes.items()}
        final = variantes["sistema_final"]
        todas_metricas[conjunto]["sistema_final"]["respaldos_usados"] = sum(r["respaldo"]["usado"] for r in final)
        for r in final:
            r["conjunto"] = conjunto
            et = etiquetas.get(r["nota_id"])
            r["etiqueta"] = et.resultado if et else None
        todos_resultados += final
        filas_tabla += [dict(f, conjunto=conjunto) for f in tabla_comparativa(variantes, etiquetas)]
        md.append(_md_errores(errores(final, etiquetas), f"{conjunto}: sistema final"))
        if extractor:
            md.append(_md_errores(errores(variantes[f"{nombre_llm}_sin_cruce"], etiquetas), f"{conjunto}: {nombre_llm} sin verificación cruzada"))
        md.append(_md_errores(errores(variantes["reglas"], etiquetas), f"{conjunto}: solo reglas"))
        md.append(_md_errores(errores(variantes["regla_simple"], etiquetas), f"{conjunto}: regla simple"))

    meta = {
        "generado": datetime.now().isoformat(timespec="seconds"),
        "fecha_referencia": FECHA_REFERENCIA.isoformat(),
        "proveedor": args.proveedor,
        "modelo": getattr(extractor, "modelo", None),
    }
    _guardar_json(DIR_SALIDAS / "metricas.json", {"meta": meta, "conjuntos": todas_metricas})
    _guardar_json(DIR_SALIDAS / "resultados.json", {"meta": meta, "resultados": todos_resultados})
    _guardar_json(DIR_SALIDAS / "costos.json", costos(resultados_llm_para_costos, PRECIOS_USD_MILLON))
    (DIR_SALIDAS / "errores.md").write_text("\n".join(md), encoding="utf-8")
    with open(DIR_SALIDAS / "tabla_resultados.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filas_tabla[0].keys()))
        w.writeheader()
        w.writerows(filas_tabla)

    _imprimir_resumen(todas_metricas)
    return 0


def _imprimir_resumen(todas: dict) -> None:
    for conjunto, variantes in todas.items():
        print(f"\n== {conjunto} ==")
        print(f"{'variante':<24}{'n':>4}{'críticos':>10}{'sens.cand':>11}{'exactitud':>11}{'crit.ok':>9}{'revisar':>9}{'citas':>9}")
        for v, m in variantes.items():
            print(
                f"{v:<24}{m['n']:>4}{m['errores_criticos']:>10}{str(m['sensibilidad_candidatos']):>11}"
                f"{str(m['exactitud']):>11}{str(m['exactitud_criterios_global']):>9}{str(m['enviados_a_revisar']):>9}{m['citas_validas']:>9}"
            )


def cmd_aviso(args) -> int:
    notas = {n.nota_id: n for notas, _ in _conjuntos().values() for n in notas}
    if args.nota_id not in notas:
        print(f"No existe {args.nota_id}", file=sys.stderr)
        return 1
    r = procesar(notas[args.nota_id], _extractor(args.proveedor, args.solo_cache))
    print(f"Resultado: {r['resultado']}")
    for c, e in r["criterios"].items():
        print(f"  {c:<13} {e['estado']:<10} {e['cita'] or ''}")
    print("\nAviso:", r["aviso"]["texto"] if r["aviso"] else "(no corresponde avisar)")
    return 0


def cmd_registrar(args) -> int:
    paciente_id = args.aviso_id.removeprefix("AV-")
    evento = registro.registrar(args.aviso_id, paciente_id, args.medico, args.accion, args.comentario)
    print(json.dumps(evento, ensure_ascii=False))
    return 0


def cmd_exportar_visor(_args) -> int:
    DIR_VISOR_DATOS.mkdir(parents=True, exist_ok=True)
    for nombre in ("resultados.json", "metricas.json", "costos.json"):
        shutil.copy(DIR_SALIDAS / nombre, DIR_VISOR_DATOS / nombre)
    print(f"Datos copiados a {DIR_VISOR_DATOS}")
    return 0


def main(argv: list[str] | None = None) -> int:
    load_dotenv(RAIZ / ".env")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="est01", description="Asistente de candidatos al estudio EST-01")
    sub = p.add_subparsers(dest="comando", required=True)

    def _proveedor(sp):
        sp.add_argument("--proveedor", choices=("gemini", "reglas", "simulado"), default="gemini")
        sp.add_argument("--solo-cache", action="store_true", help="No llama a la API: usa solo respuestas guardadas.")

    e = sub.add_parser("evaluar", help="Procesa todas las notas y regenera outputs/")
    _proveedor(e)
    e.set_defaults(func=cmd_evaluar)

    a = sub.add_parser("aviso", help="Muestra evidencia y aviso de una nota")
    a.add_argument("nota_id")
    _proveedor(a)
    a.set_defaults(func=cmd_aviso)

    r = sub.add_parser("registrar", help="Registra la acción del médico sobre un aviso")
    r.add_argument("aviso_id")
    r.add_argument("accion", choices=registro.ACCIONES)
    r.add_argument("--medico", default="MED-01")
    r.add_argument("--comentario", default="")
    r.set_defaults(func=cmd_registrar)

    v = sub.add_parser("exportar-visor", help="Copia los resultados al visor estático")
    v.set_defaults(func=cmd_exportar_visor)

    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
