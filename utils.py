import ast
import json
import shutil
import unicodedata
from pathlib import Path
from typing import Any, Optional, Tuple, List, Dict

import pandas as pd
from PIL import Image


# ============================================================
# Categorías
# ============================================================

CATEGORIAS_LESION = {
    "callos": 1,
    "callo hemorragico": 2,
    "eritema": 3,
    "fisura": 4,
    "ulcera": 5,
    "piel sana": 6,
}


def obtener_categorias_coco() -> List[Dict[str, Any]]:
    return [
        {
            "id": category_id,
            "name": name,
            "supercategory": "lesion"
        }
        for name, category_id in CATEGORIAS_LESION.items()
    ]


def normalizar_texto_categoria(texto: Any) -> Optional[str]:
    if texto is None:
        return None

    texto = str(texto).strip().lower()
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    texto = " ".join(texto.split())

    return texto


def convertir_tipo_lesion(valor: Any) -> dict:
    if valor is None:
        return {}

    if isinstance(valor, dict):
        return valor

    if pd.isna(valor):
        return {}

    if not isinstance(valor, str):
        return {}

    valor = valor.strip()

    if not valor:
        return {}

    try:
        return ast.literal_eval(valor)
    except Exception:
        return {}


def extraer_categoria_lesion(valor: Any) -> Optional[str]:
    data = convertir_tipo_lesion(valor)

    lesion = data.get("Lesiones")
    categoria = normalizar_texto_categoria(lesion)

    if categoria is None:
        return None

    aliases = {
        "callo": "callos",
        "callos": "callos",

        "callo hemorragico": "callo hemorragico",
        "callos hemorragicos": "callo hemorragico",

        "eritema": "eritema",
        "fisura": "fisura",

        "ulcera": "ulcera",
        "ulceras": "ulcera",

        "piel sana": "piel sana",
        "sano": "piel sana",
        "sana": "piel sana",
    }

    categoria = aliases.get(categoria, categoria)

    if categoria not in CATEGORIAS_LESION:
        return None

    return categoria


def obtener_category_id(categoria: str) -> Optional[int]:
    return CATEGORIAS_LESION.get(categoria)


# ============================================================
# Conversión de anotaciones
# ============================================================

def convertir_posicion_anotacion(valor: Any) -> Optional[Any]:
    """
    Convierte una anotación almacenada como string en Excel
    a una estructura Python.

    Soporta:
    - dict
    - list[dict]
    - string serializado con ast.literal_eval
    """
    if pd.isna(valor):
        return None

    if isinstance(valor, (dict, list)):
        return valor

    if not isinstance(valor, str):
        return None

    try:
        return ast.literal_eval(valor)
    except Exception:
        return None


def obtener_lista_diccionarios_anotacion(valor: Any) -> List[dict]:
    """
    Extrae una lista de diccionarios de anotación.

    Soporta:
    - dict
    - list[dict]
    """
    if isinstance(valor, dict):
        return [valor]

    if isinstance(valor, list):
        return [x for x in valor if isinstance(x, dict)]

    return []


def normalizar_lista_puntos(puntos: Any) -> Optional[List[float]]:
    if not isinstance(puntos, list):
        return None

    try:
        return [float(p) for p in puntos]
    except Exception:
        return None


def extraer_puntos_poligono(anotacion: dict) -> Optional[Tuple[List[float], List[float]]]:
    """
    Extrae all_points_x y all_points_y desde una anotación tipo VIA.

    Espera algo como:
        {
            "name": "polygon",
            "all_points_x": [...],
            "all_points_y": [...]
        }
    """
    xs = normalizar_lista_puntos(anotacion.get("all_points_x"))
    ys = normalizar_lista_puntos(anotacion.get("all_points_y"))

    if xs is None or ys is None:
        return None

    if len(xs) == 0 or len(ys) == 0:
        return None

    if len(xs) != len(ys):
        return None

    return xs, ys


# ============================================================
# Bounding boxes
# ============================================================

def generar_bbox_coco_desde_puntos(
    xs: List[float],
    ys: List[float],
    img_width: Optional[int] = None,
    img_height: Optional[int] = None,
    tolerancia: float = 0.0
) -> Optional[List[float]]:
    """
    Genera bbox COCO:
        [x_min, y_min, width, height]

    Si tolerancia=0.50, la caja final aumenta 50% en total:
    - 25% hacia la izquierda/derecha
    - 25% hacia arriba/abajo
    """

    if len(xs) == 0 or len(ys) == 0 or len(xs) != len(ys):
        return None

    x_min = min(xs)
    x_max = max(xs)
    y_min = min(ys)
    y_max = max(ys)

    width = x_max - x_min
    height = y_max - y_min

    if width <= 0 or height <= 0:
        return None

    extra_w = width * tolerancia
    extra_h = height * tolerancia

    x_min -= extra_w / 2
    x_max += extra_w / 2
    y_min -= extra_h / 2
    y_max += extra_h / 2

    if img_width is not None:
        x_min = max(0.0, x_min)
        x_max = min(float(img_width), x_max)

    if img_height is not None:
        y_min = max(0.0, y_min)
        y_max = min(float(img_height), y_max)

    width = x_max - x_min
    height = y_max - y_min

    if width <= 0 or height <= 0:
        return None

    return [
        round(float(x_min), 2),
        round(float(y_min), 2),
        round(float(width), 2),
        round(float(height), 2)
    ]


def generar_bbox_coco(
    all_points_x: Any,
    all_points_y: Any,
    img_width: Optional[int] = None,
    img_height: Optional[int] = None,
    tolerancia: float = 0.20
) -> Optional[List[float]]:

    xs = normalizar_lista_puntos(all_points_x)
    ys = normalizar_lista_puntos(all_points_y)

    if xs is None or ys is None:
        return None

    return generar_bbox_coco_desde_puntos(
        xs=xs,
        ys=ys,
        img_width=img_width,
        img_height=img_height,
        tolerancia=tolerancia
    )


def calcular_area_bbox(bbox: List[float]) -> float:
    return round(float(bbox[2] * bbox[3]), 2)


def bbox_coco_a_xyxy(bbox: List[float]) -> Tuple[int, int, int, int]:
    """
    Convierte bbox COCO [x, y, w, h] a coordenadas PIL:
        left, upper, right, lower
    """
    x, y, w, h = bbox

    left = int(round(x))
    upper = int(round(y))
    right = int(round(x + w))
    lower = int(round(y + h))

    return left, upper, right, lower


def desplazar_bbox_a_crop(
    bbox_original: List[float],
    bbox_crop: List[float]
) -> List[float]:
    """
    Convierte una bbox en coordenadas de la imagen original
    a coordenadas relativas al recorte.
    """
    x, y, w, h = bbox_original
    crop_x, crop_y, _, _ = bbox_crop

    return [
        round(float(x - crop_x), 2),
        round(float(y - crop_y), 2),
        round(float(w), 2),
        round(float(h), 2)
    ]


def desplazar_segmentacion_a_crop(
    xs: List[float],
    ys: List[float],
    bbox_crop: List[float]
) -> List[List[float]]:
    """
    Devuelve segmentación COCO:
        [[x1, y1, x2, y2, ...]]

    Coordenadas relativas al crop.
    """
    crop_x, crop_y, _, _ = bbox_crop

    segmentacion = []

    for x, y in zip(xs, ys):
        segmentacion.append(round(float(x - crop_x), 2))
        segmentacion.append(round(float(y - crop_y), 2))

    return [segmentacion]


# ============================================================
# Utilidades de imagen y archivos
# ============================================================

def obtener_dimensiones(
    nombre_imagen: str,
    carpeta_imagenes: Path
) -> Tuple[Optional[int], Optional[int]]:

    ruta = carpeta_imagenes / str(nombre_imagen)

    if not ruta.exists():
        return None, None

    try:
        with Image.open(ruta) as img:
            return img.width, img.height
    except Exception:
        return None, None


def limpiar_nombre_archivo(nombre: str) -> str:
    """
    Limpia nombres para evitar problemas en Windows/Linux.
    """
    nombre = Path(str(nombre)).stem
    nombre = nombre.strip()
    nombre = nombre.replace(" ", "_")

    caracteres_validos = []

    for c in nombre:
        if c.isalnum() or c in ("_", "-", "."):
            caracteres_validos.append(c)

    nombre = "".join(caracteres_validos)

    return nombre if nombre else "imagen"


def crear_directorios_salida(carpeta_salida: Path, limpiar: bool = False) -> Tuple[Path, Path]:
    """
    Crea:
        salida/
            images/
            annotations/
    """
    if limpiar and carpeta_salida.exists():
        shutil.rmtree(carpeta_salida)

    carpeta_images = carpeta_salida / "images"
    carpeta_annotations = carpeta_salida / "annotations"

    carpeta_images.mkdir(parents=True, exist_ok=True)
    carpeta_annotations.mkdir(parents=True, exist_ok=True)

    return carpeta_images, carpeta_annotations


# ============================================================
# Exportación principal
# ============================================================

def exportar_recortes_y_anotaciones_coco(
    df: pd.DataFrame,
    carpeta_imagenes: str | Path,
    carpeta_salida: str | Path,
    columna_imagen: str = "nombre_imagen",
    columna_posicion: str = "posicion_anotacion",
    columna_tipo_lesion: str = "tipo_lesion",
    tolerancia_fondo: float = 0.50,
    limpiar_salida: bool = False,
    guardar_coco_global: bool = True
) -> Dict[str, Any]:
    """
    Genera imágenes recortadas y anotaciones COCO.

    Salida:
        carpeta_salida/
            images/
                imagen_000001.jpg
                imagen_000002.jpg
                ...
            annotations/
                imagen_000001.json
                imagen_000002.json
                ...
                coco_global.json

    Parámetros importantes:
    - tolerancia_fondo=0.50:
        aumenta el bbox del recorte en 50% total.
        La anotación se mantiene con el bbox real de la lesión.

    - columna_imagen:
        columna del Excel/DataFrame que contiene el nombre de la imagen.

    - columna_posicion:
        columna que contiene el polígono con all_points_x/all_points_y.

    - columna_tipo_lesion:
        columna que contiene algo como:
            '{"Lesiones":"Callos","descripcion":""}'
    """

    carpeta_imagenes = Path(carpeta_imagenes)
    carpeta_salida = Path(carpeta_salida)

    carpeta_images, carpeta_annotations = crear_directorios_salida(
        carpeta_salida,
        limpiar=limpiar_salida
    )

    columnas_requeridas = [
        columna_imagen,
        columna_posicion,
        columna_tipo_lesion
    ]

    for columna in columnas_requeridas:
        if columna not in df.columns:
            raise ValueError(
                f"No existe la columna requerida: '{columna}'. "
                f"Columnas disponibles: {list(df.columns)}"
            )

    coco_global = {
        "images": [],
        "annotations": [],
        "categories": obtener_categorias_coco()
    }

    total_procesadas = 0
    total_omitidas = 0
    errores = []

    image_id = 1
    annotation_id = 1

    for idx, fila in df.iterrows():
        nombre_imagen = fila[columna_imagen]
        ruta_imagen = carpeta_imagenes / str(nombre_imagen)

        if not ruta_imagen.exists():
            total_omitidas += 1
            errores.append({
                "fila": int(idx),
                "motivo": "imagen_no_encontrada",
                "imagen": str(nombre_imagen)
            })
            continue

        categoria = extraer_categoria_lesion(fila[columna_tipo_lesion])

        if categoria is None:
            total_omitidas += 1
            errores.append({
                "fila": int(idx),
                "motivo": "categoria_invalida",
                "valor": str(fila[columna_tipo_lesion])
            })
            continue

        category_id = obtener_category_id(categoria)

        posicion = convertir_posicion_anotacion(fila[columna_posicion])
        anotaciones = obtener_lista_diccionarios_anotacion(posicion)

        if not anotaciones:
            total_omitidas += 1
            errores.append({
                "fila": int(idx),
                "motivo": "anotacion_vacia_o_invalida"
            })
            continue

        try:
            with Image.open(ruta_imagen) as img:
                img = img.convert("RGB")
                img_width, img_height = img.size

                for j, anotacion in enumerate(anotaciones):
                    puntos = extraer_puntos_poligono(anotacion)

                    if puntos is None:
                        total_omitidas += 1
                        errores.append({
                            "fila": int(idx),
                            "motivo": "puntos_invalidos"
                        })
                        continue

                    xs, ys = puntos

                    bbox_real = generar_bbox_coco_desde_puntos(
                        xs=xs,
                        ys=ys,
                        img_width=img_width,
                        img_height=img_height,
                        tolerancia=0.0
                    )

                    bbox_crop = generar_bbox_coco_desde_puntos(
                        xs=xs,
                        ys=ys,
                        img_width=img_width,
                        img_height=img_height,
                        tolerancia=tolerancia_fondo
                    )

                    if bbox_real is None or bbox_crop is None:
                        total_omitidas += 1
                        errores.append({
                            "fila": int(idx),
                            "motivo": "bbox_invalida"
                        })
                        continue

                    left, upper, right, lower = bbox_coco_a_xyxy(bbox_crop)

                    crop = img.crop((left, upper, right, lower))

                    nombre_base = limpiar_nombre_archivo(str(nombre_imagen))
                    nombre_crop = f"{nombre_base}_fila{idx}_ann{j}.jpg"
                    nombre_json = f"{nombre_base}_fila{idx}_ann{j}.json"

                    ruta_crop = carpeta_images / nombre_crop
                    ruta_json = carpeta_annotations / nombre_json

                    crop.save(ruta_crop, quality=95)

                    crop_width, crop_height = crop.size

                    bbox_relativa = desplazar_bbox_a_crop(
                        bbox_original=bbox_real,
                        bbox_crop=bbox_crop
                    )

                    segmentacion_relativa = desplazar_segmentacion_a_crop(
                        xs=xs,
                        ys=ys,
                        bbox_crop=bbox_crop
                    )

                    coco_individual = {
                        "images": [
                            {
                                "id": image_id,
                                "file_name": nombre_crop,
                                "width": crop_width,
                                "height": crop_height
                            }
                        ],
                        "annotations": [
                            {
                                "id": annotation_id,
                                "image_id": image_id,
                                "category_id": category_id,
                                "bbox": bbox_relativa,
                                "area": calcular_area_bbox(bbox_relativa),
                                "segmentation": segmentacion_relativa,
                                "iscrowd": 0
                            }
                        ],
                        "categories": obtener_categorias_coco()
                    }

                    with open(ruta_json, "w", encoding="utf-8") as f:
                        json.dump(coco_individual, f, ensure_ascii=False, indent=2)

                    coco_global["images"].append({
                        "id": image_id,
                        "file_name": nombre_crop,
                        "width": crop_width,
                        "height": crop_height
                    })

                    coco_global["annotations"].append({
                        "id": annotation_id,
                        "image_id": image_id,
                        "category_id": category_id,
                        "bbox": bbox_relativa,
                        "area": calcular_area_bbox(bbox_relativa),
                        "segmentation": segmentacion_relativa,
                        "iscrowd": 0
                    })

                    image_id += 1
                    annotation_id += 1
                    total_procesadas += 1

        except Exception as e:
            total_omitidas += 1
            errores.append({
                "fila": int(idx),
                "motivo": "error_abriendo_o_procesando_imagen",
                "error": str(e)
            })

    if guardar_coco_global:
        ruta_coco_global = carpeta_annotations / "coco_global.json"

        with open(ruta_coco_global, "w", encoding="utf-8") as f:
            json.dump(coco_global, f, ensure_ascii=False, indent=2)

    resumen = {
        "total_recortes_generados": total_procesadas,
        "total_omitidas": total_omitidas,
        "carpeta_images": str(carpeta_images),
        "carpeta_annotations": str(carpeta_annotations),
        "errores": errores
    }

    ruta_resumen = carpeta_salida / "resumen_procesamiento.json"

    with open(ruta_resumen, "w", encoding="utf-8") as f:
        json.dump(resumen, f, ensure_ascii=False, indent=2)

    return resumen
