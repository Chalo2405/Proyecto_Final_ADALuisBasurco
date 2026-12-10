"""
Pruebas de los endpoints del servidor Flask (sin abrir el navegador).

Ejecutar desde la carpeta raíz del proyecto:
    python -m unittest pruebas/test_api.py -v
"""

import io
import os
import shutil
import sys
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

import app as servidor

CSV_NODOS = b"id,nombre,tipo,piso,x,y\nA,Aula A,aula,1,0,0\nP,Pasillo,pasillo,1,50,0\nS,Salida,salida,1,100,0\n"
CSV_ARISTAS = b"origen,destino,distancia\nA,P,4\nP,S,6\n"


class PruebasAPI(unittest.TestCase):

    def setUp(self):
        self.cliente = servidor.app.test_client()
        # Los planos subidos en las pruebas van a una carpeta temporal
        self.carpeta_original = servidor.CARPETA_SUBIDOS
        servidor.CARPETA_SUBIDOS = os.path.join(RAIZ, "pruebas", "_subidos_prueba")

    def tearDown(self):
        shutil.rmtree(servidor.CARPETA_SUBIDOS, ignore_errors=True)
        servidor.CARPETA_SUBIDOS = self.carpeta_original

    def ruta(self, **datos):
        return self.cliente.post("/api/ruta", json=datos)

    def test_lista_de_edificios(self):
        ids = [e["id"] for e in self.cliente.get("/api/edificios").get_json()]
        self.assertIn("ejemplo_propuesta", ids)
        self.assertIn("biblioteca_central", ids)  # el edificio en CSV también aparece

    def test_ruta_devuelve_ambos_criterios(self):
        r = self.ruta(edificio="edificio_pabellon", origen="A102", bloqueadas=[], criterio="distancia")
        datos = r.get_json()
        self.assertEqual(datos["distancia_total"], 24)                 # Dijkstra
        self.assertEqual(datos["alternativa"]["numero_tramos"], 3)     # BFS
        self.assertEqual(datos["sin_salida"], [])                      # DFS

    def test_ruta_sin_salida_incluye_dfs(self):
        r = self.ruta(edificio="ejemplo_propuesta", origen="A101", bloqueadas=[["A101", "PA"]],
                      criterio="distancia")
        datos = r.get_json()
        self.assertFalse(datos["encontrada"])
        self.assertEqual([n["id"] for n in datos["sin_salida"]], ["A101"])

    def test_validacion_dfs(self):
        r = self.cliente.post("/api/validacion", json={"edificio": "ejemplo_propuesta",
                                                       "bloqueadas": [["PA", "PB"], ["PA", "E1"]]})
        self.assertEqual(sorted(n["id"] for n in r.get_json()["sin_salida"]), ["A101", "PA"])

    def test_errores_de_entrada(self):
        self.assertEqual(self.ruta(edificio="no_existe", origen="A101").status_code, 404)
        self.assertEqual(self.ruta(edificio="ejemplo_propuesta", origen="X99").status_code, 400)
        self.assertEqual(self.ruta(edificio="ejemplo_propuesta", origen="A101",
                                   criterio="rapido").status_code, 400)
        self.assertEqual(self.ruta(edificio="ejemplo_propuesta", origen="A101",
                                   bloqueadas="PA-PB").status_code, 400)

    def test_cargar_csv_correcto_y_con_error(self):
        correcto = self.cliente.post("/api/cargar_csv", content_type="multipart/form-data", data={
            "nombre": "Taller de prueba",
            "nodos": (io.BytesIO(CSV_NODOS), "nodos.csv"),
            "aristas": (io.BytesIO(CSV_ARISTAS), "aristas.csv"),
        })
        self.assertEqual(correcto.status_code, 200)
        self.assertEqual(correcto.get_json()["id"], "taller_de_prueba")

        r = self.ruta(edificio="taller_de_prueba", origen="A", criterio="distancia")
        self.assertEqual(r.get_json()["distancia_total"], 10)

        negativa = self.cliente.post("/api/cargar_csv", content_type="multipart/form-data", data={
            "nombre": "malo",
            "nodos": (io.BytesIO(CSV_NODOS), "nodos.csv"),
            "aristas": (io.BytesIO(b"origen,destino,distancia\nA,P,-1\n"), "aristas.csv"),
        })
        self.assertEqual(negativa.status_code, 400)
        self.assertIn("negativa", negativa.get_json()["error"])

    def test_experimentos_guardados(self):
        datos = self.cliente.get("/api/experimentos").get_json()
        self.assertGreaterEqual(len(datos["filas"]), 3)  # al menos 3 tamaños de entrada


if __name__ == "__main__":
    unittest.main(verbosity=2)
