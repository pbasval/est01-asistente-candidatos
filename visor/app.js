"use strict";

const NOMBRES = {
  edad: "Edad 40 a 75 años",
  diagnostico: "DM2 diagnosticada hace 1 año o más",
  hba1c: "HbA1c entre 7,5 y 10 %",
  embarazo: "Exclusión: embarazo",
  renal: "Exclusión: insuficiencia renal grave",
  insulina: "Exclusión: uso de insulina",
  otro_estudio: "Exclusión: otro estudio en 6 meses",
};
const CORTOS = { edad: "E", diagnostico: "D", hba1c: "H", embarazo: "Em", renal: "R", insulina: "I", otro_estudio: "O" };
const INCLUSIONES = ["edad", "diagnostico", "hba1c"];
const RESULTADOS = { candidato: "Posible candidato", revisar: "Revisar", no_candidato: "No candidato" };
const ACCIONES = { visto: "Visto", acepta_evaluar: "Acepta evaluar", descarta: "Descarta" };
const CLAVE_REGISTRO = "est01-registro-avisos";

let datos = { resultados: [], meta: {} };
let metricas = null;
let costos = null;

const $ = (sel) => document.querySelector(sel);

function esc(texto) {
  return String(texto ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function anunciar(mensaje) {
  $("#anuncio").textContent = mensaje;
}

function insigniaResultado(r) {
  return `<span class="insignia ${esc(r)}">${esc(RESULTADOS[r] || r || "—")}</span>`;
}

function insigniaCriterio(criterio, estado) {
  const esInclusion = INCLUSIONES.includes(criterio);
  const textos = {
    cumple: esInclusion ? "Cumple" : "Exclusión presente",
    no_cumple: esInclusion ? "No cumple" : "No se da",
    sin_info: "Sin información",
    no_aplica: "No aplica",
  };
  let clase = "neutro";
  if (estado === "sin_info") clase = "sin_info";
  else if ((esInclusion && estado === "cumple") || (!esInclusion && estado === "no_cumple")) clase = "cumple-incl";
  else if ((esInclusion && estado === "no_cumple") || (!esInclusion && estado === "cumple")) clase = "no_candidato";
  return `<span class="insignia ${clase}">${esc(textos[estado] || estado)}</span>`;
}

function leerRegistro() {
  try { return JSON.parse(localStorage.getItem(CLAVE_REGISTRO)) || []; } catch { return []; }
}

function registrar(aviso, accion) {
  const eventos = leerRegistro();
  const evento = {
    fecha_hora: new Date().toISOString().slice(0, 19),
    aviso_id: aviso.aviso_id,
    paciente_id: aviso.paciente_id,
    medico_id: aviso.para,
    accion,
  };
  eventos.push(evento);
  localStorage.setItem(CLAVE_REGISTRO, JSON.stringify(eventos));
  anunciar(`Registrado: ${ACCIONES[accion]} para ${aviso.paciente_id}.`);
  return evento;
}

function ultimaAccion(avisoId) {
  const eventos = leerRegistro().filter((e) => e.aviso_id === avisoId);
  return eventos.length ? eventos[eventos.length - 1] : null;
}

function resaltarCitas(texto, criterios) {
  const rangos = [];
  for (const [criterio, ev] of Object.entries(criterios)) {
    if (!ev.cita) continue;
    const inicio = texto.indexOf(ev.cita);
    if (inicio < 0) continue;
    const fin = inicio + ev.cita.length;
    const solapa = rangos.find((r) => inicio < r.fin && fin > r.inicio);
    if (solapa) { solapa.criterios.push(criterio); continue; }
    rangos.push({ inicio, fin, criterios: [criterio] });
  }
  rangos.sort((a, b) => a.inicio - b.inicio);
  let html = "";
  let pos = 0;
  for (const r of rangos) {
    html += esc(texto.slice(pos, r.inicio));
    const etiquetas = r.criterios.map((c) => CORTOS[c]).join(",");
    const titulo = r.criterios.map((c) => NOMBRES[c]).join("; ");
    html += `<mark title="${esc(titulo)}">${esc(texto.slice(r.inicio, r.fin))}<sup aria-label="${esc(titulo)}">${esc(etiquetas)}</sup></mark>`;
    pos = r.fin;
  }
  return html + esc(texto.slice(pos));
}

function mostrarSeccion(id) {
  document.querySelectorAll(".pestana").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.seccion === id)));
  document.querySelectorAll(".seccion").forEach((s) => { s.hidden = s.id !== id; });
}

function renderAvisos() {
  const conAviso = datos.resultados.filter((r) => r.conjunto === "paquete" && r.aviso);
  conAviso.sort((a, b) => (a.resultado === b.resultado ? a.nota_id.localeCompare(b.nota_id) : a.resultado === "candidato" ? -1 : 1));
  $("#lista-avisos").innerHTML = conAviso.map((r) => {
    const ultima = ultimaAccion(r.aviso.aviso_id);
    return `<button type="button" class="tarjeta" data-nota="${esc(r.nota_id)}">
      <span>${insigniaResultado(r.resultado)} <strong>${esc(r.paciente_id)}</strong> · para ${esc(r.medico_id)}</span>
      <p class="texto-aviso">${esc(r.aviso.texto)}</p>
      <span class="estado-registro">${ultima ? `Última acción: ${esc(ACCIONES[ultima.accion])} (${esc(ultima.fecha_hora.replace("T", " "))})` : "Sin acciones registradas"}</span>
    </button>`;
  }).join("") || "<p>No hay avisos.</p>";
}

function renderTabla() {
  const conjunto = $("#f-conjunto").value;
  const filtro = $("#f-resultado").value;
  const filas = datos.resultados.filter((r) => r.conjunto === conjunto && (!filtro || r.resultado === filtro));
  $("#tabla-notas tbody").innerHTML = filas.map((r) => `<tr>
      <th scope="row">${esc(r.nota_id)}</th>
      <td>${esc(r.paciente_id)}</td>
      <td>${esc(r.medico_id)}</td>
      <td>${insigniaResultado(r.resultado)}</td>
      <td>${r.etiqueta ? insigniaResultado(r.etiqueta) + (r.etiqueta === r.resultado ? " <span aria-label='coincide'>✓</span>" : " <span aria-label='no coincide'>✗</span>") : "<span class='insignia neutro'>Sin etiqueta</span>"}</td>
      <td>${esc(r.extractor)}</td>
      <td><button type="button" class="boton-secundario" data-nota="${esc(r.nota_id)}">Ver evidencia</button></td>
    </tr>`).join("");
}

function renderDetalle(notaId) {
  const r = datos.resultados.find((x) => x.nota_id === notaId);
  if (!r) return;
  const filas = Object.entries(r.criterios).map(([c, ev]) => `<tr>
      <th scope="row">${esc(NOMBRES[c])}</th>
      <td>${insigniaCriterio(c, ev.estado)}</td>
      <td>${ev.cita ? `<span class="cita">«${esc(ev.cita)}»</span>` : "<span aria-label='sin cita'>—</span>"}</td>
      <td>${esc(ev.motivo)}</td>
    </tr>`).join("");
  const aviso = r.aviso;
  const ultima = aviso ? ultimaAccion(aviso.aviso_id) : null;
  const cruce = r.discrepancias_con_reglas && r.discrepancias_con_reglas.length
    ? `<p><strong>Discrepancias con el extractor de reglas:</strong> ${esc(r.discrepancias_con_reglas.map((c) => NOMBRES[c]).join("; "))}.</p>` : "";
  const descartadas = r.citas_descartadas && r.citas_descartadas.length
    ? `<p><strong>Citas descartadas por no ser literales:</strong> ${esc(r.citas_descartadas.map((d) => `${NOMBRES[d.criterio]} (${d.motivo})`).join("; "))}</p>` : "";
  $("#contenido-detalle").innerHTML = `
    <h3>${esc(r.nota_id)} · ${esc(r.paciente_id)} · ${esc(r.sexo_biologico.valor)} (código ${esc(r.sexo_biologico.codigo)}) · médico ${esc(r.medico_id)}</h3>
    <p>Resultado: ${insigniaResultado(r.resultado)} ${r.etiqueta ? `· Etiqueta esperada: ${insigniaResultado(r.etiqueta)}` : ""}
      ${r.cie10 ? `· CIE-10 <strong>${esc(r.cie10.codigo)}</strong> (${esc(r.cie10.glosa)})` : ""}
      · Extractor: ${esc(r.extractor)}${r.respaldo.usado ? " (respaldo: la IA no respondió)" : ""}</p>
    <ul class="motivos">${r.motivos.map((m) => `<li>${esc(m)}</li>`).join("")}</ul>
    ${cruce}${descartadas}
    ${aviso ? `<h3>Aviso al médico (${esc(aviso.palabras)} palabras)</h3>
      <p>${esc(aviso.texto)}</p>
      <div class="acciones" role="group" aria-label="Registrar acción del médico">
        ${Object.entries(ACCIONES).map(([k, v]) => `<button type="button" class="boton" data-accion="${k}">${esc(v)}</button>`).join("")}
      </div>
      <p class="bitacora" id="bitacora">${ultima ? `Última acción: ${esc(ACCIONES[ultima.accion])} (${esc(ultima.fecha_hora.replace("T", " "))})` : "Sin acciones registradas."} En esta demo el registro queda en este navegador; en el servicio se agrega a un archivo de solo agregar.</p>` : "<p>No corresponde aviso (no candidato).</p>"}
    <h3>Evidencia por criterio</h3>
    <div class="tabla-scroll"><table>
      <caption class="oculto">Evidencia por criterio</caption>
      <thead><tr><th scope="col">Criterio</th><th scope="col">Estado</th><th scope="col">Frase exacta de la nota</th><th scope="col">Motivo</th></tr></thead>
      <tbody>${filas}</tbody>
    </table></div>
    <h3>Nota anonimizada con la evidencia resaltada</h3>
    <p class="nota-texto">${resaltarCitas(r.texto_anonimizado, r.criterios)}</p>`;
  const seccion = $("#detalle");
  seccion.hidden = false;
  seccion.querySelectorAll("[data-accion]").forEach((b) => b.addEventListener("click", () => {
    const ev = registrar(aviso, b.dataset.accion);
    $("#bitacora").textContent = `Última acción: ${ACCIONES[ev.accion]} (${ev.fecha_hora.replace("T", " ")}).`;
    renderAvisos();
  }));
  seccion.focus();
}

function pct(v) {
  return v === null || v === undefined ? "—" : `${Math.round(v * 1000) / 10} %`;
}

function renderMetricas() {
  if (!metricas) { $("#contenido-metricas").innerHTML = "<p>Sin métricas.</p>"; return; }
  const nombresVariante = {
    regla_simple: "Regla simple de palabras clave",
    reglas: "Extractor de reglas",
    gemini_sin_cruce: "Gemini sin verificación cruzada",
    simulado_sin_cruce: "Simulado sin verificación cruzada",
    sistema_final: "Sistema final (IA + verificación)",
  };
  const titulos = { paquete: "Paquete del desafío (30 notas etiquetadas)", adversarial: "Conjunto adversarial propio (15 notas)" };
  let html = "";
  for (const [conjunto, variantes] of Object.entries(metricas.conjuntos)) {
    html += `<h3>${esc(titulos[conjunto] || conjunto)}</h3><div class="tabla-scroll"><table>
      <thead><tr><th scope="col">Variante</th><th scope="col">Errores críticos</th><th scope="col">Sensibilidad candidatos</th><th scope="col">Exactitud</th><th scope="col">Criterios correctos</th><th scope="col">A revisar</th><th scope="col">Citas literales</th></tr></thead><tbody>
      ${Object.entries(variantes).map(([v, m]) => `<tr>
        <th scope="row">${esc(nombresVariante[v] || v)}</th>
        <td class="num">${esc(m.errores_criticos)}</td>
        <td class="num">${pct(m.sensibilidad_candidatos)}</td>
        <td class="num">${pct(m.exactitud)}</td>
        <td class="num">${pct(m.exactitud_criterios_global)}</td>
        <td class="num">${pct(m.enviados_a_revisar)}</td>
        <td class="num">${esc(m.citas_validas)}</td></tr>`).join("")}
      </tbody></table></div>`;
  }
  if (costos && costos.modelo) {
    html += `<h3>Costo</h3><p>Modelo <strong>${esc(costos.modelo)}</strong> en nivel gratuito: <strong>US$ 0</strong>.
      Promedio por nota: ${esc(costos.tokens_entrada_promedio)} tokens de entrada y ${esc(costos.tokens_salida_promedio)} de salida.
      Si se usara el nivel pagado: US$ ${esc(costos.costo_equivalente_nivel_pagado_usd_por_nota)} por nota (US$ ${esc(costos.costo_equivalente_nivel_pagado_usd_1000_notas)} cada 1.000 notas).</p>`;
  }
  $("#contenido-metricas").innerHTML = html;
}

async function cargar() {
  const [r, m, c] = await Promise.all(["resultados", "metricas", "costos"].map((n) => fetch(`datos/${n}.json`).then((x) => (x.ok ? x.json() : null))));
  datos = r || datos;
  metricas = m;
  costos = c;
  const meta = datos.meta || {};
  $("#meta").textContent = `Extractor: ${meta.proveedor || "—"}${meta.modelo ? ` (${meta.modelo})` : ""} · fecha de referencia ${meta.fecha_referencia || ""}`;
  renderAvisos();
  renderTabla();
  renderMetricas();
}

document.addEventListener("click", (e) => {
  const pestana = e.target.closest(".pestana");
  if (pestana) { mostrarSeccion(pestana.dataset.seccion); return; }
  const conNota = e.target.closest("[data-nota]");
  if (conNota) renderDetalle(conNota.dataset.nota);
});
$("#f-conjunto").addEventListener("change", renderTabla);
$("#f-resultado").addEventListener("change", renderTabla);
$("#cerrar-detalle").addEventListener("click", () => { $("#detalle").hidden = true; });

cargar().catch(() => { $("#lista-avisos").innerHTML = "<p>No se pudieron cargar los datos.</p>"; });
