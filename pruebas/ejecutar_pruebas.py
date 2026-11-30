"""
Muestra las pruebas en consola con un formato legible (para capturas del
informe): título, datos de entrada, esperado, obtenido y veredicto.

Ejecutar desde la carpeta raíz del proyecto:
    python pruebas/ejecutar_pruebas.py
"""

import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from algoritmos.grafo import Grafo
from algoritmos.dijkstra import calcular_ruta_evacuacion
from algoritmos.bfs import ruta_menos_tramos
from algoritmos.dfs import ambientes_sin_salida

RUTA_EJEMPLO = os.path.join(RAIZ, "datos", "ejemplo_propuesta.json")
RUTA_PABELLON = os.path.join(RAIZ, "datos", "edificio_pabellon.json")

LINEA = "=" * 64


def nombres(grafo, ruta):
    """Convierte una lista de ids en 'Nombre 1 → Nombre 2 → ...'."""
    if ruta is None:
        return "(sin ruta)"
    return " → ".join(grafo.nombre_de(n) for n in ruta)


def mostrar(numero, titulo, entrada, esperado, obtenido, correcto):
    print(LINEA)
    print("PRUEBA " + str(numero) + ": " + titulo)
    print(LINEA)
    print("Datos de entrada:")
    for linea in entrada:
        print("   • " + linea)
    print("Resultado esperado:")
    for linea in esperado:
        print("   • " + linea)
    print("Resultado obtenido:")
    for linea in obtenido:
        print("   • " + linea)
    print(">> ✔ CORRECTO" if correcto else ">> ✘ INCORRECTO")
    print()
    return correcto


def prueba_1():
    g = Grafo().cargar_desde_json(RUTA_EJEMPLO)
    r = calcular_ruta_evacuacion(g, "A101", g.salidas())
    return mostrar(
        1, "Dijkstra multifuente - ejemplo de la propuesta",
        ["Archivo: ejemplo_propuesta.json", "Origen: Aula 101", "Bloqueos: ninguno"],
        ["Salida: Salida de emergencia", "Distancia: 31 m",
         "Ruta: Aula 101 → Pasillo A → Pasillo B → Salida de emergencia"],
        ["Salida: " + g.nombre_de(r["salida"]), "Distancia: " + str(r["distancia"]) + " m",
         "Ruta: " + nombres(g, r["ruta"])],
        r["salida"] == "SE" and r["distancia"] == 31 and r["ruta"] == ["A101", "PA", "PB", "SE"],
    )


def prueba_2():
    g = Grafo().cargar_desde_json(RUTA_EJEMPLO).copia_sin_aristas([["PA", "PB"]])
    r = calcular_ruta_evacuacion(g, "A101", g.salidas())
    return mostrar(
        2, "Dijkstra multifuente - recálculo con pasillo bloqueado",
        ["Archivo: ejemplo_propuesta.json", "Origen: Aula 101",
         "Bloqueos: Pasillo A – Pasillo B"],
        ["Salida: Salida principal", "Distancia: 35 m",
         "Ruta: Aula 101 → Pasillo A → Escalera 1 → Hall → Salida principal"],
        ["Salida: " + g.nombre_de(r["salida"]), "Distancia: " + str(r["distancia"]) + " m",
         "Ruta: " + nombres(g, r["ruta"])],
        r["salida"] == "SP" and r["distancia"] == 35
        and r["ruta"] == ["A101", "PA", "E1", "HALL", "SP"],
    )


def prueba_3():
    g = Grafo().cargar_desde_json(RUTA_EJEMPLO)
    r = calcular_ruta_evacuacion(g, "SP", g.salidas())
    return mostrar(
        3, "Caso borde - el origen ya es una salida",
        ["Archivo: ejemplo_propuesta.json", "Origen: Salida principal", "Bloqueos: ninguno"],
        ["Distancia: 0 m", "Ruta: Salida principal"],
        ["Distancia: " + str(r["distancia"]) + " m", "Ruta: " + nombres(g, r["ruta"])],
        r["distancia"] == 0 and r["ruta"] == ["SP"],
    )


def prueba_4():
    g = Grafo().cargar_desde_json(RUTA_EJEMPLO).copia_sin_aristas([["A101", "PA"]])
    r = calcular_ruta_evacuacion(g, "A101", g.salidas())
    sin_salida = ambientes_sin_salida(g, g.salidas())
    return mostrar(
        4, "Caso borde - ambiente aislado (Dijkstra + DFS)",
        ["Archivo: ejemplo_propuesta.json", "Origen: Aula 101",
         "Bloqueos: Aula 101 – Pasillo A (su única conexión)"],
        ["Dijkstra: sin salida disponible", "DFS ambientes_sin_salida(): ['Aula 101']"],
        ["Dijkstra: " + r["mensaje"],
         "DFS ambientes_sin_salida(): " + str([g.nombre_de(n) for n in sin_salida])],
        r["ruta"] is None and sin_salida == ["A101"],
    )


def prueba_5():
    g = Grafo().cargar_desde_json(RUTA_PABELLON)
    r = calcular_ruta_evacuacion(g, "A202", g.salidas())
    return mostrar(
        5, "Dijkstra multifuente - pabellón de 2 pisos (cálculo a mano)",
        ["Archivo: edificio_pabellon.json", "Origen: Aula 202 (piso 2)", "Bloqueos: ninguno",
         "A mano: a SO = 4+18+14+6+10 = 52 m | a SE = 70 m | a SP = 80 m"],
        ["Salida: Salida de emergencia oeste", "Distancia: 52 m",
         "Ruta: Aula 202 → Pasillo 2B → Pasillo 2A → Escalera 1 (oeste) → "
         "Pasillo 1A → Salida de emergencia oeste"],
        ["Salida: " + g.nombre_de(r["salida"]), "Distancia: " + str(r["distancia"]) + " m",
         "Ruta: " + nombres(g, r["ruta"])],
        r["salida"] == "SO" and r["distancia"] == 52,
    )


def prueba_6():
    g = Grafo().cargar_desde_json(RUTA_PABELLON)
    d = calcular_ruta_evacuacion(g, "A102", g.salidas())
    ruta_bfs, tramos = ruta_menos_tramos(g, "A102", g.salidas())
    return mostrar(
        6, "BFS (menos tramos) vs Dijkstra (menor distancia)",
        ["Archivo: edificio_pabellon.json", "Origen: Aula 102", "Bloqueos: ninguno"],
        ["Dijkstra: Aula 102 → Pasillo 1B → Hall principal → Pasillo de ingreso → "
         "Salida principal (24 m, 4 tramos)",
         "BFS: Aula 102 → Pasillo 1B → Pasillo 1A → Salida de emergencia oeste (3 tramos)",
         "Las dos rutas son distintas"],
        ["Dijkstra: " + nombres(g, d["ruta"]) + " (" + str(d["distancia"]) + " m, "
         + str(len(d["ruta"]) - 1) + " tramos)",
         "BFS: " + nombres(g, ruta_bfs) + " (" + str(tramos) + " tramos)"],
        d["distancia"] == 24 and tramos == 3 and ruta_bfs != d["ruta"],
    )


if __name__ == "__main__":
    print()
    print("EVACÚA YA - PRUEBAS DE FUNCIONAMIENTO (primer avance)")
    print()
    resultados = [prueba_1(), prueba_2(), prueba_3(), prueba_4(), prueba_5(), prueba_6()]
    print(LINEA)
    print("RESUMEN: " + str(sum(resultados)) + " de " + str(len(resultados))
          + " pruebas correctas")
    print(LINEA)
