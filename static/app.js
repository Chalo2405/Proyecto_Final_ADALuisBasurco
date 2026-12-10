// ==========================================================
// Evacúa Ya - vista de rutas (JavaScript puro)
//
// La página NO calcula rutas: le envía los datos al servidor
// Flask (endpoints /api/...) y dibuja lo que este responde.
// ==========================================================

// Estado de la aplicación
const estado = {
  edificio: null,          // id del edificio (nombre del archivo)
  nodos: [],               // lista de nodos del edificio
  mapaNodos: {},           // id -> nodo (para buscar rápido)
  aristas: [],             // lista de aristas {origen, destino, distancia}
  bloqueadas: new Set(),   // claves "a|b" de las aristas bloqueadas
  origen: null,            // id del ambiente donde está la persona
  ruta: null,              // ruta calculada (lista de ids)
  sinSalida: new Set(),    // ambientes sin salida según el DFS
  calculado: false,        // true después de pulsar "Calcular ruta"
};

// Referencias a elementos de la página
const selectorEdificio = document.getElementById("selector-edificio");
const selectorOrigen = document.getElementById("selector-origen");
const listaConexiones = document.getElementById("lista-conexiones");
const filtroConexiones = document.getElementById("filtro-conexiones");
const botonCalcular = document.getElementById("boton-calcular");
const plano = document.getElementById("plano");

const SVG_NS = "http://www.w3.org/2000/svg";
const LETRA_TIPO = { aula: "A", pasillo: "P", hall: "H", escalera: "E" };

// ----------------------------------------------------------
// Utilidades
// ----------------------------------------------------------

// Clave única de una arista no dirigida: el orden de a y b no importa
function claveArista(a, b) {
  return a < b ? a + "|" + b : b + "|" + a;
}

function buscarNodo(id) {
  return estado.mapaNodos[id];
}

function criterioElegido() {
  return document.querySelector('input[name="criterio"]:checked').value;
}

// Crea un elemento SVG con sus atributos
function crearSVG(etiqueta, atributos) {
  const elemento = document.createElementNS(SVG_NS, etiqueta);
  for (const nombre in atributos) {
    elemento.setAttribute(nombre, atributos[nombre]);
  }
  return elemento;
}

// fetch + JSON; si el servidor responde con error, lanza su mensaje
async function pedirJSON(url, opciones) {
  const respuesta = await fetch(url, opciones);
  const datos = await respuesta.json();
  if (!respuesta.ok) {
    throw new Error(datos.error || "El servidor respondió con un error.");
  }
  return datos;
}

// ----------------------------------------------------------
// Carga de datos desde el servidor
// ----------------------------------------------------------
async function cargarEdificios(idSeleccionar) {
  const edificios = await pedirJSON("/api/edificios");
  selectorEdificio.innerHTML = "";
  for (const edificio of edificios) {
    const opcion = document.createElement("option");
    opcion.value = edificio.id;
    opcion.textContent = edificio.nombre + (edificio.formato === "csv" ? " (CSV)" : "");
    selectorEdificio.appendChild(opcion);
  }
  const ids = edificios.map(e => e.id);
  if (idSeleccionar && ids.includes(idSeleccionar)) {
    selectorEdificio.value = idSeleccionar;
  } else if (ids.includes("edificio_pabellon")) {
    selectorEdificio.value = "edificio_pabellon";
  }
  await cargarEdificio(selectorEdificio.value);
}

async function cargarEdificio(id) {
  const datos = await pedirJSON("/api/edificio/" + id);

  estado.edificio = id;
  estado.nodos = datos.nodos;
  estado.mapaNodos = {};
  for (const nodo of datos.nodos) estado.mapaNodos[nodo.id] = nodo;
  estado.aristas = datos.aristas;
  estado.bloqueadas = new Set();
  estado.ruta = null;
  estado.sinSalida = new Set();
  estado.calculado = false;

  document.getElementById("titulo-plano").textContent = datos.nombre;
  const salidas = estado.nodos.filter(n => n.tipo === "salida").length;
  document.getElementById("resumen-plano").textContent =
    estado.nodos.length + " ambientes, " + estado.aristas.length + " conexiones, " + salidas + " salidas";

  llenarSelectorOrigen();
  filtroConexiones.value = "";
  dibujarListaConexiones();
  limpiarResultado();
  await validarConDFS();
}

// Selector de origen agrupado por piso (las salidas no se listan)
function llenarSelectorOrigen() {
  selectorOrigen.innerHTML = "";
  const pisos = [...new Set(estado.nodos.map(n => n.piso))].sort((a, b) => a - b);
  for (const piso of pisos) {
    const grupo = document.createElement("optgroup");
    grupo.label = "Piso " + piso;
    for (const nodo of estado.nodos) {
      if (nodo.piso !== piso || nodo.tipo === "salida") continue;
      const opcion = document.createElement("option");
      opcion.value = nodo.id;
      opcion.textContent = nodo.nombre;
      grupo.appendChild(opcion);
    }
    selectorOrigen.appendChild(grupo);
  }
  estado.origen = selectorOrigen.value;
}

// ----------------------------------------------------------
// Lista de conexiones con casillas
// ----------------------------------------------------------
function dibujarListaConexiones() {
  listaConexiones.innerHTML = "";
  const filtro = filtroConexiones.value.trim().toLowerCase();

  for (const arista of estado.aristas) {
    const clave = claveArista(arista.origen, arista.destino);
    const texto = buscarNodo(arista.origen).nombre + " – " + buscarNodo(arista.destino).nombre;
    if (filtro && !texto.toLowerCase().includes(filtro)) continue;

    const etiqueta = document.createElement("label");
    etiqueta.className = "conexion" + (estado.bloqueadas.has(clave) ? " marcada" : "");
    const casilla = document.createElement("input");
    casilla.type = "checkbox";
    casilla.checked = estado.bloqueadas.has(clave);
    casilla.addEventListener("change", () => alternarBloqueo(clave));
    const nombre = document.createElement("span");
    nombre.textContent = texto;
    const metros = document.createElement("span");
    metros.className = "metros";
    metros.textContent = arista.distancia + " m";
    etiqueta.append(casilla, nombre, metros);
    listaConexiones.appendChild(etiqueta);
  }

  const total = estado.bloqueadas.size;
  document.getElementById("contador-bloqueadas").textContent = total === 0
    ? "Ninguna. Haga clic en una línea del plano para bloquearla."
    : total + (total === 1 ? " conexión bloqueada." : " conexiones bloqueadas.");
}

// ----------------------------------------------------------
// Dibujo del plano en SVG
// ----------------------------------------------------------
function dibujarPlano() {
  plano.innerHTML = "";

  // viewBox ajustado al tamaño del edificio (con margen para las etiquetas)
  const xs = estado.nodos.map(n => n.x);
  const ys = estado.nodos.map(n => n.y);
  const minX = Math.min(...xs) - 100, minY = Math.min(...ys) - 55;
  const ancho = Math.max(...xs) - minX + 160, alto = Math.max(...ys) - minY + 55;
  plano.setAttribute("viewBox", minX + " " + minY + " " + ancho + " " + alto);

  dibujarPisos(minX, ancho);
  dibujarAristas();
  dibujarRuta();
  dibujarNodos();
  dibujarPinOrigen();
}

// Títulos "Piso 1", "Piso 2"... y una línea punteada entre pisos
function dibujarPisos(minX, ancho) {
  const pisos = [...new Set(estado.nodos.map(n => n.piso))].sort((a, b) => a - b);
  if (pisos.length < 2) return;
  for (let i = 0; i < pisos.length; i++) {
    const ysPiso = estado.nodos.filter(n => n.piso === pisos[i] && n.tipo !== "escalera").map(n => n.y);
    const titulo = crearSVG("text", { x: minX + 8, y: Math.min(...ysPiso) - 24, class: "titulo-piso" });
    titulo.textContent = "Piso " + pisos[i];
    plano.appendChild(titulo);
    if (i > 0) {
      const ysAnterior = estado.nodos.filter(n => n.piso === pisos[i - 1]).map(n => n.y);
      const ySeparador = (Math.max(...ysAnterior) + Math.min(...ysPiso)) / 2;
      plano.appendChild(crearSVG("line", {
        x1: minX, y1: ySeparador, x2: minX + ancho, y2: ySeparador, class: "separador-piso",
      }));
    }
  }
}

function dibujarAristas() {
  for (const arista of estado.aristas) {
    const a = buscarNodo(arista.origen), b = buscarNodo(arista.destino);
    const clave = claveArista(arista.origen, arista.destino);
    const bloqueada = estado.bloqueadas.has(clave);
    const medioX = (a.x + b.x) / 2, medioY = (a.y + b.y) / 2;

    // Zona invisible más gruesa: facilita hacer clic sobre la línea
    const zona = crearSVG("line", { x1: a.x, y1: a.y, x2: b.x, y2: b.y, class: "arista-zona" });
    zona.addEventListener("click", () => alternarBloqueo(clave));
    const ayuda = crearSVG("title", {});
    ayuda.textContent = a.nombre + " – " + b.nombre + " (" + arista.distancia + " m). Clic para "
      + (bloqueada ? "desbloquear." : "bloquear.");
    zona.appendChild(ayuda);

    const linea = crearSVG("line", {
      x1: a.x, y1: a.y, x2: b.x, y2: b.y, class: "arista" + (bloqueada ? " bloqueada" : ""),
    });
    plano.append(zona, linea);

    if (bloqueada) {
      // Una "X" roja en el centro de la conexión bloqueada
      plano.appendChild(crearSVG("path", {
        d: "M" + (medioX - 6) + " " + (medioY - 6) + "l12 12m0 -12l-12 12", class: "marca-bloqueo",
      }));
    }

    // Distancia: a la derecha si la arista es vertical, encima si no
    const esVertical = a.x === b.x;
    const texto = crearSVG("text", {
      x: medioX + (esVertical ? 10 : 0),
      y: medioY + (esVertical ? 4 : -9),
      "text-anchor": esVertical ? "start" : "middle",
      class: "texto-distancia",
    });
    texto.textContent = arista.distancia + " m";
    plano.appendChild(texto);
  }
}

// Ruta como señal de evacuación: línea verde con flechas blancas hacia la salida
function dibujarRuta() {
  if (!estado.ruta || estado.ruta.length < 2) return;
  const puntos = estado.ruta.map(id => buscarNodo(id).x + "," + buscarNodo(id).y).join(" ");
  plano.appendChild(crearSVG("polyline", { points: puntos, class: "ruta-base" }));
  plano.appendChild(crearSVG("polyline", { points: puntos, class: "ruta-flujo" }));

  // Un chevrón ">" en la mitad de cada tramo, apuntando hacia la salida
  for (let i = 0; i < estado.ruta.length - 1; i++) {
    const a = buscarNodo(estado.ruta[i]), b = buscarNodo(estado.ruta[i + 1]);
    const largo = Math.hypot(b.x - a.x, b.y - a.y);
    if (largo < 45) continue; // tramo muy corto: no cabe la flecha
    const angulo = Math.atan2(b.y - a.y, b.x - a.x) * 180 / Math.PI;
    plano.appendChild(crearSVG("path", {
      d: "M-4 -5.5L3 0L-4 5.5",
      transform: "translate(" + (a.x + b.x) / 2 + " " + (a.y + b.y) / 2 + ") rotate(" + angulo + ")",
      class: "ruta-chevron",
    }));
  }
}

function dibujarNodos() {
  const enRuta = new Set(estado.ruta || []);
  for (const nodo of estado.nodos) {
    let clases = "nodo " + nodo.tipo;
    if (estado.sinSalida.has(nodo.id)) clases += " aislado";
    if (enRuta.has(nodo.id)) clases += " en-ruta";
    const grupo = crearSVG("g", { class: clases });

    if (nodo.tipo === "salida") {
      // Salida: placa verde cuadrada con una puerta y una flecha
      grupo.appendChild(crearSVG("rect", {
        x: nodo.x - 14, y: nodo.y - 14, width: 28, height: 28, rx: 3, class: "forma",
      }));
      grupo.appendChild(crearSVG("path", {
        d: "M" + (nodo.x - 9) + " " + nodo.y + "h8m-3.5 -3.5l3.5 3.5l-3.5 3.5"
          + "M" + (nodo.x + 2) + " " + (nodo.y - 7) + "h6v14h-6z",
        fill: "none", stroke: "#fff", "stroke-width": 2, "stroke-linecap": "round", "stroke-linejoin": "round",
      }));
    } else {
      grupo.appendChild(crearSVG("circle", { cx: nodo.x, cy: nodo.y, r: 14, class: "forma" }));
      const letra = crearSVG("text", { x: nodo.x, y: nodo.y + 4, "text-anchor": "middle", class: "letra" });
      letra.textContent = LETRA_TIPO[nodo.tipo] || "?";
      grupo.appendChild(letra);
    }

    const posicion = posicionEtiqueta(nodo);
    const etiqueta = crearSVG("text", {
      x: posicion.x, y: posicion.y, "text-anchor": posicion.ancla, class: "etiqueta",
      stroke: "#fff", "stroke-width": 4, "paint-order": "stroke",
    });
    etiqueta.textContent = nodo.nombre;
    grupo.appendChild(etiqueta);

    const ayuda = crearSVG("title", {});
    ayuda.textContent = nodo.nombre + (nodo.tipo === "salida" ? "" : ". Clic para elegirlo como origen.");
    grupo.appendChild(ayuda);

    grupo.addEventListener("click", () => elegirOrigen(nodo.id));
    plano.appendChild(grupo);
  }
}

// "Usted está aquí": anillo rojo alrededor del ambiente de origen
function dibujarPinOrigen() {
  const nodo = buscarNodo(estado.origen);
  if (!nodo) return;
  plano.appendChild(crearSVG("circle", { cx: nodo.x, cy: nodo.y, r: 21, class: "pin-anillo" }));
  const texto = crearSVG("text", {
    x: nodo.x - 27, y: nodo.y + 5, "text-anchor": "end", class: "pin-texto",
    stroke: "#fff", "stroke-width": 4, "paint-order": "stroke",
  });
  texto.textContent = "Usted está aquí";
  plano.appendChild(texto);
}

function hayVecinoIzquierda(nodo) {
  return estado.aristas.some(a => {
    const otroId = a.origen === nodo.id ? a.destino : (a.destino === nodo.id ? a.origen : null);
    return otroId !== null && buscarNodo(otroId).y === nodo.y && buscarNodo(otroId).x < nodo.x;
  });
}

// Pone el nombre del nodo donde no tape una arista:
// arriba si no tiene vecino justo encima, abajo si no lo tiene debajo;
// si tiene ambos, al costado que esté libre (derecha o izquierda).
function posicionEtiqueta(nodo) {
  let vecinoArriba = false, vecinoAbajo = false, vecinoDerecha = false;
  for (const arista of estado.aristas) {
    let otroId = null;
    if (arista.origen === nodo.id) otroId = arista.destino;
    if (arista.destino === nodo.id) otroId = arista.origen;
    if (otroId === null) continue;
    const otro = buscarNodo(otroId);
    if (otro.x === nodo.x && otro.y < nodo.y) vecinoArriba = true;
    if (otro.x === nodo.x && otro.y > nodo.y) vecinoAbajo = true;
    if (otro.y === nodo.y && otro.x > nodo.x) vecinoDerecha = true;
  }
  if (!vecinoArriba) return { x: nodo.x, y: nodo.y - 22, ancla: "middle" };
  if (!vecinoAbajo) return { x: nodo.x, y: nodo.y + 32, ancla: "middle" };
  if (vecinoDerecha && !hayVecinoIzquierda(nodo)) return { x: nodo.x - 19, y: nodo.y + 25, ancla: "end" };
  return { x: nodo.x + 19, y: nodo.y + 25, ancla: "start" };
}

// ----------------------------------------------------------
// Interacción con el plano y el panel
// ----------------------------------------------------------
async function alternarBloqueo(clave) {
  if (estado.bloqueadas.has(clave)) {
    estado.bloqueadas.delete(clave);
  } else {
    estado.bloqueadas.add(clave);
  }
  dibujarListaConexiones();
  // Si ya había una ruta, se RECALCULA con el nuevo bloqueo (objetivo del proyecto)
  if (estado.calculado) {
    await calcularRuta();
  } else {
    await validarConDFS();
  }
}

async function desbloquearTodas() {
  estado.bloqueadas.clear();
  dibujarListaConexiones();
  if (estado.calculado) await calcularRuta(); else await validarConDFS();
}

function elegirOrigen(id) {
  const nodo = buscarNodo(id);
  if (!nodo || nodo.tipo === "salida") return; // una salida no se elige como origen
  estado.origen = id;
  selectorOrigen.value = id;
  if (estado.calculado) {
    calcularRuta();
  } else {
    dibujarPlano();
  }
}

// Validación con DFS: ¿qué ambientes quedan sin salida con los bloqueos actuales?
async function validarConDFS() {
  try {
    const datos = await pedirJSON("/api/validacion", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ edificio: estado.edificio, bloqueadas: bloqueadasComoPares() }),
    });
    estado.sinSalida = new Set(datos.sin_salida.map(n => n.id));
    mostrarEstadoDFS(datos.sin_salida);
  } catch (e) {
    mostrarEstadoDFS(null);
  }
  dibujarPlano();
}

function mostrarEstadoDFS(sinSalida) {
  const caja = document.getElementById("estado-dfs");
  caja.innerHTML = "";
  if (sinSalida === null) {
    caja.className = "estado-dfs alerta";
    caja.textContent = "No se pudo validar el edificio con el servidor.";
    return;
  }
  if (sinSalida.length === 0) {
    caja.className = "estado-dfs";
    caja.textContent = "Validación con DFS: todos los ambientes tienen al menos una salida alcanzable.";
    return;
  }
  caja.className = "estado-dfs alerta";
  const titulo = document.createElement("strong");
  titulo.textContent = sinSalida.length + (sinSalida.length === 1 ? " ambiente sin salida" : " ambientes sin salida");
  caja.append(titulo, ": " + sinSalida.map(n => n.nombre).join(", ") + ". Están marcados en rojo en el plano.");
}

function bloqueadasComoPares() {
  return [...estado.bloqueadas].map(clave => clave.split("|"));
}

// ----------------------------------------------------------
// Cálculo de la ruta (POST /api/ruta)
// ----------------------------------------------------------
async function calcularRuta() {
  botonCalcular.disabled = true;
  botonCalcular.textContent = "Calculando…";
  try {
    const datos = await pedirJSON("/api/ruta", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        edificio: estado.edificio,
        origen: estado.origen,
        bloqueadas: bloqueadasComoPares(),
        criterio: criterioElegido(),
      }),
    });
    estado.calculado = true;
    mostrarResultado(datos);
  } catch (error) {
    mostrarMensaje(error.message, true);
  }
  botonCalcular.disabled = false;
  botonCalcular.textContent = "Calcular ruta";
}

function mostrarMensaje(texto, esAlerta) {
  const mensaje = document.getElementById("mensaje-resultado");
  mensaje.textContent = texto;
  mensaje.className = "mensaje" + (esAlerta ? " alerta" : "");
}

function limpiarResultado() {
  mostrarMensaje("Elija dónde está la persona y presione «Calcular ruta».", false);
  document.getElementById("bloque-ruta").hidden = true;
  document.getElementById("cuerpo-tabla").innerHTML = "";
}

function mostrarResultado(datos) {
  llenarTabla(datos.tabla);
  estado.sinSalida = new Set(datos.sin_salida.map(n => n.id));
  mostrarEstadoDFS(datos.sin_salida);

  if (!datos.encontrada) {
    estado.ruta = null;
    document.getElementById("bloque-ruta").hidden = true;
    mostrarMensaje(datos.mensaje, true);
    dibujarPlano();
    return;
  }

  estado.ruta = datos.ruta;
  dibujarPlano();

  const mensaje = document.getElementById("mensaje-resultado");
  mensaje.className = "mensaje criterio-usado";
  mensaje.textContent = datos.criterio === "distancia"
    ? "Ruta más corta en metros, calculada con Dijkstra multifuente."
    : "Ruta con menos tramos, calculada con BFS (no considera los metros de cada tramo).";

  document.getElementById("cifra-distancia").textContent = datos.distancia_total;
  document.getElementById("cifra-tiempo").textContent = datos.tiempo_estimado;
  document.getElementById("cifra-salida").textContent = datos.salida_nombre;

  // Itinerario paso a paso
  const itinerario = document.getElementById("itinerario");
  itinerario.innerHTML = "";
  for (const nombre of datos.ruta_nombres) {
    const paso = document.createElement("li");
    paso.textContent = nombre;
    itinerario.appendChild(paso);
  }

  mostrarComparacion(datos);
  document.getElementById("bloque-ruta").hidden = false;
}

// Tabla Dijkstra vs BFS con la ruta de ambos criterios
function mostrarComparacion(datos) {
  const filas = {};
  filas[datos.criterio] = datos;
  filas[datos.criterio === "distancia" ? "tramos" : "distancia"] = datos.alternativa;
  const nombres = { distancia: "Dijkstra (menor distancia)", tramos: "BFS (menos tramos)" };

  const cuerpo = document.getElementById("cuerpo-comparacion");
  cuerpo.innerHTML = "";
  for (const criterio of ["distancia", "tramos"]) {
    const r = filas[criterio];
    const tr = document.createElement("tr");
    if (criterio === datos.criterio) tr.className = "elegido";
    for (const valor of [nombres[criterio], r.distancia_total + " m", r.numero_tramos, r.salida_nombre]) {
      const td = document.createElement("td");
      td.textContent = valor;
      tr.appendChild(td);
    }
    cuerpo.appendChild(tr);
  }

  const diferencia = filas.tramos.distancia_total - filas.distancia.distancia_total;
  document.getElementById("nota-comparacion").textContent = diferencia === 0
    ? "Ambos criterios llevan a la misma distancia en este caso."
    : "La ruta con menos tramos es " + diferencia + " m más larga: en una evacuación importa la distancia real, "
      + "por eso Dijkstra es el algoritmo principal.";
}

function llenarTabla(tabla) {
  const cuerpo = document.getElementById("cuerpo-tabla");
  cuerpo.innerHTML = "";
  for (const fila of tabla) {
    const tr = document.createElement("tr");
    const celdaNombre = document.createElement("td");
    celdaNombre.textContent = fila.nombre;
    const celdaSalida = document.createElement("td");
    const celdaDistancia = document.createElement("td");
    celdaDistancia.className = "numero";
    if (fila.salida === null) {
      celdaSalida.textContent = "Sin salida disponible";
      celdaSalida.className = "sin-salida";
      celdaDistancia.textContent = "–";
    } else {
      celdaSalida.textContent = fila.salida;
      celdaDistancia.textContent = fila.distancia;
    }
    tr.append(celdaNombre, celdaSalida, celdaDistancia);
    cuerpo.appendChild(tr);
  }
}

// ----------------------------------------------------------
// Carga de un plano desde CSV (POST /api/cargar_csv)
// ----------------------------------------------------------
async function cargarCSV(evento) {
  evento.preventDefault();
  const formulario = evento.target;
  const mensaje = document.getElementById("mensaje-csv");
  const boton = formulario.querySelector("button");
  boton.disabled = true;
  mensaje.className = "mensaje-csv";
  mensaje.textContent = "Validando los archivos…";
  try {
    const datos = await pedirJSON("/api/cargar_csv", { method: "POST", body: new FormData(formulario) });
    mensaje.className = "mensaje-csv ok";
    mensaje.textContent = "Plano cargado: " + datos.nodos + " ambientes y " + datos.aristas + " conexiones.";
    formulario.reset();
    await cargarEdificios(datos.id);
  } catch (error) {
    mensaje.className = "mensaje-csv error";
    mensaje.textContent = error.message;
  }
  boton.disabled = false;
}

// ----------------------------------------------------------
// Pestañas (Rutas / Rendimiento)
// ----------------------------------------------------------
function cambiarVista(idVista) {
  for (const pestana of document.querySelectorAll(".pestana")) {
    const activa = pestana.dataset.vista === idVista;
    pestana.classList.toggle("activa", activa);
    pestana.setAttribute("aria-selected", activa);
  }
  for (const vista of document.querySelectorAll(".vista")) {
    vista.hidden = vista.id !== idVista;
  }
  if (idVista === "vista-rendimiento" && window.cargarRendimiento) {
    window.cargarRendimiento();
  }
}

// ----------------------------------------------------------
// Eventos e inicio
// ----------------------------------------------------------
selectorEdificio.addEventListener("change", () => cargarEdificio(selectorEdificio.value));
selectorOrigen.addEventListener("change", () => elegirOrigen(selectorOrigen.value));
for (const radio of document.querySelectorAll('input[name="criterio"]')) {
  radio.addEventListener("change", () => { if (estado.calculado) calcularRuta(); });
}
botonCalcular.addEventListener("click", calcularRuta);
filtroConexiones.addEventListener("input", dibujarListaConexiones);
document.getElementById("boton-desbloquear").addEventListener("click", desbloquearTodas);
document.getElementById("formulario-csv").addEventListener("submit", cargarCSV);
for (const pestana of document.querySelectorAll(".pestana")) {
  pestana.addEventListener("click", () => cambiarVista(pestana.dataset.vista));
}

cargarEdificios();
