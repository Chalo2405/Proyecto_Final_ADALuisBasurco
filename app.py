"""
Servidor Flask de Evacúa Ya.

Ejecutar:  python app.py   y abrir  http://127.0.0.1:5000
(en macOS, si el puerto 5000 está ocupado:  PUERTO=5050 python app.py)

En la nube (Vercel) no se ejecuta este archivo directamente: Vercel importa el
objeto `app` y lo atiende como una función serverless.

El servidor es el "puente" entre la página web (JavaScript) y los algoritmos
(Python): la página envía los datos por los endpoints /api/... y recibe los
resultados en formato JSON.
"""

import json
import os
import re
import tempfile

from flask import Flask, jsonify, render_template, request

from algoritmos.grafo import Grafo
from algoritmos.dijkstra import dijkstra_multifuente, reconstruir_ruta, INFINITO
from algoritmos.bfs import ruta_menos_tramos
from algoritmos.dfs import ambientes_sin_salida
from experimentos.medir_tiempos import ejecutar_experimentos, CARPETA_RESULTADOS

RAIZ = os.path.dirname(os.path.abspath(__file__))
CARPETA_DATOS = os.path.join(RAIZ, "datos")

# Vercel define la variable VERCEL. Allí el disco del proyecto es de solo lectura
# y lo único escribible es /tmp, que además es temporal: los planos subidos duran
# mientras la instancia del servidor siga activa.
EN_LA_NUBE = bool(os.environ.get("VERCEL"))
if EN_LA_NUBE:
    CARPETA_SUBIDOS = os.path.join(tempfile.gettempdir(), "evacua_ya_subidos")
else:
    CARPETA_SUBIDOS = os.path.join(CARPETA_DATOS, "subidos")  # planos cargados desde la web

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024  # archivos CSV de hasta 2 MB


# ----------------------------------------------------------------------
# Funciones de apoyo
# ----------------------------------------------------------------------

def nombre_legible(identificador):
    """'biblioteca_central' -> 'Biblioteca central'."""
    texto = identificador.replace("_", " ").strip()
    return texto[:1].upper() + texto[1:]


def catalogo_edificios():
    """
    Recorre datos/ y datos/subidos/ y devuelve un diccionario:
        id -> {"formato": "json"|"csv", "rutas": [...], "subido": bool}
    Un edificio CSV está formado por el par <id>_nodos.csv + <id>_aristas.csv.
    """
    catalogo = {}
    for carpeta, subido in ((CARPETA_DATOS, False), (CARPETA_SUBIDOS, True)):
        if not os.path.isdir(carpeta):
            continue
        archivos = sorted(os.listdir(carpeta))
        for archivo in archivos:
            ruta = os.path.join(carpeta, archivo)
            if archivo.endswith(".json"):
                catalogo[archivo[:-5]] = {"formato": "json", "rutas": [ruta], "subido": subido}
            elif archivo.endswith("_nodos.csv"):
                identificador = archivo[:-len("_nodos.csv")]
                ruta_aristas = os.path.join(carpeta, identificador + "_aristas.csv")
                if os.path.exists(ruta_aristas):
                    catalogo[identificador] = {"formato": "csv", "rutas": [ruta, ruta_aristas],
                                               "subido": subido}
    return catalogo


def cargar_edificio(identificador):
    """Carga un edificio (JSON o CSV) por su id. Devuelve None si no existe."""
    entrada = catalogo_edificios().get(identificador)
    if entrada is None:
        return None
    if entrada["formato"] == "json":
        return Grafo().cargar_desde_json(entrada["rutas"][0])
    return Grafo().cargar_desde_csv(entrada["rutas"][0], entrada["rutas"][1],
                                    nombre=nombre_legible(identificador))


def distancia_de_ruta(grafo, ruta):
    """Suma los metros de cada tramo de una ruta (se usa para la ruta de BFS)."""
    total = 0
    for i in range(len(ruta) - 1):
        for vecino, distancia in grafo.vecinos(ruta[i]):
            if vecino == ruta[i + 1]:
                total += distancia
                break
    return total


def validar_bloqueadas(bloqueadas):
    """True si 'bloqueadas' es una lista de pares [a, b]."""
    if not isinstance(bloqueadas, list):
        return False
    for par in bloqueadas:
        if not isinstance(par, list) or len(par) != 2:
            return False
    return True


def lista_sin_salida(grafo):
    """Ejecuta el DFS y devuelve los ambientes sin salida como [{id, nombre}]."""
    resultado = []
    for nodo in ambientes_sin_salida(grafo, grafo.salidas()):
        resultado.append({"id": nodo, "nombre": grafo.nombre_de(nodo)})
    return resultado


def resumen_ruta(grafo, ruta):
    """Arma el diccionario que describe una ruta para la interfaz."""
    total = distancia_de_ruta(grafo, ruta)
    return {
        "ruta": ruta,
        "ruta_nombres": [grafo.nombre_de(n) for n in ruta],
        "distancia_total": total,
        "numero_tramos": len(ruta) - 1,
        "salida": ruta[-1],
        "salida_nombre": grafo.nombre_de(ruta[-1]),
        "tiempo_estimado": round(total / grafo.velocidad_caminata, 1),
    }


def error(mensaje, codigo=400):
    return jsonify({"error": mensaje}), codigo


# ----------------------------------------------------------------------
# Endpoints: página y edificios
# ----------------------------------------------------------------------

@app.route("/")
def inicio():
    return render_template("index.html")


@app.route("/api/edificios")
def api_edificios():
    """Lista de edificios disponibles (JSON y CSV)."""
    lista = []
    for identificador, entrada in catalogo_edificios().items():
        grafo = cargar_edificio(identificador)
        lista.append({
            "id": identificador,
            "nombre": grafo.nombre or nombre_legible(identificador),
            "formato": entrada["formato"],
            "subido": entrada["subido"],
            "nodos": len(grafo.nodos()),
        })
    return jsonify(lista)


@app.route("/api/edificio/<identificador>")
def api_edificio(identificador):
    """Nodos y aristas de un edificio, para dibujar el plano."""
    grafo = cargar_edificio(identificador)
    if grafo is None:
        return error("El edificio '" + identificador + "' no existe.", 404)

    nodos = [grafo.datos_nodos[n] for n in grafo.nodos()]
    aristas = []
    for origen, destino, distancia in grafo.aristas():
        aristas.append({"origen": origen, "destino": destino, "distancia": distancia})

    return jsonify({"id": identificador, "nombre": grafo.nombre, "nodos": nodos, "aristas": aristas,
                    "velocidad_caminata": grafo.velocidad_caminata})


@app.route("/api/cargar_csv", methods=["POST"])
def api_cargar_csv():
    """
    Recibe un plano nuevo en dos archivos CSV (nodos y aristas) y un nombre.
    Primero lo valida con Grafo.cargar_desde_csv(); solo si es correcto se
    guarda en datos/subidos/ y queda disponible en el selector.
    """
    nombre = request.form.get("nombre", "").strip().lower()
    nombre = re.sub(r"[^a-z0-9áéíóúñ]+", "_", nombre).strip("_")
    archivo_nodos = request.files.get("nodos")
    archivo_aristas = request.files.get("aristas")

    if nombre == "":
        return error("Escriba un nombre para el edificio.")
    if archivo_nodos is None or archivo_aristas is None:
        return error("Adjunte los dos archivos: nodos.csv y aristas.csv.")
    if nombre in catalogo_edificios():
        return error("Ya existe un edificio llamado '" + nombre + "'. Elija otro nombre.")

    contenido_nodos = archivo_nodos.read()
    contenido_aristas = archivo_aristas.read()

    # Se valida en archivos temporales antes de guardar nada
    with tempfile.TemporaryDirectory() as carpeta_temporal:
        ruta_n = os.path.join(carpeta_temporal, "nodos.csv")
        ruta_a = os.path.join(carpeta_temporal, "aristas.csv")
        with open(ruta_n, "wb") as f:
            f.write(contenido_nodos)
        with open(ruta_a, "wb") as f:
            f.write(contenido_aristas)
        try:
            grafo = Grafo().cargar_desde_csv(ruta_n, ruta_a, nombre=nombre_legible(nombre))
        except (ValueError, UnicodeDecodeError) as problema:
            return error(str(problema))

    os.makedirs(CARPETA_SUBIDOS, exist_ok=True)
    with open(os.path.join(CARPETA_SUBIDOS, nombre + "_nodos.csv"), "wb") as f:
        f.write(contenido_nodos)
    with open(os.path.join(CARPETA_SUBIDOS, nombre + "_aristas.csv"), "wb") as f:
        f.write(contenido_aristas)

    return jsonify({"id": nombre, "nombre": grafo.nombre, "nodos": len(grafo.nodos()),
                    "aristas": grafo.numero_aristas(), "sin_salida": lista_sin_salida(grafo)})


# ----------------------------------------------------------------------
# Endpoints: algoritmos
# ----------------------------------------------------------------------

@app.route("/api/ruta", methods=["POST"])
def api_ruta():
    """
    Body JSON: {edificio, origen, bloqueadas: [[a, b], ...], criterio}
    criterio = "distancia" (Dijkstra) o "tramos" (BFS).

    Devuelve la ruta según el criterio elegido, la ruta del otro criterio
    (para compararlas), la tabla de salida asignada a cada ambiente
    (Dijkstra multifuente) y los ambientes sin salida (DFS).
    """
    datos = request.get_json(silent=True)
    if not datos:
        return error("Se esperaba un cuerpo JSON.")

    # --- Validación de entradas ---
    grafo_original = cargar_edificio(datos.get("edificio", ""))
    if grafo_original is None:
        return error("El edificio indicado no existe.", 404)

    origen = datos.get("origen")
    if not grafo_original.existe_nodo(origen):
        return error("El ambiente de origen '" + str(origen) + "' no existe en el edificio.")

    criterio = datos.get("criterio", "distancia")
    if criterio not in ("distancia", "tramos"):
        return error("El criterio debe ser 'distancia' o 'tramos'.")

    bloqueadas = datos.get("bloqueadas", [])
    if not validar_bloqueadas(bloqueadas):
        return error("'bloqueadas' debe ser una lista de pares [a, b].")

    # --- Cálculo ---
    grafo = grafo_original.copia_sin_aristas(bloqueadas)
    salidas = grafo.salidas()

    # 1) Dijkstra multifuente: UNA ejecución da la salida de TODOS los ambientes
    distancia, previo, salida_asignada = dijkstra_multifuente(grafo, salidas)

    tabla = []
    for nodo in grafo.nodos():
        if grafo.datos_nodos[nodo].get("tipo") == "salida":
            continue
        alcanzable = distancia[nodo] != INFINITO
        tabla.append({
            "id": nodo,
            "nombre": grafo.nombre_de(nodo),
            "salida": grafo.nombre_de(salida_asignada[nodo]) if alcanzable else None,
            "distancia": distancia[nodo] if alcanzable else None,
        })

    # 2) DFS: ambientes que quedaron sin ninguna salida
    sin_salida = lista_sin_salida(grafo)

    if distancia[origen] == INFINITO:
        return jsonify({
            "encontrada": False,
            "mensaje": grafo.nombre_de(origen) + " no tiene ninguna salida alcanzable. "
                       "Desbloquee alguna conexión cercana para abrir un camino.",
            "tabla": tabla,
            "sin_salida": sin_salida,
        })

    # 3) Rutas de ambos criterios (Dijkstra y BFS) para poder compararlas
    ruta_dijkstra = reconstruir_ruta(previo, origen)
    ruta_bfs, _tramos = ruta_menos_tramos(grafo, origen, salidas)
    rutas = {"distancia": resumen_ruta(grafo, ruta_dijkstra), "tramos": resumen_ruta(grafo, ruta_bfs)}
    alternativo = "tramos" if criterio == "distancia" else "distancia"

    respuesta = dict(rutas[criterio])
    respuesta.update({
        "encontrada": True,
        "criterio": criterio,
        "alternativa": rutas[alternativo],
        "tabla": tabla,
        "sin_salida": sin_salida,
    })
    return jsonify(respuesta)


@app.route("/api/validacion", methods=["POST"])
def api_validacion():
    """
    Validación con DFS: con las conexiones bloqueadas indicadas, ¿qué
    ambientes se quedan sin ninguna salida? Body: {edificio, bloqueadas}.
    """
    datos = request.get_json(silent=True) or {}
    grafo_original = cargar_edificio(datos.get("edificio", ""))
    if grafo_original is None:
        return error("El edificio indicado no existe.", 404)
    bloqueadas = datos.get("bloqueadas", [])
    if not validar_bloqueadas(bloqueadas):
        return error("'bloqueadas' debe ser una lista de pares [a, b].")

    grafo = grafo_original.copia_sin_aristas(bloqueadas)
    return jsonify({"sin_salida": lista_sin_salida(grafo)})


@app.route("/api/experimentos", methods=["GET", "POST"])
def api_experimentos():
    """
    GET:  resultados guardados por  python experimentos/medir_tiempos.py
    POST: vuelve a medir AHORA con tamaños moderados (tarda unos segundos).
    """
    if request.method == "POST":
        filas = ejecutar_experimentos(tamanos=[100, 500, 1000, 2000, 5000, 10000],
                                      limite_por_ambiente=2000, repeticiones=3, mostrar=False)
        return jsonify({"origen": "en_vivo", "filas": filas})

    ruta = os.path.join(CARPETA_RESULTADOS, "tiempos.json")
    if not os.path.exists(ruta):
        return error("Aún no hay resultados. Ejecute: python experimentos/medir_tiempos.py", 404)
    with open(ruta, "r", encoding="utf-8") as archivo:
        return jsonify({"origen": "guardado", "filas": json.load(archivo)})


if __name__ == "__main__":
    # Puerto 5000 por defecto. En macOS el 5000 suele estar ocupado por
    # "Receptor AirPlay"; en ese caso:  PUERTO=5050 python app.py
    puerto = int(os.environ.get("PUERTO", 5000))
    app.run(host="127.0.0.1", port=puerto, debug=True)
