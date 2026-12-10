// ==========================================================
// Evacúa Ya - vista "Rendimiento de los algoritmos"
//
// Muestra los tiempos REALES medidos por experimentos/medir_tiempos.py
// (GET /api/experimentos) o los vuelve a medir en este equipo
// (POST /api/experimentos). Los gráficos se dibujan en SVG sin librerías.
// ==========================================================

let rendimientoCargado = false;

const COLORES = {
  multi: "var(--verde)",
  porAmbiente: "var(--rojo)",
  bfs: "var(--serie-bfs)",
  dfs: "var(--serie-dfs)",
};

async function cargarRendimiento(medirDeNuevo) {
  if (rendimientoCargado && !medirDeNuevo) return;
  const estadoTexto = document.getElementById("estado-medicion");
  const boton = document.getElementById("boton-medir");
  boton.disabled = true;
  estadoTexto.textContent = medirDeNuevo ? "Midiendo… puede tardar unos segundos." : "Cargando resultados…";
  try {
    const datos = await pedirJSON("/api/experimentos", { method: medirDeNuevo ? "POST" : "GET" });
    mostrarRendimiento(datos.filas);
    rendimientoCargado = true;
    estadoTexto.textContent = medirDeNuevo
      ? "Medición hecha ahora en este equipo."
      : "Resultados guardados por python experimentos/medir_tiempos.py.";
  } catch (error) {
    estadoTexto.textContent = error.message;
  }
  boton.disabled = false;
}
window.cargarRendimiento = cargarRendimiento;

function mostrarRendimiento(filas) {
  const conPorAmbiente = filas.filter(f => f.por_ambiente_ms !== null);

  dibujarGrafico(document.getElementById("grafico-comparacion"), [
    { nombre: "Por ambiente", color: COLORES.porAmbiente, puntos: conPorAmbiente.map(f => [f.V, f.por_ambiente_ms]) },
    { nombre: "Multifuente", color: COLORES.multi, puntos: filas.map(f => [f.V, f.multifuente_ms]) },
  ], { logaritmico: true });

  dibujarGrafico(document.getElementById("grafico-crecimiento"), [
    { nombre: "Multifuente", color: COLORES.multi, puntos: filas.map(f => [f.V, f.multifuente_ms]) },
    { nombre: "BFS", color: COLORES.bfs, puntos: filas.map(f => [f.V, f.bfs_ms]) },
    { nombre: "DFS", color: COLORES.dfs, puntos: filas.map(f => [f.V, f.dfs_ms]) },
  ], { logaritmico: false });

  llenarTablaTiempos(filas);
  llenarTablaConstantes(filas);
  escribirConclusion(filas, conPorAmbiente);
}

// ----------------------------------------------------------
// Gráfico de líneas en SVG (escala lineal o logarítmica)
// ----------------------------------------------------------
function dibujarGrafico(svg, series, opciones) {
  svg.innerHTML = "";
  const ancho = 720, alto = 340;
  const margen = { izquierda: 70, derecha: 120, arriba: 18, abajo: 52 };
  const log = opciones.logaritmico;

  const todos = series.flatMap(s => s.puntos);
  const xs = todos.map(p => p[0]), ys = todos.map(p => p[1]);
  let minX = Math.min(...xs), maxX = Math.max(...xs);
  let minY = log ? Math.min(...ys) : 0, maxY = Math.max(...ys);
  if (log) {
    minX = Math.pow(10, Math.floor(Math.log10(minX)));
    maxX = Math.pow(10, Math.ceil(Math.log10(maxX)));
    minY = Math.pow(10, Math.floor(Math.log10(minY)));
    maxY = Math.pow(10, Math.ceil(Math.log10(maxY)));
  } else {
    minX = 0;
    maxY = redondearHaciaArriba(maxY);
    maxX = redondearHaciaArriba(maxX);
  }

  const transformar = v => (log ? Math.log10(v) : v);
  const escalaX = v => margen.izquierda + (transformar(v) - transformar(minX))
    / (transformar(maxX) - transformar(minX)) * (ancho - margen.izquierda - margen.derecha);
  const escalaY = v => alto - margen.abajo - (transformar(v) - transformar(minY))
    / (transformar(maxY) - transformar(minY)) * (alto - margen.arriba - margen.abajo);

  // Rejilla y marcas de los ejes
  for (const valor of marcas(minY, maxY, log)) {
    const y = escalaY(valor);
    svg.appendChild(crearSVG("line", { x1: margen.izquierda, x2: ancho - margen.derecha, y1: y, y2: y, class: "rejilla" }));
    const texto = crearSVG("text", { x: margen.izquierda - 8, y: y + 4, "text-anchor": "end", class: "marca" });
    texto.textContent = formatoNumero(valor);
    svg.appendChild(texto);
  }
  for (const valor of marcas(minX, maxX, log)) {
    const x = escalaX(valor);
    const texto = crearSVG("text", { x: x, y: alto - margen.abajo + 18, "text-anchor": "middle", class: "marca" });
    texto.textContent = formatoNumero(valor);
    svg.appendChild(texto);
  }
  svg.appendChild(crearSVG("line", { x1: margen.izquierda, x2: margen.izquierda, y1: margen.arriba, y2: alto - margen.abajo, class: "eje" }));
  svg.appendChild(crearSVG("line", { x1: margen.izquierda, x2: ancho - margen.derecha, y1: alto - margen.abajo, y2: alto - margen.abajo, class: "eje" }));

  const tituloX = crearSVG("text", { x: (margen.izquierda + ancho - margen.derecha) / 2, y: alto - 10, "text-anchor": "middle", class: "titulo-eje" });
  tituloX.textContent = "Número de nodos del edificio (V)";
  const tituloY = crearSVG("text", { x: 16, y: (alto - margen.abajo) / 2, "text-anchor": "middle", class: "titulo-eje",
    transform: "rotate(-90 16 " + (alto - margen.abajo) / 2 + ")" });
  tituloY.textContent = "Tiempo (ms)";
  svg.append(tituloX, tituloY);

  // Series: línea, puntos y nombre al final de la línea
  const posicionesNombre = [];
  for (const serie of series) {
    if (serie.puntos.length === 0) continue;
    const puntos = serie.puntos.map(p => escalaX(p[0]) + "," + escalaY(p[1])).join(" ");
    svg.appendChild(crearSVG("polyline", { points: puntos, class: "serie", stroke: serie.color }));
    for (const p of serie.puntos) {
      const punto = crearSVG("circle", { cx: escalaX(p[0]), cy: escalaY(p[1]), r: 4.5, class: "punto", fill: serie.color });
      const ayuda = crearSVG("title", {});
      ayuda.textContent = serie.nombre + ": " + p[1] + " ms con " + p[0] + " nodos";
      punto.appendChild(ayuda);
      svg.appendChild(punto);
    }
    const ultimo = serie.puntos[serie.puntos.length - 1];
    let y = escalaY(ultimo[1]) + 4;
    // Evita que dos nombres se encimen
    for (const otra of posicionesNombre) {
      if (Math.abs(otra - y) < 16) y = otra + 16;
    }
    posicionesNombre.push(y);
    const nombre = crearSVG("text", { x: escalaX(ultimo[0]) + 10, y: y, class: "nombre-serie", fill: serie.color });
    nombre.textContent = serie.nombre;
    svg.appendChild(nombre);
  }
}

function redondearHaciaArriba(valor) {
  const potencia = Math.pow(10, Math.floor(Math.log10(valor)));
  for (const paso of [1, 2, 2.5, 5, 10]) {
    if (paso * potencia >= valor) return paso * potencia;
  }
  return 10 * potencia;
}

function marcas(minimo, maximo, log) {
  const lista = [];
  if (log) {
    for (let v = minimo; v <= maximo * 1.0001; v *= 10) lista.push(v);
  } else {
    const paso = maximo / 5;
    for (let i = 0; i <= 5; i++) lista.push(minimo + paso * i);
  }
  return lista;
}

function formatoNumero(valor) {
  if (valor >= 1000) return (valor / 1000).toLocaleString("es") + " mil";
  if (valor < 1) return valor.toLocaleString("es", { maximumFractionDigits: 2 });
  return valor.toLocaleString("es", { maximumFractionDigits: 1 });
}

// ----------------------------------------------------------
// Tablas
// ----------------------------------------------------------
function celda(fila, texto, clase) {
  const td = document.createElement("td");
  td.textContent = texto;
  if (clase) td.className = clase;
  fila.appendChild(td);
}

function llenarTablaTiempos(filas) {
  const cuerpo = document.getElementById("cuerpo-tiempos");
  cuerpo.innerHTML = "";
  for (const f of filas) {
    const tr = document.createElement("tr");
    celda(tr, f.V);
    celda(tr, f.E);
    celda(tr, f.multifuente_ms, "destacado");
    celda(tr, f.por_ambiente_ms === null ? "no medido" : f.por_ambiente_ms);
    celda(tr, f.aceleracion === null ? "–" : f.aceleracion + " veces");
    celda(tr, f.bfs_ms);
    celda(tr, f.dfs_ms);
    celda(tr, f.resultados_coinciden === null ? "–" : (f.resultados_coinciden ? "sí" : "no"));
    cuerpo.appendChild(tr);
  }
}

function llenarTablaConstantes(filas) {
  const cuerpo = document.getElementById("cuerpo-constantes");
  cuerpo.innerHTML = "";
  for (const f of filas) {
    const tr = document.createElement("tr");
    celda(tr, f.V);
    celda(tr, f.c_multifuente_ns);
    celda(tr, f.c_por_ambiente_ns === null ? "–" : f.c_por_ambiente_ns);
    celda(tr, f.c_bfs_ns);
    celda(tr, f.c_dfs_ns);
    cuerpo.appendChild(tr);
  }
}

// ----------------------------------------------------------
// Conclusión escrita a partir de los datos medidos
// ----------------------------------------------------------
// Exponente experimental: si el tiempo crece como V^k, entonces
// k = log(t2 / t1) / log(V2 / V1). Se compara con la teoría
// (k ≈ 1 para O((V+E) log V) y k ≈ 2 para O(V·(V+E) log V)).
function exponente(v1, t1, v2, t2) {
  return Math.log(t2 / t1) / Math.log(v2 / v1);
}

function escribirConclusion(filas, conPorAmbiente) {
  const caja = document.getElementById("conclusion-rendimiento");
  caja.innerHTML = "";
  if (filas.length < 2) return;

  const parrafos = [];
  const primero = filas[0], ultimo = filas[filas.length - 1];
  const kMulti = exponente(primero.V, primero.multifuente_ms, ultimo.V, ultimo.multifuente_ms);
  parrafos.push("Al pasar de " + primero.V + " a " + ultimo.V + " nodos, el tiempo de Dijkstra "
    + "multifuente crece como V elevado a " + kMulti.toFixed(2) + ", es decir, casi proporcional al tamaño, como "
    + "predice O((V+E) log V) en un edificio donde E es parecido a V. Su constante baja un poco al crecer V "
    + "porque el heap casi nunca guarda los V nodos a la vez: log V es una cota superior del costo real.");

  if (conPorAmbiente.length >= 2) {
    const a = conPorAmbiente[0], b = conPorAmbiente[conPorAmbiente.length - 1];
    const kPor = exponente(a.V, a.por_ambiente_ms, b.V, b.por_ambiente_ms);
    parrafos.push("Ejecutar Dijkstra por cada ambiente crece como V elevado a " + kPor.toFixed(2)
      + ": casi cuadrático, porque repite V veces un recorrido de costo (V+E) log V. Con "
      + b.V + " nodos la versión multifuente es " + b.aceleracion
      + " veces más rápida y, en todas las mediciones, ambas dan exactamente las mismas distancias.");
  }

  parrafos.push("BFS y DFS son los más rápidos porque no usan cola de prioridad (O(V+E), sin el factor log V). "
    + "Aun así, BFS no sirve como criterio principal: minimiza tramos, no metros. Dijkstra multifuente es la mejor "
    + "opción cuando se necesita la salida de todos los ambientes; Dijkstra desde un solo origen solo conviene si "
    + "se consulta un único ambiente.");

  for (const texto of parrafos) {
    const p = document.createElement("p");
    p.textContent = texto;
    caja.appendChild(p);
  }
}

document.getElementById("boton-medir").addEventListener("click", () => cargarRendimiento(true));
