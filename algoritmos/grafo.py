"""
Clase Grafo: representa el plano del edificio como un grafo NO dirigido
y ponderado usando una LISTA DE ADYACENCIA.

    lista_adyacencia = {
        "A101": [("PA", 5)],
        "PA":   [("A101", 5), ("E1", 12), ...],
        ...
    }

Cada vértice es un ambiente (aula, pasillo, escalera, hall o salida) y cada
arista es una conexión física con su distancia en metros (peso).
"""

import json


class Grafo:

    def __init__(self):
        # nodo -> lista de tuplas (vecino, distancia)
        self.lista_adyacencia = {}
        # nodo -> diccionario con sus datos (nombre, tipo, piso, x, y)
        self.datos_nodos = {}
        # Datos generales del edificio
        self.nombre = ""
        self.velocidad_caminata = 1.2  # metros por segundo

    def agregar_nodo(self, id_nodo, datos=None):
        """Agrega un vértice (si no existía) con sus datos descriptivos."""
        if id_nodo not in self.lista_adyacencia:
            self.lista_adyacencia[id_nodo] = []
        if datos is not None:
            self.datos_nodos[id_nodo] = datos

    def agregar_arista(self, origen, destino, distancia):
        """
        Agrega una arista NO dirigida: se guarda en ambos sentidos,
        porque una persona puede caminar por un pasillo en las dos direcciones.
        """
        self.agregar_nodo(origen)
        self.agregar_nodo(destino)
        self.lista_adyacencia[origen].append((destino, distancia))
        self.lista_adyacencia[destino].append((origen, distancia))

    def vecinos(self, nodo):
        """Devuelve la lista de (vecino, distancia) de un nodo."""
        return self.lista_adyacencia.get(nodo, [])

    def nodos(self):
        """Devuelve la lista de todos los vértices."""
        return list(self.lista_adyacencia.keys())

    def existe_nodo(self, nodo):
        return nodo in self.lista_adyacencia

    def salidas(self):
        """Devuelve los nodos cuyo tipo es 'salida'."""
        resultado = []
        for id_nodo, datos in self.datos_nodos.items():
            if datos.get("tipo") == "salida":
                resultado.append(id_nodo)
        return resultado

    def nombre_de(self, nodo):
        """Nombre legible de un nodo (si no tiene, se usa su id)."""
        return self.datos_nodos.get(nodo, {}).get("nombre", nodo)

    def aristas(self):
        """
        Devuelve cada arista UNA sola vez como (origen, destino, distancia).
        Como el grafo es no dirigido, se evita repetir (b, a) si ya está (a, b).
        """
        vistas = set()
        resultado = []
        for origen in self.lista_adyacencia:
            for destino, distancia in self.lista_adyacencia[origen]:
                clave = frozenset([origen, destino])
                if clave not in vistas:
                    vistas.add(clave)
                    resultado.append((origen, destino, distancia))
        return resultado

    def cargar_desde_json(self, ruta):
        """Lee un archivo JSON con el formato del proyecto y llena el grafo."""
        with open(ruta, "r", encoding="utf-8") as archivo:
            datos = json.load(archivo)

        self.nombre = datos.get("nombre", "")
        self.velocidad_caminata = datos.get("velocidad_caminata", 1.2)

        for nodo in datos["nodos"]:
            self.agregar_nodo(nodo["id"], nodo)

        for arista in datos["aristas"]:
            self.agregar_arista(arista["origen"], arista["destino"], arista["distancia"])

        return self

    def copia_sin_aristas(self, bloqueadas):
        """
        Devuelve un grafo NUEVO igual al actual pero sin las aristas bloqueadas.
        'bloqueadas' es una lista de pares [a, b]. Se eliminan en AMBOS
        sentidos (a-b y b-a), porque un pasillo bloqueado no se puede usar
        en ninguna dirección. El grafo original no se modifica.
        """
        # Se guardan los pares como frozenset para que {a, b} == {b, a}
        conjunto_bloqueadas = set()
        for par in bloqueadas:
            conjunto_bloqueadas.add(frozenset(par))

        nuevo = Grafo()
        nuevo.nombre = self.nombre
        nuevo.velocidad_caminata = self.velocidad_caminata

        for id_nodo in self.lista_adyacencia:
            nuevo.agregar_nodo(id_nodo, self.datos_nodos.get(id_nodo))

        for origen, destino, distancia in self.aristas():
            if frozenset([origen, destino]) not in conjunto_bloqueadas:
                nuevo.agregar_arista(origen, destino, distancia)

        return nuevo
