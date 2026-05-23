import pandas as pd
import ast
from pathlib import Path
from PIL import Image
def convertir_posicion_anotacion(valor):
    if pd.isna(valor):
        return None

    try:
        return ast.literal_eval(valor)
    except Exception as e:
        print("Error convirtiendo:", valor)
        print("Detalle:", e)
        return None
    
def obtener_diccionario_anotacion(valor):
    if isinstance(valor, dict):
        return valor

    if isinstance(valor, list) and len(valor) > 0 and isinstance(valor[0], dict):
        return valor[0]

    return {}

def generar_bbox_coco(all_points_x, all_points_y, img_width=None, img_height=None, tolerancia=0.20):
    """
    Genera un bounding box en formato COCO:
    [x_min, y_min, width, height]

    A partir de listas de coordenadas x/y de un polígono.

    tolerancia=0.20 significa aumentar el ancho y alto en 20%.
    El aumento se reparte mitad a cada lado.
    """

    if not isinstance(all_points_x, list) or not isinstance(all_points_y, list):
        return None

    if len(all_points_x) == 0 or len(all_points_y) == 0:
        return None

    if len(all_points_x) != len(all_points_y):
        return None

    x_min = min(all_points_x)
    x_max = max(all_points_x)
    y_min = min(all_points_y)
    y_max = max(all_points_y)

    width = x_max - x_min
    height = y_max - y_min

    if width <= 0 or height <= 0:
        return None

    # Expansión del 20% respecto al ancho y alto originales
    extra_w = width * tolerancia
    extra_h = height * tolerancia

    # Repartimos la tolerancia a ambos lados
    x_min = x_min - extra_w / 2
    x_max = x_max + extra_w / 2
    y_min = y_min - extra_h / 2
    y_max = y_max + extra_h / 2

    # Limitar el bbox para que no salga fuera de la imagen
    if img_width is not None:
        x_min = max(0, x_min)
        x_max = min(img_width, x_max)

    if img_height is not None:
        y_min = max(0, y_min)
        y_max = min(img_height, y_max)

    width = x_max - x_min
    height = y_max - y_min

    return [
        round(float(x_min), 2),
        round(float(y_min), 2),
        round(float(width), 2),
        round(float(height), 2)
    ]

from pathlib import Path
from PIL import Image
 

def obtener_dimensiones(nombre_imagen, carpeta_imagenes):
    
    ruta = carpeta_imagenes / nombre_imagen

    if not ruta.exists():
        return None, None

    with Image.open(ruta) as img:
        return img.width, img.height
    
