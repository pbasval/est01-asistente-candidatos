# EST-01 · Aviso al médico de un posible candidato a estudio clínico

**Autor:** Pablo Bascuñán · Desafío técnico UC CHRISTUS · Problema 3 (IA y datos)

Asistente que lee una nota clínica, la compara con los criterios del estudio ficticio EST-01 y avisa al médico tratante cuando la persona **podría** ser candidata, mostrando la frase exacta de la nota que respalda cada criterio. La decisión siempre es de las personas: el asistente no contacta pacientes ni descarta a nadie sin evidencia.

- **Demo (visor de evidencia):** https://est01-visor.vercel.app
- **Repositorio:** https://github.com/pbasval/est01-asistente-candidatos
- Datos 100 % ficticios.

## Resultado en una línea

En las 30 notas etiquetadas del paquete, el sistema clasifica bien las 30 y no deja **ningún candidato como «no candidato»**, con las 183 citas verificadas como literales. La regla simple de palabras clave acierta solo el 50 % y pierde 2 candidatos. En 15 notas difíciles escritas por mí (abreviaturas, negaciones, nombres comerciales), Gemini sube la sensibilidad de candidatos de 29 % a 86 % frente al extractor de reglas, sin errores críticos.

---

## Cómo ejecutar

Requisitos: Python 3.11+.

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows  (Linux/Mac: source .venv/bin/activate)
pip install -e ".[dev]"

python -m pytest -q                                   # 83 pruebas, sin red
python -m est01 evaluar --proveedor gemini --solo-cache   # reproduce la evaluación SIN clave
python -m est01 aviso NOTA-003 --solo-cache           # evidencia y aviso de una nota
python -m est01 registrar AV-PAC-303 acepta_evaluar --medico MED-04
python -m est01 exportar-visor                        # copia outputs/ al visor
python -m http.server -d visor 8000                   # visor en http://localhost:8000
```

- `--solo-cache` usa las respuestas reales de Gemini guardadas en `outputs/cache_llm/` (cada archivo incluye el texto anonimizado que se envió). Así cualquiera reproduce exactamente los resultados del README sin clave ni costo.
- Para llamar a Gemini de verdad: copiar `.env.example` a `.env` y poner una clave gratuita de [Google AI Studio](https://aistudio.google.com/apikey) (no requiere tarjeta). Luego `python -m est01 evaluar --proveedor gemini`.
- `--proveedor reglas` funciona sin IA; `--proveedor simulado` usa un modelo simulado sin red.

Salidas en `outputs/`: `resultados.json` (por nota: criterios, citas, resultado, aviso), `metricas.json`, `tabla_resultados.csv`, `errores.md`, `costos.json`.

---

## 1. Arquitectura elegida y modelo de priorización

### Arquitectura

```mermaid
flowchart LR
  nota[Nota original] --> pii[Anonimizador]
  pii --> llm[Gemini: extrae cita y valor]
  pii --> reglas[Extractor de reglas]
  llm --> verif[Verificación de citas literales y números]
  verif --> motor[Criterios deterministas]
  motor --> decision[Decisión R4/R5]
  reglas --> cruce[Verificación cruzada]
  decision --> cruce
  cruce --> aviso[Aviso de 60 palabras o menos]
  cruce --> salida[resultados.json y visor]
  aviso --> registro[Registro de acciones del médico]
```

| Módulo (`src/est01/`) | Responsabilidad |
|---|---|
| `pii.py` | Oculta nombres, teléfonos, correos y RUT **antes** de todo. Detecta por formato (los RUT del paquete tienen DV inválido). |
| `extractor_llm.py` | Gemini con salida JSON validada por pydantic, temperatura 0, caché versionada, reintentos, clave secundaria ante cuota agotada y bloqueo si el texto aún tiene datos personales. |
| `extractor_reglas.py` | Patrones deterministas: respaldo si la IA falla y segunda opinión. |
| `citas.py` | Una cita solo vale si es subcadena literal de la nota original, sin marcadores de anonimización, y si el número declarado está escrito dentro de ella. Si no, el criterio pasa a «sin información». |
| `criterios.py` | Umbrales y fechas (fecha de referencia 16-12-2026). |
| `decision.py` | Candidato / no candidato / revisar. |
| `aviso.py`, `registro.py` | Aviso al médico y registro de solo agregar (visto, acepta evaluar, descarta). |
| `evaluacion.py`, `baseline.py` | Métricas y regla simple de palabras clave. |
| `cie10.py` | Codifica el diagnóstico: E11 (DM2) o E10 (DM1). |

### Decisiones principales

1. **La IA propone, el código decide.** El LLM solo extrae la cita y el valor de cada criterio. Rangos, fechas y la decisión final son código determinista y probado. Así un error del modelo no puede convertirse en una regla de negocio mal aplicada.
2. **Citas verificadas por construcción (CA2).** No confío en que el modelo copie bien: cada cita se busca literalmente en la nota y cada número debe estar escrito en su cita. En la evaluación, el 100 % de las citas que llegan a la salida son literales.
3. **Ante la duda, revisar (R5).** «Sin información» nunca es «no cumple». Un «no candidato» solo sale de un criterio con cita verificada. Además, si Gemini descarta a un paciente y el extractor de reglas no confirma ese descarte, el caso pasa a «revisar» (verificación cruzada).
4. **Aviso con plantilla, no con LLM.** El aviso al médico se arma con código: garantiza 60 palabras o menos, usa solo `PAC-###` y no puede arrastrar datos personales.
5. **Gemini en nivel gratuito.** `gemini-3.5-flash-lite` (≈500 consultas/día gratis). Probé el catálogo con dos claves: los modelos Flash tienen solo ≈20 consultas/día y `gemini-2.5-flash` ya está retirado para usuarios nuevos.
6. **Reproducible sin clave.** La caché versionada (modelo + versión del prompt + texto anonimizado) permite repetir la evaluación sin red y auditar exactamente qué se envió.

### Supuestos

- Fecha de referencia 16-12-2026 (`LEEME.txt`).
- Diagnóstico «hace 1 año o más» con fecha mes/año: más de 12 meses cumple, menos de 12 no cumple, **justo 12 meses queda «sin información»** porque el mes no basta para saberlo. Igual criterio para «otro estudio en los últimos 6 meses».
- Embarazo no aplica a hombres (código 1) ni a mayores de 50; a los 50 años exactos sí aplica.
- Insulina: cuenta el uso actual. Una lista de medicamentos sin insulina equivale a «no usa» (así lo indica `criterios_EST-01.md`).
- Si hay varios valores de HbA1c, vale el más reciente.

### Modelo de priorización: qué error importa más

**Métrica principal: errores críticos** (candidato real que queda como «no candidato», objetivo 0) y **sensibilidad de candidatos**. El costo de los errores es asimétrico: un candidato perdido no se recupera, mientras que un «revisar» de más cuesta un par de minutos de un médico. Por eso también reporto la proporción enviada a revisar, que es el costo de esa prudencia. Como complemento: exactitud por paciente, exactitud por criterio, citas literales y fugas de datos personales.

Esa priorización gobierna el diseño: ante la duda se prefiere «revisar» (R5), un «no candidato» exige cita verificada, y la verificación cruzada frena cualquier descarte que el segundo extractor no confirme.

### Privacidad por construcción (R6, CA3)

- El texto se anonimiza **antes** de cualquier otro paso. Las 10 notas con datos inventados quedan con `[NOMBRE]`, `[TELEFONO]`, `[CORREO]`, `[RUT]`.
- El cliente de Gemini **se niega a enviar** un texto en el que aún detecte datos personales (defensa en profundidad).
- Salidas, avisos, visor y caché contienen solo el texto anonimizado y el código `PAC-###`. Hay pruebas que lo verifican sobre todo lo generado, incluida la caché con lo enviado al modelo.
- Una cita que contenga un marcador se descarta.
- En el nivel gratuito, Google puede usar lo enviado para mejorar sus productos. Por eso solo viaja texto ficticio y ya anonimizado; con datos reales correspondería el nivel pagado (que no se usa para entrenar) o un modelo local.
- La clave vive solo en `.env`, ignorado por git.

### Costo

`gemini-3.5-flash-lite`, nivel gratuito: **US$ 0**. Promedio por nota: 686 tokens de entrada y 295 de salida. Al precio del nivel pagado serían **≈US$ 0,00094 por nota (≈US$ 0,94 cada 1.000 notas)**.

---

## 2. Cómo validé los casos límite y probé el flujo completo

Validé en tres capas: (a) evaluación etiquetada contra el paquete y contra un conjunto adversarial propio, (b) explicación caso por caso de los errores, y (c) pruebas automáticas sin red para cada criterio de aceptación (CA1–CA7) y para los casos límite.

### Resultados en el paquete del desafío (30 notas etiquetadas: 10 candidatos, 14 no candidatos, 6 revisar)

| Variante | Errores críticos | Sensibilidad candidatos | Exactitud | Criterios correctos | Enviados a revisar | Citas literales |
|---|---|---|---|---|---|---|
| Regla simple de palabras clave | **2** | 80 % | 50 % | 87,6 % | 3,3 % | — |
| Extractor de reglas | 0 | 100 % | 100 % | 100 % | 20 % | 183/183 |
| Gemini sin verificación cruzada | 0 | 100 % | 100 % | 100 % | 20 % | 183/183 |
| **Sistema final** (Gemini + verificación) | **0** | **100 %** | **100 %** | **100 %** | 20 % | **183/183** |

Fugas de datos personales: 0 en todas las variantes. El 20 % a revisar corresponde exactamente a las 6 notas etiquetadas como «revisar».

### Conjunto adversarial propio (15 notas, `data/adversarial/`)

Las 60 notas del paquete siguen casi la misma plantilla, así que un buen extractor de patrones acierta todo y no se ve el aporte de la IA. Escribí 15 notas más difíciles y las etiqueté criterio a criterio (detalle en [`data/adversarial/LEEME.md`](data/adversarial/LEEME.md)).

| Variante | Errores críticos | Sensibilidad candidatos | Exactitud | Criterios correctos | Enviados a revisar |
|---|---|---|---|---|---|
| Regla simple de palabras clave | **2** | 71 % | 53 % | 86,7 % | 0 % |
| Extractor de reglas | **1** | 29 % | 40 % | 88,6 % | 60 % |
| Gemini sin verificación cruzada | 0 | 86 % | 87 % | 97,1 % | 27 % |
| **Sistema final** | **0** | **86 %** | 67 % | 97,1 % | 47 % |

Lectura: Gemini entiende abreviaturas, «insulina suspendida», el valor de HbA1c más reciente, «Lantus» como insulina y «gestante» como embarazo, donde las reglas fallan. La verificación cruzada baja la exactitud de 87 % a 67 % porque manda a «revisar» tres descartes correctos que las reglas no supieron confirmar: es el precio, deliberado, de que ningún candidato se pierda por un error del modelo.

### Errores explicados

El listado completo está en [`outputs/errores.md`](outputs/errores.md).

#### Error 1 · ADV-04: edad escrita en palabras → «revisar» (esperado: candidato)

La nota dice «Paciente mujer de sesenta y dos años». Mi prompt pide la edad «escrita con números» y además `citas.py` exige que el número esté escrito en la cita, así que el criterio queda «sin información». Al faltar la edad, tampoco se puede saber si aplica el criterio de embarazo. **Es un error seguro:** termina en revisar, no en descarte. Mejora posible: normalizar números escritos en palabras antes de verificar.

#### Error 2 · ADV-11: «6 meses de evolución» → «revisar» (esperado: no candidato)

El esquema solo tiene año, mes o «años atrás». Gemini citó bien «Diabetes mellitus tipo 2 de 6 meses de evolución», pero no tenía campo para los meses y el criterio quedó «sin información». Mejora: agregar `meses_atras` al esquema. Otra vez el error cae del lado seguro.

#### Error 3 · ADV-15 (también ADV-06 y ADV-14): la verificación cruzada frena un descarte correcto

En ADV-15 Gemini reconoce que «Lantus 20 UI en la noche» es insulina y descarta correctamente. El extractor de reglas no conoce el nombre comercial y no confirma el descarte, así que el sistema final lo manda a «revisar». Es el comportamiento diseñado: preferí perder exactitud antes que arriesgar un candidato. Si con más datos el modelo demuestra ser confiable, la verificación cruzada se puede desactivar (`verificacion_cruzada=False`).

#### Error de la línea base · NOTA-035 y NOTA-052 (regla simple)

«Participó en un estudio que terminó en enero de 2025» contiene la palabra «particip», y la regla simple lo trata como exclusión: descarta a dos candidatos reales. El sistema lee la fecha y ve que pasaron más de 6 meses.

#### Error del extractor de reglas · ADV-02

«Insulina glargina suspendida en marzo de 2025» activa el patrón de insulina y descarta a un candidato: es el único error crítico de todas las variantes que usan reglas. Gemini entiende que la insulina fue suspendida.

### Pruebas automáticas y casos límite

83 pruebas automáticas (`python -m pytest -q`), todas sin red:

| Criterio | Pruebas |
|---|---|
| CA1 | `test_evaluacion.py`: 0 errores críticos con reglas y con las respuestas reales de Gemini en caché. |
| CA2 | `test_citas.py`, `test_pipeline.py`: todas las citas son literales; una cita inventada o con un número que no está en ella se descarta y el paciente termina en «revisar», nunca en «no candidato». |
| CA3 | `test_pii.py`, `test_pipeline.py`, `test_evaluacion.py`: las 10 notas con datos personales, RUT con DV inválido y otros formatos; nada llega al modelo, a la salida, a la caché ni a los datos del visor. |
| CA4 | NOTA-025: HbA1c «sin información» → revisar. |
| CA5 | NOTA-028: insulina con su cita → no candidato. |
| CA6 | `test_aviso_registro.py`: todos los avisos tienen 60 palabras o menos y solo el `PAC-###`; peor caso incluido. |
| CA7 | Este README, verificado por `test_evaluacion.py`. |
| Otros | Trampas del paquete (embarazo a los 50, estudio terminado vs. actual, DM1, «en control regular», VFG 28, sin función renal), límites exactos de edad, HbA1c, VFG y fechas, IA caída con respaldo, rotación de clave ante cuota agotada, verificación cruzada y nota vacía. |

### Demo: visor de evidencia

`visor/` es una página estática (HTML, CSS y JavaScript sin dependencias) publicada en Vercel. No llama a la IA ni expone claves: lee los JSON ya calculados, y dos pruebas verifican que son idénticos a `outputs/` y que no contienen datos personales.

- **Avisos al médico:** bandeja con buscador y filtros (candidatos / revisar) a la izquierda y la ficha del caso a la derecha: el aviso, los datos que faltan para decidir, la nota anonimizada con cada cita resaltada y la evidencia por criterio. Al pasar el cursor o hacer clic sobre un criterio se marca su frase en la nota.
- **Todas las notas:** las 75 notas con su etiqueta esperada, con filtros y buscador.
- **Métricas:** indicadores principales, comparación con la regla simple y costo.

Los botones «Acepta evaluar / Visto / Descarta» registran la acción en el navegador; en el servicio real la acción se agrega a `outputs/registro_avisos.jsonl` (`python -m est01 registrar`).

El enunciado deja fuera de alcance una interfaz elaborada: el visor no es el producto, es una forma de revisar la evidencia sin instalar nada. Es accesible (navegación con teclado, foco visible y estados con texto, no solo color).

### Qué dejé fuera y límites

- **Solo 30 etiquetas.** Ajusté el extractor de reglas mirando esas notas, así que su 100 % está sobreajustado al formato del paquete. Por eso el conjunto adversarial pesa en mis conclusiones, aunque también es pequeño (15 notas) y lo etiqueté yo.
- **Números en palabras y plazos en meses** quedan en «revisar» (errores 1 y 2).
- **Un solo estudio.** Los criterios de EST-01 están en código; para muchos estudios convendría expresarlos como configuración.
- **Sin interfaz de producción ni autenticación** (fuera de alcance); el registro del visor es local al navegador.
- **Sin contacto al paciente** (fuera de alcance y contrario a R7).
- El anonimizador está probado con los formatos del paquete y algunos más; un nombre sin palabra que lo anteceda («Datos de contacto:», «Sra.»…) podría no detectarse. Con datos reales sumaría un modelo de reconocimiento de entidades.

---

## 3. Qué herramientas de IA usé y qué corregí manualmente

Construí el proyecto con Cursor en modo agente, usando sus modelos en selección automática. El LLM del producto es Gemini (`gemini-3.5-flash-lite`, nivel gratuito). Mi trabajo fue definir la arquitectura y los criterios de seguridad, darle contexto, revisar cada paso y decidir. Detalle en [`docs/uso_ia.md`](docs/uso_ia.md).

- **Contexto que le di:** reglas de proyecto versionadas en [`.cursor/rules/`](.cursor/rules/) (privacidad, dominio EST-01, código y pruebas), el enunciado y los datos del paquete.
- **Cómo validé lo que proponía:** cada fase terminó con pruebas en verde antes del commit. Comparé el extractor de reglas contra las 30 etiquetas criterio a criterio antes de usar el LLM, y cada respuesta de Gemini pasa por la verificación literal.
- **Qué hizo mal la IA y cómo lo detecté y corregí manualmente:**
  1. El primer separador de oraciones cortaba los decimales con punto («8.4»). Lo detecté al revisar el código y quedó con prueba.
  2. Al planificar propuso ocultar RUT validando el dígito verificador. El `LEEME.txt` dice que los RUT tienen DV inválido: se detectan por formato y hay una prueba con DV inválido.
  3. Dejó `gemini-2.5-flash` como modelo por defecto. Probé el catálogo con dos claves reales y ese modelo está retirado para usuarios nuevos y los Flash solo dan ≈20 consultas/día; cambié a `gemini-3.5-flash-lite`.
  4. La primera versión de la rotación de claves alternaba entre ambas indefinidamente; lo vi en revisión y quedó con prueba.
- **Qué no delegué:** los criterios de seguridad (cita literal, número en la cita, verificación cruzada, «sin información» ≠ «no cumple»), la métrica y las etiquetas del conjunto adversarial.

### Estructura del repositorio

```
src/est01/        código del asistente
tests/            83 pruebas
data/             paquete del desafío (sin cambios) y data/adversarial/ (propio)
outputs/          resultados, métricas, errores, costos y caché de Gemini
visor/            demo estática (Vercel)
docs/uso_ia.md    bitácora de uso de IA
.cursor/rules/    reglas que guiaron a la IA
```
