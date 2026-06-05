from pathlib import Path
from typing import Optional, Callable, Dict, Any

import pandas as pd

from utils import exportar_recortes_y_anotaciones_coco


def procesar_dataset_coco(
    excel_path: Path,
    images_dir: Path,
    output_dir: Path,
    columna_imagen: str = "Nombre",
    columna_anotacion: str = "posicion_anotacion",
    columna_tipo_lesion: str = "tipo_lesion",
    tolerancia: float = 0.50,
    progress_callback: Optional[Callable[[str], None]] = None
) -> Dict[str, Any]:
    """
    Procesa un dataset desde Excel y genera:

        output_dir/
        ├── images/
        │   ├── imagen_recortada_1.jpg
        │   ├── imagen_recortada_2.jpg
        │   └── ...
        ├── annotations/
        │   ├── anotacion_individual_1.json
        │   ├── anotacion_individual_2.json
        │   ├── coco_global.json
        │   └── ...
        └── resumen_procesamiento.json

    La imagen se recorta usando el bbox de la lesión expandido con
    tolerancia=0.50 por defecto.

    La anotación COCO mantiene el bbox real de la lesión, pero desplazado
    al sistema de coordenadas de la imagen recortada.
    """

    def log(msg: str):
        if progress_callback:
            progress_callback(msg)

    excel_path = Path(excel_path)
    images_dir = Path(images_dir)
    output_dir = Path(output_dir)

    if not excel_path.exists():
        raise FileNotFoundError(f"No existe el archivo Excel: {excel_path}")

    if not images_dir.exists():
        raise FileNotFoundError(f"No existe la carpeta de imágenes: {images_dir}")

    log("Leyendo archivo Excel...")

    df = pd.read_excel(excel_path, engine="openpyxl")

    columnas_requeridas = {
        columna_imagen,
        columna_anotacion,
        columna_tipo_lesion
    }

    faltantes = columnas_requeridas - set(df.columns)

    if faltantes:
        raise ValueError(
            f"Faltan columnas requeridas en el Excel: {faltantes}. "
            f"Columnas disponibles: {list(df.columns)}"
        )

    log(f"Filas leídas: {len(df)}")
    log("Generando recortes y anotaciones COCO...")

    resumen = exportar_recortes_y_anotaciones_coco(
        df=df,
        carpeta_imagenes=images_dir,
        carpeta_salida=output_dir,
        columna_imagen=columna_imagen,
        columna_posicion=columna_anotacion,
        columna_tipo_lesion=columna_tipo_lesion,
        tolerancia_fondo=tolerancia,
        limpiar_salida=True,
        guardar_coco_global=True
    )

    log(f"Recortes generados: {resumen['total_recortes_generados']}")
    log(f"Filas/anotaciones omitidas: {resumen['total_omitidas']}")
    log("Proceso finalizado correctamente.")

    return {
        "output_dir": str(output_dir),
        "images_dir": resumen["carpeta_images"],
        "annotations_dir": resumen["carpeta_annotations"],
        "annotations_path": str(Path(resumen["carpeta_annotations"]) / "coco_global.json"),
        "errores_path": str(Path(output_dir) / "resumen_procesamiento.json"),
        "num_images": resumen["total_recortes_generados"],
        "num_annotations": resumen["total_recortes_generados"],
        "num_errors": resumen["total_omitidas"],
    } 
