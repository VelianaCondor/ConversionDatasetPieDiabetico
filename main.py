import pandas as pd
import utils  
# Ruta del archivo
archivo = "prueba.xlsx"

# Leer la primera hoja del Excel
df = pd.read_excel(archivo, engine="openpyxl")

df["posicion_anotacion_convertida"] = df["posicion_anotacion"].apply(
    utils.convertir_posicion_anotacion
)

df["tipo_anotacion"] = df["posicion_anotacion_convertida"].apply(
    lambda x: utils.obtener_diccionario_anotacion(x).get("name")
)

df["all_points_x"] = df["posicion_anotacion_convertida"].apply(
    lambda x: utils.obtener_diccionario_anotacion(x).get("all_points_x")
)

df["all_points_y"] = df["posicion_anotacion_convertida"].apply(
    lambda x: utils.obtener_diccionario_anotacion(x).get("all_points_y")
)

from pathlib import Path

carpeta_imagenes = Path("imagenes")
df[["width", "height"]] = df["Nombre"].apply(
    lambda nombre: pd.Series(utils.obtener_dimensiones(nombre, carpeta_imagenes))
)

df["bbox_coco"] = df.apply(
    lambda row: utils.generar_bbox_coco(
        row["all_points_x"],
        row["all_points_y"],
        tolerancia=0.20, 
        img_width=row["width"],
        img_height=row["height"]
    ),
    axis=1
)

print(df[["all_points_x", "all_points_y", "bbox_coco"]].head())
