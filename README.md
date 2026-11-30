# Evacúa Ya

**Sistema de cálculo de rutas de evacuación en edificios**
Proyecto del curso de Análisis y Diseño de Algoritmos — *primer avance funcional*.

Dado el plano de un edificio (modelado como un grafo no dirigido y ponderado), el sistema
determina para cada ambiente la ruta más corta hacia la salida segura más cercana y la
recalcula cuando un pasillo o una escalera está bloqueado.

| Algoritmo | Uso | Estado en este avance |
|-----------|-----|-----------------------|
| Dijkstra multifuente (Greedy) | Ruta de menor distancia a la salida más cercana | Completo, probado e integrado al frontend |
| BFS | Ruta con menos tramos (criterio alternativo) | Completo e integrado al frontend |
| DFS | Ambientes sin salida alcanzable | Función básica + 1 prueba; **sin integrar al frontend** (semana 15) |

Los algoritmos están implementados desde cero (solo se usan `heapq` y `collections.deque`
de la librería estándar).

## Requisitos

- Python 3.8 o superior
- Flask (única dependencia externa)
- Un navegador web (el frontend no usa internet ni CDN)

## Instalación

```bash
pip install -r requirements.txt
```

(Opcional) usar un entorno virtual:

```bash
python3 -m venv .venv
source .venv/bin/activate      # En Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Ejecución

```bash
python app.py
```

Luego abrir <http://127.0.0.1:5000> en el navegador.

> **Nota para macOS:** el puerto 5000 suele estar ocupado por el «Receptor AirPlay».
> En ese caso se puede usar otro puerto:
>
> ```bash
> PUERTO=5050 python app.py
> ```
>
> y abrir <http://127.0.0.1:5050>.

## Pruebas

Pruebas unitarias (unittest):

```bash
python -m unittest pruebas/test_algoritmos.py -v
```

Pruebas con formato legible (para las capturas del informe):

```bash
python pruebas/ejecutar_pruebas.py
```

## API

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/` | Página principal |
| GET | `/api/edificios` | Lista de edificios disponibles en `datos/` |
| GET | `/api/edificio/<nombre>` | Nodos y aristas del edificio |
| POST | `/api/ruta` | Body: `{edificio, origen, bloqueadas: [[a,b],...], criterio: "distancia"\|"tramos"}` |

## Estructura del proyecto

```
evacua-ya/
├── app.py                      # Servidor Flask y endpoints
├── requirements.txt            # Solo: flask
├── README.md
├── algoritmos/
│   ├── grafo.py                # Clase Grafo (lista de adyacencia)
│   ├── dijkstra.py             # Dijkstra multifuente + reconstrucción de ruta
│   ├── bfs.py                  # Ruta con menos tramos
│   └── dfs.py                  # ambientes_sin_salida() (parcial)
├── datos/
│   ├── ejemplo_propuesta.json  # Grafo pequeño de la propuesta
│   └── edificio_pabellon.json  # Pabellón de 2 pisos (25 nodos)
├── pruebas/
│   ├── test_algoritmos.py      # unittest
│   └── ejecutar_pruebas.py     # Pruebas legibles en consola
├── templates/index.html
├── static/styles.css
├── static/app.js
└── INFORME_AVANCE.md
```

## Formato de los datos

```json
{
  "nombre": "...",
  "velocidad_caminata": 1.2,
  "nodos": [{"id": "A101", "nombre": "Aula 101", "tipo": "aula", "piso": 1, "x": 120, "y": 80}],
  "aristas": [{"origen": "A101", "destino": "PA", "distancia": 5}]
}
```

`tipo` puede ser `aula`, `pasillo`, `escalera`, `hall` o `salida`. Las coordenadas `x`, `y`
solo se usan para dibujar el plano.
