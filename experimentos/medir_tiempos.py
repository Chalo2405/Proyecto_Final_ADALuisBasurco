"""
Análisis experimental: mide los tiempos REALES de ejecución de los algoritmos
con edificios de distintos tamaños y compara con la complejidad teórica.

Ejecutar desde la carpeta raíz del proyecto:
    python experimentos/medir_tiempos.py

Genera:
    experimentos/resultados/tiempos.json
    experimentos/resultados/tiempos.csv

Qué se compara:
    1. Dijkstra multifuente   (1 sola ejecución)         O((V+E) log V)
    2. Dijkstra por ambiente  (1 ejecución por nodo)     O(V·(V+E) log V)
    3. BFS multifuente        (menos tramos)             O(V+E)
    4. DFS iterativo          (ambientes sin salida)     O(V+E)

Además de los milisegundos, se calcula una "constante" dividiendo el tiempo
entre la fórmula teórica. Si esa constante se mantiene parecida al crecer
el tamaño, el comportamiento experimental coincide con la teoría.
"""

import csv
import json
import math
import os
import statistics
import sys
import time

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from algoritmos.bfs import ruta_menos_tramos
from algoritmos.dfs import ambientes_sin_salida
from algoritmos.dijkstra import dijkstra_multifuente, dijkstra_por_ambiente
from experimentos.generador import generar_por_tamano

CARPETA_RESULTADOS = os.path.join(RAIZ, "experimentos", "resultados")

TAMANOS = [100, 500, 1000, 2000, 5000, 10000, 20000]
LIMITE_POR_AMBIENTE = 5000   # por encima de esto tarda demasiado (crece ~V²)
REPETICIONES = 5             # se toma la MEDIANA para reducir el ruido


def medir(funcion, repeticiones):
    """Ejecuta funcion() varias veces y devuelve la mediana en milisegundos."""
    tiempos = []
    for _ in range(repeticiones):
        inicio = time.perf_counter()
        funcion()
        tiempos.append((time.perf_counter() - inicio) * 1000)
    return statistics.median(tiempos)


def ejecutar_experimentos(tamanos=TAMANOS, limite_por_ambiente=LIMITE_POR_AMBIENTE,
                          repeticiones=REPETICIONES, mostrar=True):
    """Corre todas las mediciones y devuelve una lista de diccionarios (una fila por tamaño)."""
    filas = []
    for tamano in tamanos:
        grafo = generar_por_tamano(tamano)
        salidas = grafo.salidas()
        v = len(grafo.nodos())
        e = grafo.numero_aristas()
        log_v = math.log2(v)
        # Origen para BFS: el último nodo (piso más alto, lejos de las salidas)
        origen_lejano = grafo.nodos()[-len(salidas) - 1]

        t_multi = medir(lambda: dijkstra_multifuente(grafo, salidas), repeticiones)
        t_bfs = medir(lambda: ruta_menos_tramos(grafo, origen_lejano, salidas), repeticiones)
        t_dfs = medir(lambda: ambientes_sin_salida(grafo, salidas), repeticiones)

        fila = {
            "tamano": tamano, "V": v, "E": e,
            "multifuente_ms": round(t_multi, 3),
            "bfs_ms": round(t_bfs, 3),
            "dfs_ms": round(t_dfs, 3),
            # Constantes = tiempo / fórmula teórica (en nanosegundos)
            "c_multifuente_ns": round(t_multi * 1e6 / ((v + e) * log_v), 2),
            "c_bfs_ns": round(t_bfs * 1e6 / (v + e), 2),
            "c_dfs_ns": round(t_dfs * 1e6 / (v + e), 2),
            "por_ambiente_ms": None, "c_por_ambiente_ns": None,
            "aceleracion": None, "resultados_coinciden": None,
        }

        if v <= limite_por_ambiente:
            # Por ser lento, se mide con menos repeticiones
            t_por = medir(lambda: dijkstra_por_ambiente(grafo, salidas), max(1, repeticiones // 2))
            fila["por_ambiente_ms"] = round(t_por, 3)
            fila["c_por_ambiente_ns"] = round(t_por * 1e6 / (v * (v + e) * log_v), 3)
            fila["aceleracion"] = round(t_por / t_multi, 1)
            # Comprobación de correctitud: ambas versiones deben dar las mismas distancias
            dist_multi = dijkstra_multifuente(grafo, salidas)[0]
            dist_por = dijkstra_por_ambiente(grafo, salidas)[0]
            fila["resultados_coinciden"] = (dist_multi == dist_por)

        filas.append(fila)
        if mostrar:
            imprimir_fila(fila)
    return filas


def formato(valor, ancho):
    texto = "—" if valor is None else str(valor)
    return texto.rjust(ancho)


def imprimir_encabezado():
    print("=" * 96)
    print("ANÁLISIS EXPERIMENTAL - tiempos en milisegundos (mediana de varias ejecuciones)")
    print("=" * 96)
    print(formato("V", 7) + formato("E", 7) + formato("Multifuente", 13) + formato("Por ambiente", 14)
          + formato("Aceleración", 13) + formato("BFS", 10) + formato("DFS", 10) + formato("¿Iguales?", 11))
    print("-" * 96)


def imprimir_fila(f):
    iguales = None if f["resultados_coinciden"] is None else ("sí" if f["resultados_coinciden"] else "NO")
    aceleracion = None if f["aceleracion"] is None else str(f["aceleracion"]) + "x"
    print(formato(f["V"], 7) + formato(f["E"], 7) + formato(f["multifuente_ms"], 13)
          + formato(f["por_ambiente_ms"], 14) + formato(aceleracion, 13)
          + formato(f["bfs_ms"], 10) + formato(f["dfs_ms"], 10) + formato(iguales, 11))


def imprimir_constantes(filas):
    print()
    print("Constantes (tiempo / fórmula teórica, en ns). Si se mantienen estables, la teoría se cumple:")
    print(formato("V", 7) + formato("Multi/(V+E)logV", 18) + formato("PorAmb/V(V+E)logV", 20)
          + formato("BFS/(V+E)", 12) + formato("DFS/(V+E)", 12))
    for f in filas:
        print(formato(f["V"], 7) + formato(f["c_multifuente_ns"], 18) + formato(f["c_por_ambiente_ns"], 20)
              + formato(f["c_bfs_ns"], 12) + formato(f["c_dfs_ns"], 12))


def guardar(filas):
    os.makedirs(CARPETA_RESULTADOS, exist_ok=True)
    with open(os.path.join(CARPETA_RESULTADOS, "tiempos.json"), "w", encoding="utf-8") as archivo:
        json.dump(filas, archivo, indent=2, ensure_ascii=False)
    with open(os.path.join(CARPETA_RESULTADOS, "tiempos.csv"), "w", encoding="utf-8", newline="") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=list(filas[0].keys()))
        escritor.writeheader()
        escritor.writerows(filas)


if __name__ == "__main__":
    imprimir_encabezado()
    resultados = ejecutar_experimentos()
    imprimir_constantes(resultados)
    guardar(resultados)
    print()
    print("Resultados guardados en experimentos/resultados/ (tiempos.json y tiempos.csv)")
