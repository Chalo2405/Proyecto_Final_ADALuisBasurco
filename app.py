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
