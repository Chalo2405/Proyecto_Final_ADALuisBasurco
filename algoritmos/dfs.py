"""
DFS (búsqueda en profundidad): validación de conectividad.

Responde la pregunta: con los pasillos bloqueados, ¿qué ambientes quedaron
SIN NINGUNA salida? La interfaz lo usa cada vez que se bloquea o desbloquea
una conexión, y marca en el plano los ambientes aislados.
"""


def ambientes_sin_salida(grafo, salidas):
    """
    Devuelve la lista de nodos desde los que NO se puede llegar a ninguna
    salida.

    Estrategia de diseño: recorrido en profundidad ITERATIVO con una pila,
    iniciando desde todas las salidas. Todo nodo que no se visita no tiene
    camino hacia una salida (el grafo es no dirigido).

    Complejidad temporal: O(V + E). Complejidad espacial: O(V).
    """
    visitados = set()
    pila = []

    for salida in salidas:
        if grafo.existe_nodo(salida):
            pila.append(salida)

    while pila:
        nodo = pila.pop()  # se toma el último en entrar (LIFO)
        if nodo in visitados:
            continue
        visitados.add(nodo)
        for vecino, _distancia in grafo.vecinos(nodo):
            if vecino not in visitados:
                pila.append(vecino)

    no_alcanzados = []
    for nodo in grafo.nodos():
        if nodo not in visitados:
            no_alcanzados.append(nodo)
    return no_alcanzados
