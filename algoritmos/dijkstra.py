"""
Dijkstra multifuente: ALGORITMO PRINCIPAL de Evacúa Ya.

Idea: en lugar de ejecutar Dijkstra una vez por cada ambiente, se ejecuta
UNA sola vez partiendo de TODAS las salidas al mismo tiempo (todas con
distancia 0). Como el grafo es no dirigido, la distancia de una salida a un
ambiente es la misma que la del ambiente a la salida. Así, con una sola
ejecución se obtiene para cada ambiente:
    - la distancia a su salida más cercana,
    - cuál es esa salida,
    - y la ruta (siguiendo los predecesores).
"""

import heapq

INFINITO = float("inf")


def dijkstra_multifuente(grafo, salidas):
    """
    Calcula la distancia mínima de cada nodo a la salida más cercana.

    Estrategia de diseño: GREEDY (voraz). En cada iteración se elige el nodo
    no procesado con la menor distancia conocida; esa distancia ya es
    definitiva porque todos los pesos son no negativos.

    Complejidad temporal: O((V + E) log V), con V = número de nodos y
    E = número de aristas (cada inserción/extracción del heap cuesta log V).
    Complejidad espacial: O(V + E).

    Parámetros:
        grafo   -> objeto Grafo
        salidas -> lista de ids de los nodos que son salidas

    Devuelve una tupla (distancia, previo, salida_asignada):
        distancia[n]       -> metros desde n hasta su salida más cercana
        previo[n]          -> siguiente nodo en el camino de n hacia la salida
        salida_asignada[n] -> id de la salida más cercana a n
    """
    # 1. Inicialización: todos los nodos con distancia infinita
    distancia = {}
    previo = {}
    salida_asignada = {}
    for nodo in grafo.nodos():
        distancia[nodo] = INFINITO
        previo[nodo] = None
        salida_asignada[nodo] = None

    # 2. Todas las salidas empiezan con distancia 0 (MULTIFUENTE)
    cola = []  # cola de prioridad (min-heap) con tuplas (distancia, nodo)
    for salida in salidas:
        if grafo.existe_nodo(salida):
            distancia[salida] = 0
            salida_asignada[salida] = salida
            heapq.heappush(cola, (0, salida))

    procesados = set()

    # 3. Bucle principal
    while cola:
        # Elección voraz: el nodo con menor distancia conocida
        dist_actual, nodo = heapq.heappop(cola)

        # Eliminación perezosa: si el nodo ya fue procesado, esta entrada
        # del heap es obsoleta (se insertó antes con una distancia mayor).
        if nodo in procesados:
            continue
        procesados.add(nodo)

        # 4. Relajación de las aristas del nodo extraído
        for vecino, peso in grafo.vecinos(nodo):
            nueva_distancia = dist_actual + peso
            if nueva_distancia < distancia[vecino]:
                distancia[vecino] = nueva_distancia
                previo[vecino] = nodo  # desde 'vecino' se avanza hacia 'nodo'
                salida_asignada[vecino] = salida_asignada[nodo]
                heapq.heappush(cola, (nueva_distancia, vecino))

    return distancia, previo, salida_asignada


def reconstruir_ruta(previo, origen):
    """
    Reconstruye la ruta de evacuación desde 'origen' hasta su salida.

    Como Dijkstra se ejecutó DESDE las salidas, previo[n] apunta al nodo que
    está un paso más cerca de la salida. Por eso basta con seguir 'previo'
    desde el origen y la lista ya queda en el orden de evacuación:
        origen -> ... -> salida
    (no hace falta invertirla, como en el Dijkstra clásico).

    Complejidad temporal: O(V) en el peor caso (ruta que pasa por todos).
    """
    ruta = [origen]
    actual = origen
    while previo[actual] is not None:
        actual = previo[actual]
        ruta.append(actual)
    return ruta


def calcular_ruta_evacuacion(grafo, origen, salidas):
    """
    Función de apoyo que junta los dos pasos anteriores para un origen.

    Devuelve un diccionario con: ruta, distancia, salida y mensaje.
    Casos borde:
        - El origen ya es una salida -> ruta de un solo nodo, 0 m.
        - No hay salida alcanzable   -> ruta None y un mensaje claro.
    """
    distancia, previo, salida_asignada = dijkstra_multifuente(grafo, salidas)

    if distancia[origen] == INFINITO:
        return {
            "ruta": None,
            "distancia": None,
            "salida": None,
            "mensaje": "No existe una salida alcanzable desde " + grafo.nombre_de(origen) + ".",
        }

    return {
        "ruta": reconstruir_ruta(previo, origen),
        "distancia": distancia[origen],
        "salida": salida_asignada[origen],
        "mensaje": "Ruta encontrada.",
    }


# ----------------------------------------------------------------------
# ALTERNATIVA DE COMPARACIÓN: Dijkstra clásico ejecutado por cada ambiente
# ----------------------------------------------------------------------

def dijkstra_un_origen(grafo, origen, salidas):
    """
    Dijkstra CLÁSICO desde un solo ambiente: busca la salida más cercana a
    'origen'. Se detiene apenas extrae del heap una salida, porque por la
    elección voraz esa es la salida más cercana (parada temprana).

    Estrategia de diseño: Greedy (igual que el multifuente).

    Complejidad temporal:
        - Peor caso:  O((V + E) log V), cuando la salida está "al otro lado"
          del edificio y hay que explorar casi todo el grafo.
        - Mejor caso: O(1), cuando el origen ya es una salida.

    Devuelve (distancia, salida). Si no hay salida alcanzable: (INFINITO, None).
    """
    conjunto_salidas = set(salidas)
    distancia = {origen: 0}
    cola = [(0, origen)]
    procesados = set()

    while cola:
        dist_actual, nodo = heapq.heappop(cola)
        if nodo in procesados:
            continue  # entrada obsoleta del heap
        procesados.add(nodo)

        if nodo in conjunto_salidas:
            return dist_actual, nodo  # parada temprana: primera salida extraída

        for vecino, peso in grafo.vecinos(nodo):
            nueva_distancia = dist_actual + peso
            if nueva_distancia < distancia.get(vecino, INFINITO):
                distancia[vecino] = nueva_distancia
                heapq.heappush(cola, (nueva_distancia, vecino))

    return INFINITO, None


def dijkstra_por_ambiente(grafo, salidas):
    """
    Resuelve el MISMO problema que dijkstra_multifuente, pero de la forma
    directa: ejecutando dijkstra_un_origen una vez por cada nodo.

    Complejidad temporal: O(V · (V + E) log V) en el peor caso,
    porque repite V veces un Dijkstra completo. Se usa solo para comparar
    tiempos en el análisis experimental.

    Devuelve (distancia, salida_asignada), igual que el multifuente.
    """
    distancia = {}
    salida_asignada = {}
    for nodo in grafo.nodos():
        distancia[nodo], salida_asignada[nodo] = dijkstra_un_origen(grafo, nodo, salidas)
    return distancia, salida_asignada
