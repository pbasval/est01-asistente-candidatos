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
const ACCIONES = { acepta_evaluar: "Acepta evaluar", visto: "Visto", descarta: "Descarta" };
const CLAVE_REGISTRO = "est01-registro-avisos";

let datos = { resultados: [], meta: {} };
let metricas = null;
let costos = null;
let avisoSeleccionadoId = null;
let filtroAviso = "";
let focoPrevio = null;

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
    const dataCriterios = r.criterios.join(",");
    html += `<mark data-criterios="${esc(dataCriterios)}" title="${esc(titulo)}">${esc(texto.slice(r.inicio, r.fin))}<sup aria-label="${esc(titulo)}">${esc(etiquetas)}</sup></mark>`;
    pos = r.fin;
  }
  return html + esc(texto.slice(pos));
}

function construirFichaHTML(r) {
  const filas = Object.entries(r.criterios).map(([c, ev]) => `<tr class="fila-criterio" ${ev.cita ? `data-criterio="${esc(c)}"` : ""}>
      <th scope="row">${esc(NOMBRES[c])}</th>
      <td>${insigniaCriterio(c, ev.estado)}</td>
      <td>${ev.cita ? `<span class="cita">«${esc(ev.cita)}»</span>` : "<span aria-label='sin cita'>—</span>"}</td>
      <td>${esc(ev.motivo)}</td>
    </tr>`).join("");
  const aviso = r.aviso;
  const ultima = aviso ? ultimaAccion(aviso.aviso_id) : null;
  const cruce = r.discrepancias_con_reglas && r.discrepancias_con_reglas.length
    ? `<div class="alerta-nota"><strong>Verificación cruzada:</strong> discrepancia con el extractor de reglas en ${esc(r.discrepancias_con_reglas.map((c) => NOMBRES[c]).join("; "))}.</div>` : "";
  const descartadas = r.citas_descartadas && r.citas_descartadas.length
    ? `<div class="alerta-nota"><strong>Citas descartadas por no ser literales:</strong> ${esc(r.citas_descartadas.map((d) => `${NOMBRES[d.criterio]} (${d.motivo})`).join("; "))}</div>` : "";
  const sinInfo = Object.entries(r.criterios).filter(([, ev]) => ev.estado === "sin_info").map(([c]) => c);
  const faltantes = sinInfo.length
    ? `<div class="alerta-nota"><strong>Datos que faltan para decidir:</strong> ${esc(sinInfo.map((c) => NOMBRES[c]).join("; "))}. El equipo del estudio puede pedir estos datos al médico tratante.</div>` : "";

  return `
    <div class="ficha-barra">
      <div>
        <div class="ficha-titulo">
          <h3>${esc(r.paciente_id)} · ${esc(r.nota_id)}</h3>
          ${insigniaResultado(r.resultado)}
          ${r.etiqueta ? `<span class="insignia neutro">Etiqueta: ${esc(RESULTADOS[r.etiqueta] || r.etiqueta)}</span>` : ""}
        </div>
        <p class="ficha-sub">
          Médico ${esc(r.medico_id)} · ${esc(r.sexo_biologico.valor)} (cód. ${esc(r.sexo_biologico.codigo)})
          ${r.cie10 ? ` · CIE-10 <strong>${esc(r.cie10.codigo)}</strong> (${esc(r.cie10.glosa)})` : ""}
          · Extractor: ${esc(r.extractor)}${r.respaldo.usado ? " (respaldo)" : ""}
        </p>
      </div>
      ${aviso ? `<div class="acciones" role="group" aria-label="Registrar acción del médico">
        ${Object.entries(ACCIONES).map(([k, v]) => {
          const primario = k === "acepta_evaluar" ? " boton-primario" : "";
          const activo = ultima && ultima.accion === k ? " activo" : "";
          return `<button type="button" class="boton${primario}${activo}" data-accion="${k}">${esc(v)}</button>`;
        }).join("")}
      </div>` : ""}
    </div>

    <div class="ficha-cuerpo">
      ${aviso ? `<div class="bloque-aviso">
        <div class="bloque-aviso-cabecera">
          <span>Aviso al médico tratante</span>
          <span>${esc(aviso.palabras)} palabras</span>
        </div>
        <p>${esc(aviso.texto)}</p>
        <p class="bitacora" data-bitacora>${ultima ? `Última acción: ${esc(ACCIONES[ultima.accion])} (${esc(ultima.fecha_hora.replace("T", " "))})` : "Sin acciones registradas."} En esta demo el registro se guarda en este navegador.</p>
      </div>` : ""}

      ${faltantes}${cruce}${descartadas}

      <div class="bloque-seccion">
        <h4>Nota clínica anonimizada con evidencia literal</h4>
        <p class="nota-texto">${resaltarCitas(r.texto_anonimizado, r.criterios)}</p>
      </div>

      <div class="bloque-seccion">
        <h4>Evidencia por criterio (pase el cursor o haga clic para ubicar la cita)</h4>
        <div class="tabla-scroll">
          <table>
            <caption class="oculto">Evidencia por criterio</caption>
            <thead><tr><th scope="col">Criterio</th><th scope="col">Estado</th><th scope="col">Frase exacta de la nota</th><th scope="col">Motivo</th></tr></thead>
            <tbody>${filas}</tbody>
          </table>
        </div>
      </div>

      <div class="bloque-seccion">
        <h4>Resumen de decisión</h4>
        <ul class="motivos">${r.motivos.map((m) => `<li>${esc(m)}</li>`).join("")}</ul>
      </div>
    </div>
  `;
}

function enlazarInteraccionFicha(contenedor, r) {
  const aviso = r.aviso;
  if (aviso) {
    contenedor.querySelectorAll("[data-accion]").forEach((b) => {
      b.addEventListener("click", () => {
        const ev = registrar(aviso, b.dataset.accion);
        const bit = contenedor.querySelector("[data-bitacora]");
        if (bit) bit.textContent = `Última acción: ${ACCIONES[ev.accion]} (${ev.fecha_hora.replace("T", " ")}). En esta demo el registro se guarda en este navegador.`;
        contenedor.querySelectorAll("[data-accion]").forEach((btn) => btn.classList.toggle("activo", btn.dataset.accion === ev.accion));
        renderListaAvisos();
      });
    });
  }

  const marcarCriterio = (criterio, activar, desplazar) => {
    contenedor.querySelectorAll("mark").forEach((m) => {
      const lista = (m.dataset.criterios || "").split(",");
      const coincide = activar && lista.includes(criterio);
      m.classList.toggle("activo", coincide);
      if (coincide && desplazar) {
        m.scrollIntoView({ behavior: "smooth", block: "center" });
      }
    });
  };

  contenedor.querySelectorAll(".fila-criterio[data-criterio]").forEach((fila) => {
    const c = fila.dataset.criterio;
    fila.addEventListener("mouseenter", () => marcarCriterio(c, true, false));
    fila.addEventListener("mouseleave", () => marcarCriterio(c, false, false));
    fila.addEventListener("click", () => marcarCriterio(c, true, true));
  });
}

function mostrarSeccion(id) {
  document.querySelectorAll(".pestana").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.seccion === id)));
  document.querySelectorAll(".seccion").forEach((s) => { s.hidden = s.id !== id; });
}

function obtenerAvisosFiltrados() {
  const q = ($("#buscar-aviso").value || "").trim().toLowerCase();
  const conAviso = datos.resultados.filter((r) => r.conjunto === "paquete" && r.aviso);
  conAviso.sort((a, b) => (a.resultado === b.resultado ? a.nota_id.localeCompare(b.nota_id) : a.resultado === "candidato" ? -1 : 1));
  return conAviso.filter((r) => {
    if (filtroAviso && r.resultado !== filtroAviso) return false;
    if (!q) return true;
    return `${r.paciente_id} ${r.medico_id} ${r.nota_id} ${r.aviso.texto}`.toLowerCase().includes(q);
  });
}

function renderPanelAviso(notaId) {
  const r = datos.resultados.find((x) => x.nota_id === notaId);
  const panel = $("#panel-aviso");
  if (!r) {
    panel.innerHTML = `<div class="estado-vacio">No hay casos que coincidan con el filtro actual.</div>`;
    return;
  }
  avisoSeleccionadoId = r.nota_id;
  panel.innerHTML = construirFichaHTML(r);
  enlazarInteraccionFicha(panel, r);
}

function renderListaAvisos() {
  const todosAvisos = datos.resultados.filter((r) => r.conjunto === "paquete" && r.aviso);
  $("#cont-avisos").textContent = String(todosAvisos.length);

  const filtrados = obtenerAvisosFiltrados();
  if (!filtrados.length) {
    $("#lista-avisos").innerHTML = `<div class="estado-vacio">Sin avisos para este filtro.</div>`;
    renderPanelAviso(null);
    return;
  }
  if (!avisoSeleccionadoId || !filtrados.some((r) => r.nota_id === avisoSeleccionadoId)) {
    avisoSeleccionadoId = filtrados[0].nota_id;
  }

  $("#lista-avisos").innerHTML = filtrados.map((r) => {
    const ultima = ultimaAccion(r.aviso.aviso_id);
    const activo = r.nota_id === avisoSeleccionadoId;
    return `<button type="button" class="caso-item" role="listitem" data-aviso-nota="${esc(r.nota_id)}" aria-current="${activo ? "true" : "false"}">
      <div class="caso-fila-top">
        <span class="caso-id">${esc(r.paciente_id)}</span>
        ${insigniaResultado(r.resultado)}
      </div>
      <div class="caso-meta">${esc(r.nota_id)} · Médico ${esc(r.medico_id)}</div>
      <p class="caso-extracto">${esc(r.aviso.texto)}</p>
      ${ultima ? `<span class="caso-estado-registro">${esc(ACCIONES[ultima.accion])} · ${esc(ultima.fecha_hora.slice(11, 16))}</span>` : ""}
    </button>`;
  }).join("");

  renderPanelAviso(avisoSeleccionadoId);
}

function renderTabla() {
  $("#cont-notas").textContent = String(datos.resultados.length);
  const conjunto = $("#f-conjunto").value;
  const filtro = $("#f-resultado").value;
  const q = ($("#f-buscar").value || "").trim().toLowerCase();
  const filas = datos.resultados.filter((r) => {
    if (r.conjunto !== conjunto) return false;
    if (filtro && r.resultado !== filtro) return false;
    if (q && !`${r.nota_id} ${r.paciente_id} ${r.medico_id}`.toLowerCase().includes(q)) return false;
    return true;
  });

  $("#tabla-notas tbody").innerHTML = filas.map((r) => `<tr>
      <th scope="row">${esc(r.nota_id)}</th>
      <td>${esc(r.paciente_id)}</td>
      <td>${esc(r.medico_id)}</td>
      <td>${insigniaResultado(r.resultado)}</td>
      <td>${r.etiqueta ? insigniaResultado(r.etiqueta) + (r.etiqueta === r.resultado ? " <span aria-label='coincide'>✓</span>" : " <span aria-label='no coincide'>✗</span>") : "<span class='insignia neutro'>Sin etiqueta</span>"}</td>
      <td>${esc(r.extractor)}</td>
      <td><button type="button" class="boton-secundario" data-abrir-drawer="${esc(r.nota_id)}">Ver evidencia</button></td>
    </tr>`).join("") || `<tr><td colspan="7">No se encontraron notas con esos filtros.</td></tr>`;
}

function abrirDrawer(notaId, origen) {
  const r = datos.resultados.find((x) => x.nota_id === notaId);
  if (!r) return;
  focoPrevio = origen || document.activeElement;
  const cuerpo = $("#contenido-detalle");
  cuerpo.innerHTML = construirFichaHTML(r);
  enlazarInteraccionFicha(cuerpo, r);
  $("#drawer-fondo").hidden = false;
  $("#detalle").focus();
}

function cerrarDrawer() {
  $("#drawer-fondo").hidden = true;
  if (focoPrevio && document.contains(focoPrevio)) focoPrevio.focus();
  focoPrevio = null;
}

function pct(v) {
  return v === null || v === undefined ? "—" : `${Math.round(v * 1000) / 10} %`;
}

function renderMetricas() {
  if (!metricas) {
    $("#contenido-metricas").innerHTML = "<p>Sin métricas.</p>";
    return;
  }
  const finalPaquete = metricas.conjuntos?.paquete?.sistema_final;
  if (finalPaquete) {
    $("#kpis-metricas").innerHTML = `
      <div class="kpi">
        <span class="kpi-etiqueta">Errores críticos</span>
        <span class="kpi-valor ok">${esc(finalPaquete.errores_criticos)}</span>
        <span class="kpi-nota">Candidatos perdidos (objetivo: 0)</span>
      </div>
      <div class="kpi">
        <span class="kpi-etiqueta">Sensibilidad candidatos</span>
        <span class="kpi-valor ok">${pct(finalPaquete.sensibilidad_candidatos)}</span>
        <span class="kpi-nota">En 30 notas etiquetadas del paquete</span>
      </div>
      <div class="kpi">
        <span class="kpi-etiqueta">Citas literales</span>
        <span class="kpi-valor">${esc(finalPaquete.citas_validas)}</span>
        <span class="kpi-nota">Verificadas por subcadena exacta</span>
      </div>
      <div class="kpi">
        <span class="kpi-etiqueta">Fugas de PII</span>
        <span class="kpi-valor ok">${esc(finalPaquete.fugas_datos_personales)}</span>
        <span class="kpi-nota">Anonimización previa a la IA</span>
      </div>
    `;
  }

  const nombresVariante = {
    regla_simple: "Regla simple de palabras clave",
    reglas: "Extractor de reglas",
    gemini_sin_cruce: "Gemini sin verificación cruzada",
    simulado_sin_cruce: "Simulado sin verificación cruzada",
    sistema_final: "Sistema final (IA + verificación)",
  };
  const titulos = {
    paquete: "Paquete del desafío (30 notas etiquetadas)",
    adversarial: "Conjunto adversarial propio (15 notas difíciles)",
  };

  let html = "";
  for (const [conjunto, variantes] of Object.entries(metricas.conjuntos)) {
    html += `<div class="metrica-bloque">
      <h3>${esc(titulos[conjunto] || conjunto)}</h3>
      <div class="tabla-scroll"><table>
        <thead><tr>
          <th scope="col">Variante</th>
          <th scope="col">Errores críticos</th>
          <th scope="col">Sensibilidad candidatos</th>
          <th scope="col">Exactitud</th>
          <th scope="col">Criterios correctos</th>
          <th scope="col">A revisar</th>
          <th scope="col">Citas literales</th>
        </tr></thead>
        <tbody>
          ${Object.entries(variantes).map(([v, m]) => `<tr class="${v === "sistema_final" ? "fila-destacada" : ""}">
            <th scope="row">${esc(nombresVariante[v] || v)}</th>
            <td class="num">${esc(m.errores_criticos)}</td>
            <td class="num">${pct(m.sensibilidad_candidatos)}</td>
            <td class="num">${pct(m.exactitud)}</td>
            <td class="num">${pct(m.exactitud_criterios_global)}</td>
            <td class="num">${pct(m.enviados_a_revisar)}</td>
            <td class="num">${esc(m.citas_validas)}</td>
          </tr>`).join("")}
        </tbody>
      </table></div>
    </div>`;
  }

  if (costos && costos.modelo) {
    html += `<div class="metrica-bloque">
      <h3>Costo de operación</h3>
      <div class="tarjeta-costo">
        Modelo <strong>${esc(costos.modelo)}</strong> en nivel gratuito: <strong>US$ 0</strong>.
        Promedio por nota: ${esc(costos.tokens_entrada_promedio)} tokens de entrada y ${esc(costos.tokens_salida_promedio)} de salida.
        Equivalente en nivel pagado: US$ ${esc(costos.costo_equivalente_nivel_pagado_usd_por_nota)} por nota
        (US$ ${esc(costos.costo_equivalente_nivel_pagado_usd_1000_notas)} cada 1.000 notas).
      </div>
    </div>`;
  }
  $("#contenido-metricas").innerHTML = html;
}

async function cargar() {
  const [r, m, c] = await Promise.all(["resultados", "metricas", "costos"].map((n) => fetch(`datos/${n}.json`).then((x) => (x.ok ? x.json() : null))));
  datos = r || datos;
  metricas = m;
  costos = c;
  const meta = datos.meta || {};
  $("#meta").textContent = `Extractor: ${meta.proveedor || "—"}${meta.modelo ? ` (${meta.modelo})` : ""} · ref. ${meta.fecha_referencia || ""}`;
  renderListaAvisos();
  renderTabla();
  renderMetricas();
}

document.addEventListener("click", (e) => {
  const pestana = e.target.closest(".pestana");
  if (pestana) { mostrarSeccion(pestana.dataset.seccion); return; }

  const chip = e.target.closest("[data-filtro-aviso]");
  if (chip) {
    filtroAviso = chip.dataset.filtroAviso;
    document.querySelectorAll("[data-filtro-aviso]").forEach((c) => c.setAttribute("aria-pressed", String(c === chip)));
    renderListaAvisos();
    return;
  }

  const itemAviso = e.target.closest("[data-aviso-nota]");
  if (itemAviso) {
    avisoSeleccionadoId = itemAviso.dataset.avisoNota;
    renderListaAvisos();
    return;
  }

  const btnDrawer = e.target.closest("[data-abrir-drawer]");
  if (btnDrawer) { abrirDrawer(btnDrawer.dataset.abrirDrawer, btnDrawer); return; }

  if (e.target.id === "drawer-fondo") { cerrarDrawer(); }
});

document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && !$("#drawer-fondo").hidden) cerrarDrawer();
});

$("#buscar-aviso").addEventListener("input", renderListaAvisos);
$("#f-conjunto").addEventListener("change", renderTabla);
$("#f-resultado").addEventListener("change", renderTabla);
$("#f-buscar").addEventListener("input", renderTabla);
$("#cerrar-detalle").addEventListener("click", cerrarDrawer);

cargar().catch(() => {
  $("#lista-avisos").innerHTML = `<div class="estado-vacio">No se pudieron cargar los datos.</div>`;
});
