"""
Servidor Flask de Evacúa Ya.

Ejecutar:  python app.py   y abrir  http://127.0.0.1:5000
"""

import os

from flask import Flask, jsonify, render_template, request

from algoritmos.grafo import Grafo
from algoritmos.dijkstra import dijkstra_multifuente, reconstruir_ruta, INFINITO
from algoritmos.bfs import ruta_menos_tramos

CARPETA_DATOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos")

app = Flask(__name__)


# ----------------------------------------------------------------------
# Funciones de apoyo
# ----------------------------------------------------------------------

def edificios_disponibles():
    """Lista los nombres (sin .json) de los archivos de la carpeta datos/."""
    nombres = []
    for archivo in sorted(os.listdir(CARPETA_DATOS)):
        if archivo.endswith(".json"):
            nombres.append(archivo[:-5])
    return nombres


def cargar_edificio(nombre):
    """Carga un edificio por su nombre. Devuelve None si no existe."""
    if nombre not in edificios_disponibles():
        return None
    return Grafo().cargar_desde_json(os.path.join(CARPETA_DATOS, nombre + ".json"))


def distancia_de_ruta(grafo, ruta):
    """Suma los metros de cada tramo de una ruta (se usa para la ruta de BFS)."""
    total = 0
    for i in range(len(ruta) - 1):
        for vecino, distancia in grafo.vecinos(ruta[i]):
            if vecino == ruta[i + 1]:
                total += distancia
                break
    return total


def error(mensaje, codigo=400):
    return jsonify({"error": mensaje}), codigo


# ----------------------------------------------------------------------
# Endpoints
# ----------------------------------------------------------------------

@app.route("/")
def inicio():
    return render_template("index.html")


@app.route("/api/edificios")
def api_edificios():
    return jsonify(edificios_disponibles())


@app.route("/api/edificio/<nombre>")
def api_edificio(nombre):
    grafo = cargar_edificio(nombre)
    if grafo is None:
        return error("El edificio '" + nombre + "' no existe.", 404)

    nodos = [grafo.datos_nodos[n] for n in grafo.nodos()]
    aristas = []
    for origen, destino, distancia in grafo.aristas():
        aristas.append({"origen": origen, "destino": destino, "distancia": distancia})

    return jsonify({"nombre": grafo.nombre, "nodos": nodos, "aristas": aristas})


@app.route("/api/ruta", methods=["POST"])
def api_ruta():
    """
    Body JSON: {edificio, origen, bloqueadas: [[a, b], ...], criterio}
    criterio = "distancia" (Dijkstra) o "tramos" (BFS).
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
    if not isinstance(bloqueadas, list) or any(
        not isinstance(par, list) or len(par) != 2 for par in bloqueadas
    ):
        return error("'bloqueadas' debe ser una lista de pares [a, b].")

    # --- Cálculo ---
    grafo = grafo_original.copia_sin_aristas(bloqueadas)
    salidas = grafo.salidas()

    # Dijkstra multifuente se ejecuta SIEMPRE (una sola vez) porque con él
    # se arma la tabla de salida asignada para todos los ambientes.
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

    # Ruta según el criterio elegido
    if criterio == "distancia":
        if distancia[origen] == INFINITO:
            ruta = None
        else:
            ruta = reconstruir_ruta(previo, origen)
            total = distancia[origen]
    else:
        ruta, _tramos = ruta_menos_tramos(grafo, origen, salidas)
        if ruta is not None:
            total = distancia_de_ruta(grafo, ruta)

    if ruta is None:
        return jsonify({
            "encontrada": False,
            "mensaje": "No existe una salida alcanzable desde "
                       + grafo.nombre_de(origen) + ". Revise las conexiones bloqueadas.",
            "tabla": tabla,
        })

    return jsonify({
        "encontrada": True,
        "criterio": criterio,
        "ruta": ruta,
        "ruta_nombres": [grafo.nombre_de(n) for n in ruta],
        "distancia_total": total,
        "numero_tramos": len(ruta) - 1,
        "salida": ruta[-1],
        "salida_nombre": grafo.nombre_de(ruta[-1]),
        "tiempo_estimado": round(total / grafo.velocidad_caminata, 1),
        "tabla": tabla,
    })


if __name__ == "__main__":
    # Puerto 5000 por defecto. En macOS el 5000 suele estar ocupado por
    # "Receptor AirPlay"; en ese caso:  PUERTO=5050 python app.py
    puerto = int(os.environ.get("PUERTO", 5000))
    app.run(host="127.0.0.1", port=puerto, debug=True)
