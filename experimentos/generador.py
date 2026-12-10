"""
Generador de edificios sintéticos para el análisis experimental.

Construye un edificio "realista" de cualquier tamaño:
    - Cada piso tiene un pasillo largo formado por varios tramos.
    - De cada tramo de pasillo salen dos aulas (una a cada lado).
    - Hay escaleras en ambos extremos del pasillo y cada 8 tramos,
      que conectan cada piso con el siguiente.
    - Las salidas están en el piso 1 (en los extremos y en el centro).

Las distancias son aleatorias pero REPRODUCIBLES (se usa una semilla fija),
para que los experimentos den siempre el mismo edificio.
"""

import os
import random
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from algoritmos.grafo import Grafo

CADA_CUANTOS_TRAMOS_HAY_ESCALERA = 8


def generar_edificio(num_pisos, tramos_por_piso, semilla=2026):
    """Devuelve un Grafo con num_pisos pisos y tramos_por_piso tramos de pasillo por piso."""
    aleatorio = random.Random(semilla)
    grafo = Grafo()
    grafo.nombre = "Edificio sintético (" + str(num_pisos) + " pisos)"

    def nodo(id_nodo, tipo, piso, x, y):
        grafo.agregar_nodo(id_nodo, {"id": id_nodo, "nombre": id_nodo, "tipo": tipo,
                                     "piso": piso, "x": x, "y": y})

    for piso in range(1, num_pisos + 1):
        for t in range(tramos_por_piso):
            pasillo = "P" + str(piso) + "_" + str(t)
            nodo(pasillo, "pasillo", piso, t * 40, piso * 100)

            # Dos aulas por tramo de pasillo
            for lado in ("a", "b"):
                aula = "A" + str(piso) + "_" + str(t) + lado
                nodo(aula, "aula", piso, t * 40, piso * 100 + (-30 if lado == "a" else 30))
                grafo.agregar_arista(aula, pasillo, aleatorio.randint(3, 8))

            # Tramo de pasillo con el anterior
            if t > 0:
                grafo.agregar_arista("P" + str(piso) + "_" + str(t - 1), pasillo,
                                     aleatorio.randint(8, 20))

            # Escaleras: en los extremos y cada cierto número de tramos
            es_extremo = (t == 0 or t == tramos_por_piso - 1)
            if es_extremo or t % CADA_CUANTOS_TRAMOS_HAY_ESCALERA == 0:
                escalera = "E" + str(piso) + "_" + str(t)
                nodo(escalera, "escalera", piso, t * 40, piso * 100 + 15)
                grafo.agregar_arista(escalera, pasillo, aleatorio.randint(3, 6))
                if piso > 1:
                    grafo.agregar_arista("E" + str(piso - 1) + "_" + str(t), escalera,
                                         aleatorio.randint(12, 18))

    # Salidas en el piso 1: ambos extremos y el centro del pasillo
    posiciones = sorted(set([0, tramos_por_piso // 2, tramos_por_piso - 1]))
    for numero, t in enumerate(posiciones, start=1):
        salida = "S" + str(numero)
        nodo(salida, "salida", 1, t * 40, 60)
        grafo.agregar_arista(salida, "P1_" + str(t), aleatorio.randint(5, 12))

    return grafo


def generar_por_tamano(nodos_aproximados, semilla=2026):
    """
    Genera un edificio con aproximadamente 'nodos_aproximados' vértices.
    Cada tramo aporta ~3 nodos (1 pasillo + 2 aulas), así que se reparte
    el tamaño entre pisos y tramos.
    """
    num_pisos = max(2, min(15, nodos_aproximados // 300 + 2))
    tramos = max(2, round(nodos_aproximados / (num_pisos * 3.3)))
    return generar_edificio(num_pisos, tramos, semilla)


if __name__ == "__main__":
    for tamano in (100, 1000, 10000):
        g = generar_por_tamano(tamano)
        print(tamano, "->", len(g.nodos()), "nodos,", g.numero_aristas(), "aristas,",
              len(g.salidas()), "salidas")
