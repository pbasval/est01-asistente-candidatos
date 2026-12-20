# Bitácora de uso de IA

Herramienta: Cursor en modo agente, con selección automática de modelos. El LLM del producto es Gemini (`gemini-3.5-flash-lite`, nivel gratuito).

## Cómo trabajé

1. **Elección del problema.** Analicé los seis problemas con la IA, cruzando impacto para UC CHRISTUS, encaje con mi perfil (IA generativa, QA, GCP) y competencia esperada.
2. **Plan antes de código.** Pedí un plan por fases con criterios de aceptación y trampas del paquete identificadas leyendo las 60 notas y las 30 etiquetas.
3. **Reglas de proyecto** (`.cursor/rules/`): privacidad, dominio EST-01, convenciones de código y pruebas. Le dan a la IA el mismo contexto en cada paso.
4. **Fases cortas con pruebas.** Cada fase terminó con `pytest` en verde y un commit.

## Prompts clave (resumidos)

- «Analiza el paquete del Problema 3 y lista las trampas que una solución ingenua fallaría, con el ID de nota que la evidencia.»
- «El LLM solo extrae cita y valor; los umbrales y la decisión van en código determinista. Toda cita debe verificarse literal contra la nota original.»
- «Diseña un conjunto adversarial de 15 notas que el extractor de reglas falle y que un LLM debería resolver, y etiquétalas criterio a criterio.»
- Prompt del producto: ver `INSTRUCCIONES` en `src/est01/extractor_llm.py` (versión `v1`).

## Validación

- Comparación criterio a criterio del extractor de reglas contra las 30 etiquetas antes de introducir el LLM.
- Simulador de LLM con modos «caído» y «cita inventada» para probar el respaldo y la verificación literal sin red.
- Las respuestas reales de Gemini quedan en `outputs/cache_llm/` con el texto exacto enviado, para auditar privacidad y reproducir resultados.
- Prueba real del catálogo de modelos con dos claves gratuitas para elegir el modelo con cuota suficiente.

## Errores de la IA detectados y corregidos

| Qué propuso | Cómo lo detecté | Corrección |
|---|---|---|
| Separar oraciones con un patrón que rompía decimales con punto | Revisión del código | Nuevo patrón + prueba `test_oraciones_no_rompen_decimales_con_punto` |
| Ocultar RUT validando el dígito verificador | `LEEME.txt`: los RUT tienen DV inválido | Detección por formato + prueba con DV inválido |
| Modelo por defecto `gemini-2.5-flash` | Prueba real con dos claves: retirado para usuarios nuevos, Flash ≈20 consultas/día | `gemini-3.5-flash-lite` |
| Rotación de claves que alternaba indefinidamente | Revisión del código | Lógica corregida + prueba |
| Prompt que pide edad «con números»: falla con edades en palabras | Conjunto adversarial (ADV-04) | Documentado como límite; cae en «revisar» |
