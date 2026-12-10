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

import csv
import json

TIPOS_VALIDOS = ("aula", "pasillo", "escalera", "hall", "salida")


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

    def cargar_desde_csv(self, ruta_nodos, ruta_aristas, nombre="", velocidad_caminata=1.2):
        """
        Carga el edificio desde DOS archivos CSV con encabezado:

            nodos.csv   ->  id,nombre,tipo,piso,x,y
            aristas.csv ->  origen,destino,distancia

        Valida los datos y, si algo está mal, lanza ValueError con un mensaje
        que indica la fila del problema. Las distancias deben ser NO NEGATIVAS:
        es la condición que necesita Dijkstra para que su elección voraz sea
        correcta.
        """
        self.nombre = nombre
        self.velocidad_caminata = velocidad_caminata

        # --- Nodos ---
        with open(ruta_nodos, "r", encoding="utf-8-sig", newline="") as archivo:
            lector = csv.DictReader(archivo)
            faltantes = {"id", "nombre", "tipo", "piso", "x", "y"} - set(lector.fieldnames or [])
            if faltantes:
                raise ValueError("nodos.csv: faltan las columnas " + ", ".join(sorted(faltantes)) + ".")
            # La fila 1 es el encabezado, así que los datos empiezan en la fila 2
            for numero_fila, fila in enumerate(lector, start=2):
                id_nodo = fila["id"].strip()
                tipo = fila["tipo"].strip().lower()
                if id_nodo == "":
                    raise ValueError("nodos.csv, fila " + str(numero_fila) + ": el id está vacío.")
                if id_nodo in self.lista_adyacencia:
                    raise ValueError("nodos.csv, fila " + str(numero_fila) + ": el id '" + id_nodo + "' está repetido.")
                if tipo not in TIPOS_VALIDOS:
                    raise ValueError("nodos.csv, fila " + str(numero_fila) + ": el tipo '" + tipo
                                     + "' no es válido (use: " + ", ".join(TIPOS_VALIDOS) + ").")
                try:
                    piso = int(fila["piso"])
                    x = float(fila["x"])
                    y = float(fila["y"])
                except ValueError:
                    raise ValueError("nodos.csv, fila " + str(numero_fila) + ": piso, x e y deben ser números.")
                self.agregar_nodo(id_nodo, {
                    "id": id_nodo, "nombre": fila["nombre"].strip() or id_nodo,
                    "tipo": tipo, "piso": piso, "x": x, "y": y,
                })

        # --- Aristas ---
        with open(ruta_aristas, "r", encoding="utf-8-sig", newline="") as archivo:
            lector = csv.DictReader(archivo)
            faltantes = {"origen", "destino", "distancia"} - set(lector.fieldnames or [])
            if faltantes:
                raise ValueError("aristas.csv: faltan las columnas " + ", ".join(sorted(faltantes)) + ".")
            for numero_fila, fila in enumerate(lector, start=2):
                origen = fila["origen"].strip()
                destino = fila["destino"].strip()
                for extremo in (origen, destino):
                    if extremo not in self.lista_adyacencia:
                        raise ValueError("aristas.csv, fila " + str(numero_fila) + ": el nodo '"
                                         + extremo + "' no existe en nodos.csv.")
                try:
                    distancia = float(fila["distancia"])
                except ValueError:
                    raise ValueError("aristas.csv, fila " + str(numero_fila) + ": la distancia debe ser un número.")
                if distancia < 0:
                    raise ValueError("aristas.csv, fila " + str(numero_fila)
                                     + ": la distancia no puede ser negativa (Dijkstra exige pesos >= 0).")
                # 12.0 -> 12 para que se muestre limpio en la interfaz
                if distancia == int(distancia):
                    distancia = int(distancia)
                self.agregar_arista(origen, destino, distancia)

        if len(self.salidas()) == 0:
            raise ValueError("nodos.csv: el edificio debe tener al menos un nodo de tipo 'salida'.")

        return self

    def numero_aristas(self):
        """Cantidad de aristas (cada conexión no dirigida se cuenta una vez)."""
        total = 0
        for nodo in self.lista_adyacencia:
            total += len(self.lista_adyacencia[nodo])
        return total // 2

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
