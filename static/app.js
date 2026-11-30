// ==========================================================
// Evacúa Ya - lógica del frontend (JavaScript puro)
// ==========================================================

// Estado de la aplicación
const estado = {
  edificio: null,      // nombre del archivo (sin .json)
  nodos: [],           // lista de nodos del edificio
  aristas: [],         // lista de aristas {origen, destino, distancia}
  bloqueadas: new Set(), // claves "a|b" de las aristas bloqueadas
  origen: null,        // id del ambiente de origen
  ruta: null,          // ruta calculada (lista de ids)
};

// Referencias a elementos de la página
const selectorEdificio = document.getElementById("selector-edificio");
const selectorOrigen = document.getElementById("selector-origen");
const selectorCriterio = document.getElementById("selector-criterio");
const listaConexiones = document.getElementById("lista-conexiones");
const contadorBloqueadas = document.getElementById("contador-bloqueadas");
const botonCalcular = document.getElementById("boton-calcular");
const plano = document.getElementById("plano");

const SVG_NS = "http://www.w3.org/2000/svg";
const LETRA_TIPO = { aula: "A", pasillo: "P", hall: "H", escalera: "E", salida: "S" };

// Clave única de una arista (no dirigida): el orden de a y b no importa
function claveArista(a, b) {
  return a < b ? a + "|" + b : b + "|" + a;
}

function buscarNodo(id) {
  return estado.nodos.find(n => n.id === id);
}

// Crea un elemento SVG con sus atributos
function crearSVG(etiqueta, atributos) {
  const elemento = document.createElementNS(SVG_NS, etiqueta);
  for (const nombre in atributos) {
    elemento.setAttribute(nombre, atributos[nombre]);
  }
  return elemento;
}

// ----------------------------------------------------------
// Carga de datos desde el servidor
// ----------------------------------------------------------
async function cargarEdificios() {
  const respuesta = await fetch("/api/edificios");
  const edificios = await respuesta.json();
  selectorEdificio.innerHTML = "";
  for (const nombre of edificios) {
    const opcion = document.createElement("option");
    opcion.value = nombre;
    opcion.textContent = nombre.replace(/_/g, " ");
    selectorEdificio.appendChild(opcion);
  }
  // Se muestra primero el pabellón si existe
  if (edificios.includes("edificio_pabellon")) {
    selectorEdificio.value = "edificio_pabellon";
  }
  await cargarEdificio(selectorEdificio.value);
}

async function cargarEdificio(nombre) {
  const respuesta = await fetch("/api/edificio/" + nombre);
  const datos = await respuesta.json();

  estado.edificio = nombre;
  estado.nodos = datos.nodos;
  estado.aristas = datos.aristas;
  estado.bloqueadas = new Set();
  estado.ruta = null;
  estado.origen = null;

  document.getElementById("titulo-plano").textContent = "Plano – " + datos.nombre;

  // Llenar el selector de origen (las salidas no se listan como origen)
  selectorOrigen.innerHTML = "";
  for (const nodo of estado.nodos) {
    if (nodo.tipo === "salida") continue;
    const opcion = document.createElement("option");
    opcion.value = nodo.id;
    opcion.textContent = nodo.nombre + " (piso " + nodo.piso + ")";
    selectorOrigen.appendChild(opcion);
  }
  estado.origen = selectorOrigen.value;

  dibujarListaConexiones();
  limpiarResultado();
  dibujarPlano();
}

// ----------------------------------------------------------
// Lista de conexiones con casillas
// ----------------------------------------------------------
function dibujarListaConexiones() {
  listaConexiones.innerHTML = "";
  for (const arista of estado.aristas) {
    const clave = claveArista(arista.origen, arista.destino);
    const etiqueta = document.createElement("label");
    const casilla = document.createElement("input");
    casilla.type = "checkbox";
    casilla.checked = estado.bloqueadas.has(clave);
    casilla.addEventListener("change", () => alternarBloqueo(clave));

    const texto = document.createElement("span");
    texto.textContent = buscarNodo(arista.origen).nombre + " – " + buscarNodo(arista.destino).nombre;
    const metros = document.createElement("span");
    metros.className = "metros";
    metros.textContent = arista.distancia + " m";

    etiqueta.append(casilla, texto, metros);
    listaConexiones.appendChild(etiqueta);
  }
  contadorBloqueadas.textContent = estado.bloqueadas.size + " marcadas";
}

// ----------------------------------------------------------
// Dibujo del plano en SVG
// ----------------------------------------------------------
function dibujarPlano() {
  plano.innerHTML = "";

  // Ajustar el viewBox al tamaño del edificio (con margen)
  const xs = estado.nodos.map(n => n.x);
  const ys = estado.nodos.map(n => n.y);
  const minX = Math.min(...xs) - 90, minY = Math.min(...ys) - 50;
  const ancho = Math.max(...xs) - minX + 150, alto = Math.max(...ys) - minY + 50;
  plano.setAttribute("viewBox", minX + " " + minY + " " + ancho + " " + alto);

  dibujarPisos(minX, ancho);

  // 1) Aristas (debajo de todo)
  for (const arista of estado.aristas) {
    const a = buscarNodo(arista.origen), b = buscarNodo(arista.destino);
    const clave = claveArista(arista.origen, arista.destino);
    const linea = crearSVG("line", {
      x1: a.x, y1: a.y, x2: b.x, y2: b.y,
      class: "arista" + (estado.bloqueadas.has(clave) ? " bloqueada" : ""),
    });
    // Zona invisible más gruesa para que sea fácil hacer clic en la arista
    const zona = crearSVG("line", { x1: a.x, y1: a.y, x2: b.x, y2: b.y, class: "arista-zona" });
    zona.addEventListener("click", () => alternarBloqueo(clave));
    const titulo = crearSVG("title", {});
    titulo.textContent = a.nombre + " – " + b.nombre + " (" + arista.distancia + " m)";
    zona.appendChild(titulo);

    // Texto de la distancia: a la derecha si la arista es vertical, encima si no
    const esVertical = a.x === b.x;
    const texto = crearSVG("text", {
      x: (a.x + b.x) / 2 + (esVertical ? 8 : 0),
      y: (a.y + b.y) / 2 + (esVertical ? 4 : -7),
      "text-anchor": esVertical ? "start" : "middle",
      class: "texto-distancia",
    });
    texto.textContent = arista.distancia + " m";
    plano.append(linea, zona, texto);
  }

  // 2) Ruta calculada (encima de las aristas)
  if (estado.ruta && estado.ruta.length > 1) {
    const puntos = estado.ruta.map(id => buscarNodo(id).x + "," + buscarNodo(id).y).join(" ");
    const polilinea = crearSVG("polyline", { points: puntos, class: "linea-ruta-svg" });
    plano.appendChild(polilinea);
    // Animación: la línea se "dibuja" desde el origen hasta la salida
    const largo = polilinea.getTotalLength();
    polilinea.style.strokeDasharray = largo;
    polilinea.style.strokeDashoffset = largo;
  }

  // 3) Nodos (encima de todo)
  for (const nodo of estado.nodos) {
    const grupo = crearSVG("g", {
      class: "nodo " + nodo.tipo + (nodo.id === estado.origen ? " origen" : ""),
    });
    grupo.appendChild(crearSVG("circle", { cx: nodo.x, cy: nodo.y, r: 16 }));
    const letra = crearSVG("text", {
      x: nodo.x, y: nodo.y + 4, "text-anchor": "middle", class: "letra",
    });
    letra.textContent = LETRA_TIPO[nodo.tipo] || "?";
    const posicion = posicionEtiqueta(nodo);
    const etiqueta = crearSVG("text", {
      x: posicion.x, y: posicion.y, "text-anchor": posicion.ancla, class: "etiqueta",
      stroke: "#fff", "stroke-width": 3, "paint-order": "stroke",
    });
    etiqueta.textContent = nodo.nombre;
    grupo.append(letra, etiqueta);
    grupo.addEventListener("click", () => elegirOrigen(nodo.id));
    plano.appendChild(grupo);
  }
}

// Elige dónde poner el nombre del nodo para que no tape una arista vertical:
// arriba si no tiene vecino justo encima, abajo si no lo tiene debajo,
// y si tiene ambos, abajo a la derecha.
function posicionEtiqueta(nodo) {
  let vecinoArriba = false, vecinoAbajo = false;
  for (const arista of estado.aristas) {
    let otroId = null;
    if (arista.origen === nodo.id) otroId = arista.destino;
    if (arista.destino === nodo.id) otroId = arista.origen;
    if (otroId === null) continue;
    const otro = buscarNodo(otroId);
    if (otro.x === nodo.x && otro.y < nodo.y) vecinoArriba = true;
    if (otro.x === nodo.x && otro.y > nodo.y) vecinoAbajo = true;
  }
  if (!vecinoArriba) return { x: nodo.x, y: nodo.y - 23, ancla: "middle" };
  if (!vecinoAbajo) return { x: nodo.x, y: nodo.y + 31, ancla: "middle" };
  return { x: nodo.x + 20, y: nodo.y + 24, ancla: "start" };
}

// Títulos "Piso 1", "Piso 2" y una línea punteada que los separa
function dibujarPisos(minX, ancho) {
  const pisos = [...new Set(estado.nodos.map(n => n.piso))].sort();
  if (pisos.length < 2) return;
  for (let i = 0; i < pisos.length; i++) {
    const ysPiso = estado.nodos.filter(n => n.piso === pisos[i] && n.tipo !== "escalera").map(n => n.y);
    const titulo = crearSVG("text", { x: minX + 10, y: Math.min(...ysPiso) - 18, class: "titulo-piso" });
    titulo.textContent = "PISO " + pisos[i];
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

// ----------------------------------------------------------
// Interacción
// ----------------------------------------------------------
function alternarBloqueo(clave) {
  if (estado.bloqueadas.has(clave)) {
    estado.bloqueadas.delete(clave);
  } else {
    estado.bloqueadas.add(clave);
  }
  estado.ruta = null; // la ruta anterior ya no es válida
  dibujarListaConexiones();
  dibujarPlano();
}

function elegirOrigen(id) {
  const nodo = buscarNodo(id);
  if (nodo.tipo === "salida") return; // una salida no se elige como origen
  estado.origen = id;
  selectorOrigen.value = id;
  estado.ruta = null;
  dibujarPlano();
}

// ----------------------------------------------------------
// Cálculo de la ruta (llamada a POST /api/ruta)
// ----------------------------------------------------------
async function calcularRuta() {
  botonCalcular.disabled = true;
  botonCalcular.textContent = "Calculando...";

  const bloqueadas = [...estado.bloqueadas].map(clave => clave.split("|"));
  try {
    const respuesta = await fetch("/api/ruta", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        edificio: estado.edificio,
        origen: estado.origen,
        bloqueadas: bloqueadas,
        criterio: selectorCriterio.value,
      }),
    });
    const datos = await respuesta.json();
    if (!respuesta.ok) {
      mostrarMensaje(datos.error || "Ocurrió un error en el servidor.", true);
    } else {
      mostrarResultado(datos);
    }
  } catch (e) {
    mostrarMensaje("No se pudo conectar con el servidor.", true);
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
  mostrarMensaje("Elija un ambiente de origen y presione «Calcular ruta».", false);
  document.getElementById("ruta-pasos").innerHTML = "";
  document.getElementById("ind-distancia").textContent = "–";
  document.getElementById("ind-tiempo").textContent = "–";
  document.getElementById("ind-salida").textContent = "–";
  document.getElementById("cuerpo-tabla").innerHTML = "";
}

function mostrarResultado(datos) {
  limpiarResultado();
  llenarTabla(datos.tabla);

  if (!datos.encontrada) {
    estado.ruta = null;
    dibujarPlano();
    mostrarMensaje("⚠ " + datos.mensaje, true);
    return;
  }

  estado.ruta = datos.ruta;
  dibujarPlano();

  const nombreCriterio = datos.criterio === "distancia"
    ? "Criterio: menor distancia (Dijkstra multifuente)"
    : "Criterio alternativo: menos tramos (BFS)";
  mostrarMensaje(nombreCriterio + " · " + datos.numero_tramos + " tramos", false);

  // Ruta paso a paso con flechas
  const contenedor = document.getElementById("ruta-pasos");
  datos.ruta_nombres.forEach((nombre, i) => {
    if (i > 0) {
      const flecha = document.createElement("span");
      flecha.className = "flecha";
      flecha.textContent = "→";
      contenedor.appendChild(flecha);
    }
    const paso = document.createElement("span");
    paso.className = "paso" + (i === datos.ruta_nombres.length - 1 ? " final" : "");
    paso.textContent = nombre;
    contenedor.appendChild(paso);
  });

  document.getElementById("ind-distancia").textContent = datos.distancia_total;
  document.getElementById("ind-tiempo").textContent = datos.tiempo_estimado;
  document.getElementById("ind-salida").textContent = datos.salida_nombre;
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
// Eventos e inicio
// ----------------------------------------------------------
selectorEdificio.addEventListener("change", () => cargarEdificio(selectorEdificio.value));
selectorOrigen.addEventListener("change", () => elegirOrigen(selectorOrigen.value));
selectorCriterio.addEventListener("change", () => { estado.ruta = null; dibujarPlano(); });
botonCalcular.addEventListener("click", calcularRuta);

cargarEdificios();
