"""
BFS (búsqueda en anchura): criterio alternativo "menos tramos".

Ignora las distancias en metros y busca la ruta con el MENOR NÚMERO DE
TRAMOS (aristas) hasta cualquier salida. Sirve para comparar con Dijkstra:
la ruta con menos tramos no siempre es la más corta en metros.
"""

from collections import deque


def ruta_menos_tramos(grafo, origen, salidas):
    """
    Encuentra la ruta con menos tramos desde 'origen' hasta la salida más
    cercana (en número de aristas).

    Estrategia de diseño: recorrido por niveles (BFS multifuente). Todas las
    salidas entran primero a la cola (nivel 0); luego sus vecinos (nivel 1),
    y así sucesivamente. El primer nivel en que aparece un nodo es su
    número mínimo de tramos.

    Complejidad temporal: O(V + E). Complejidad espacial: O(V).

    Devuelve (ruta, numero_tramos). Si no hay salida alcanzable: (None, None).
    """
    tramos = {}    # nodo -> número de tramos hasta la salida más cercana
    previo = {}    # nodo -> siguiente nodo hacia la salida

    cola = deque()
    for salida in salidas:
        if grafo.existe_nodo(salida):
            tramos[salida] = 0
            previo[salida] = None
            cola.append(salida)

    while cola:
        nodo = cola.popleft()
        for vecino, _distancia in grafo.vecinos(nodo):  # se ignora el peso
            if vecino not in tramos:  # primera vez que se visita
                tramos[vecino] = tramos[nodo] + 1
                previo[vecino] = nodo
                cola.append(vecino)

    if origen not in tramos:
        return None, None

    # Reconstrucción igual que en Dijkstra: se sigue 'previo' hasta la salida
    ruta = [origen]
    actual = origen
    while previo[actual] is not None:
        actual = previo[actual]
        ruta.append(actual)

    return ruta, tramos[origen]
