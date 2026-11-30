"""
Pruebas unitarias de los algoritmos de Evacúa Ya (unittest).

Ejecutar desde la carpeta raíz del proyecto:
    python -m unittest pruebas/test_algoritmos.py -v
"""

import os
import sys
import unittest

# Permite importar el paquete 'algoritmos' desde la carpeta raíz
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from algoritmos.grafo import Grafo
from algoritmos.dijkstra import calcular_ruta_evacuacion
from algoritmos.bfs import ruta_menos_tramos
from algoritmos.dfs import ambientes_sin_salida

RUTA_EJEMPLO = os.path.join(RAIZ, "datos", "ejemplo_propuesta.json")
RUTA_PABELLON = os.path.join(RAIZ, "datos", "edificio_pabellon.json")


def cargar(ruta):
    return Grafo().cargar_desde_json(ruta)


class PruebasDijkstra(unittest.TestCase):

    def test_1_ejemplo_sin_bloqueos(self):
        """PRUEBA 1: Aula 101 sin bloqueos -> Salida de emergencia, 31 m."""
        grafo = cargar(RUTA_EJEMPLO)
        resultado = calcular_ruta_evacuacion(grafo, "A101", grafo.salidas())
        self.assertEqual(resultado["salida"], "SE")
        self.assertEqual(resultado["distancia"], 31)
        self.assertEqual(resultado["ruta"], ["A101", "PA", "PB", "SE"])

    def test_2_ejemplo_con_bloqueo(self):
        """PRUEBA 2: Pasillo A - Pasillo B bloqueado -> Salida principal, 35 m."""
        grafo = cargar(RUTA_EJEMPLO).copia_sin_aristas([["PA", "PB"]])
        resultado = calcular_ruta_evacuacion(grafo, "A101", grafo.salidas())
        self.assertEqual(resultado["salida"], "SP")
        self.assertEqual(resultado["distancia"], 35)
        self.assertEqual(resultado["ruta"], ["A101", "PA", "E1", "HALL", "SP"])

    def test_2b_bloqueo_en_sentido_inverso(self):
        """El bloqueo funciona igual si se escribe [PB, PA] en vez de [PA, PB]."""
        grafo = cargar(RUTA_EJEMPLO).copia_sin_aristas([["PB", "PA"]])
        resultado = calcular_ruta_evacuacion(grafo, "A101", grafo.salidas())
        self.assertEqual(resultado["distancia"], 35)

    def test_3_origen_es_salida(self):
        """PRUEBA 3: si el origen ya es una salida, la distancia es 0 m."""
        grafo = cargar(RUTA_EJEMPLO)
        resultado = calcular_ruta_evacuacion(grafo, "SP", grafo.salidas())
        self.assertEqual(resultado["distancia"], 0)
        self.assertEqual(resultado["ruta"], ["SP"])
        self.assertEqual(resultado["salida"], "SP")

    def test_4_ambiente_aislado(self):
        """PRUEBA 4: se bloquean todas las conexiones del Aula 101."""
        grafo = cargar(RUTA_EJEMPLO).copia_sin_aristas([["A101", "PA"]])
        resultado = calcular_ruta_evacuacion(grafo, "A101", grafo.salidas())
        # Dijkstra: no hay salida disponible
        self.assertIsNone(resultado["ruta"])
        self.assertIsNone(resultado["distancia"])
        self.assertIn("No existe una salida alcanzable", resultado["mensaje"])
        # DFS: el Aula 101 aparece como ambiente sin salida
        self.assertEqual(ambientes_sin_salida(grafo, grafo.salidas()), ["A101"])

    def test_5_pabellon_calculo_a_mano(self):
        """
        PRUEBA 5 (edificio_pabellon.json): origen Aula 202 (piso 2).

        Cálculo a mano de las tres alternativas (una por salida):
          a) Hacia Salida de emergencia oeste (SO):
             A202 -> P2B (4) -> P2A (18) -> E1 (14) -> P1A (6) -> SO (10)
             = 4 + 18 + 14 + 6 + 10 = 52 m
          b) Hacia Salida de emergencia este (SE):
             A202 -> P2B (4) -> P2C (18) -> P2D (18) -> E2 (14) -> P1D (6) -> SE (10)
             = 4 + 18 + 18 + 14 + 6 + 10 = 70 m
          c) Hacia Salida principal (SP), bajando por la Escalera 1:
             A202 -> P2B (4) -> P2A (18) -> E1 (14) -> P1A (6) -> P1B (18)
                  -> HALL (12) -> PI (4) -> SP (4)
             = 4 + 18 + 14 + 6 + 18 + 12 + 4 + 4 = 80 m
        Mínimo = 52 m -> Salida de emergencia oeste.
        """
        grafo = cargar(RUTA_PABELLON)
        resultado = calcular_ruta_evacuacion(grafo, "A202", grafo.salidas())
        self.assertEqual(resultado["salida"], "SO")
        self.assertEqual(resultado["distancia"], 52)
        self.assertEqual(resultado["ruta"], ["A202", "P2B", "P2A", "E1", "P1A", "SO"])


class PruebasBFS(unittest.TestCase):

    def test_6_bfs_distinto_de_dijkstra(self):
        """
        PRUEBA 6 (edificio_pabellon.json): origen Aula 102.
          - Dijkstra (menor distancia):
              A102 -> P1B (4) -> HALL (12) -> PI (4) -> SP (4) = 24 m, 4 tramos
          - BFS (menos tramos):
              A102 -> P1B (4) -> P1A (18) -> SO (10) = 32 m, 3 tramos
        La ruta con menos tramos NO es la más corta en metros.
        """
        grafo = cargar(RUTA_PABELLON)
        salidas = grafo.salidas()

        dijkstra = calcular_ruta_evacuacion(grafo, "A102", salidas)
        self.assertEqual(dijkstra["ruta"], ["A102", "P1B", "HALL", "PI", "SP"])
        self.assertEqual(dijkstra["distancia"], 24)

        ruta_bfs, tramos = ruta_menos_tramos(grafo, "A102", salidas)
        self.assertEqual(ruta_bfs, ["A102", "P1B", "P1A", "SO"])
        self.assertEqual(tramos, 3)
        self.assertNotEqual(ruta_bfs, dijkstra["ruta"])

    def test_bfs_sin_salida(self):
        """BFS devuelve (None, None) si el ambiente está aislado."""
        grafo = cargar(RUTA_EJEMPLO).copia_sin_aristas([["A101", "PA"]])
        self.assertEqual(ruta_menos_tramos(grafo, "A101", grafo.salidas()), (None, None))


class PruebasDFS(unittest.TestCase):

    def test_dfs_todos_con_salida(self):
        """En el pabellón completo, todos los ambientes tienen salida."""
        grafo = cargar(RUTA_PABELLON)
        self.assertEqual(ambientes_sin_salida(grafo, grafo.salidas()), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
