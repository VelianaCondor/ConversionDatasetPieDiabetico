# Convertidor COCO - Recortes de Lesiones

Aplicación de escritorio en Python para generar recortes de imágenes médicas y sus anotaciones en formato COCO a partir de un archivo Excel. El sistema está orientado al preprocesamiento de datasets de lesiones, permitiendo recortar automáticamente cada región anotada, conservar contexto visual adicional alrededor de la lesión y exportar anotaciones compatibles con flujos de entrenamiento de modelos de detección de objetos.

## Características principales

- Interfaz gráfica construida con Tkinter.
- Selección interactiva de carpeta de imágenes, archivo Excel y carpeta de salida.
- Lectura de anotaciones desde archivos `.xlsx` usando `pandas` y `openpyxl`.
- Configuración flexible de los nombres de columnas del Excel.
- Generación de recortes basados en bounding boxes derivados de las anotaciones.
- Expansión configurable del recorte mediante un parámetro de fondo adicional.
- Exportación de anotaciones COCO relativas a la imagen recortada.
- Generación de un archivo COCO global y reportes de procesamiento.
- Ejecución del proceso en un hilo separado para evitar bloquear la interfaz gráfica.

## Estructura del proyecto

```text
.
├── main.py
├── gui.py
├── processor.py
├── utils.py
└── README.md
```

### `main.py`

Punto de entrada de la aplicación. Inicializa la interfaz gráfica `CocoConverterGUI` y ejecuta el ciclo principal de Tkinter.

### `gui.py`

Contiene la clase `CocoConverterGUI`, responsable de la interfaz de usuario. Desde esta ventana se seleccionan las rutas de entrada y salida, se configuran las columnas del Excel y se lanza el proceso de conversión.

### `processor.py`

Contiene la función `procesar_dataset_coco`, que valida las rutas de entrada, lee el archivo Excel, verifica las columnas requeridas y delega la exportación de recortes y anotaciones a `exportar_recortes_y_anotaciones_coco`.

### `utils.py`

Módulo esperado por `processor.py`. Debe contener la función `exportar_recortes_y_anotaciones_coco`, encargada de realizar la lógica principal de recorte, transformación de coordenadas y escritura de anotaciones COCO.

## Requisitos

- Python 3.9 o superior.
- Sistema operativo con soporte para Tkinter.
- Archivo Excel `.xlsx` con las columnas necesarias.
- Carpeta de imágenes referenciada desde el Excel.

Dependencias principales:

```bash
pip install pandas openpyxl
```

Dependiendo de la implementación de `utils.py`, también pueden ser necesarias librerías como:

```bash
pip install opencv-python pillow numpy
```

En algunas instalaciones de Linux, Tkinter puede requerir instalación adicional:

```bash
sudo apt update
sudo apt install python3-tk
```

## Formato esperado del Excel

Por defecto, la aplicación espera las siguientes columnas:

| Columna | Descripción |
|---|---|
| `Nombre` | Nombre del archivo de imagen. |
| `posicion_anotacion` | Información de la anotación o puntos de la lesión. |
| `tipo_lesion` | Clase o categoría de la lesión. |

Estos nombres pueden modificarse desde la interfaz gráfica antes de iniciar la conversión.

Ejemplo conceptual:

```text
Nombre              posicion_anotacion              tipo_lesion
imagen_001.jpg      [[x1,y1], [x2,y2], ...]          {"Lesiones":"Callos","descripcion":""}
imagen_002.jpg      [[x1,y1], [x2,y2], ...]          {"Lesiones":"Ulcera","descripcion":""}
```

> El formato exacto de `posicion_anotacion` y `tipo_lesion` depende de cómo esté implementado el parser dentro de `utils.py`.

## Uso

Clona el repositorio:

```bash
git clone https://github.com/usuario/nombre-del-repositorio.git
cd nombre-del-repositorio
```

Crea un entorno virtual:

```bash
python -m venv venv
```

Activa el entorno virtual:

```bash
# Windows
venv\Scripts\activate

# Linux / macOS
source venv/bin/activate
```

Instala las dependencias:

```bash
pip install pandas openpyxl
```

Ejecuta la aplicación:

```bash
python main.py
```

## Flujo de trabajo

1. Selecciona la carpeta que contiene las imágenes originales.
2. Selecciona el archivo Excel `.xlsx` con las anotaciones.
3. Selecciona la carpeta donde se guardará el dataset procesado.
4. Verifica o modifica los nombres de columnas.
5. Define el valor de fondo adicional del recorte.
6. Haz clic en **Generar recortes y anotaciones COCO**.
7. Revisa el registro de ejecución dentro de la interfaz.

## Parámetro de fondo adicional

El parámetro `fondo adicional del recorte` controla cuánto contexto se agrega alrededor del bounding box real de la lesión.

Por ejemplo:

- `0.00`: recorte ajustado al bounding box de la lesión.
- `0.50`: recorte con 50% de contexto adicional respecto al bounding box.
- `1.00`: recorte con 100% de contexto adicional.

La aplicación permite valores mayores, pero advierte cuando el valor supera `3.0`, ya que podría generar recortes excesivamente grandes.

## Salida generada

La salida esperada tiene una estructura similar a:

```text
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
```

El archivo `coco_global.json` contiene las anotaciones consolidadas en formato COCO. Las coordenadas de cada bounding box se expresan respecto al sistema de coordenadas de la imagen recortada, no de la imagen original.

## Validaciones incluidas

La aplicación valida que:

- Se haya seleccionado una carpeta de imágenes.
- Se haya seleccionado un archivo Excel.
- Se haya seleccionado una carpeta de salida.
- Los nombres de columnas no estén vacíos.
- El parámetro de fondo adicional sea numérico.
- El fondo adicional no sea negativo.
- Las columnas requeridas existan dentro del Excel.
- Las rutas de archivo y directorio existan antes de procesar.

## Ejemplo de uso programático

Aunque el flujo principal usa interfaz gráfica, el procesamiento también puede invocarse desde código:

```python
from pathlib import Path
from processor import procesar_dataset_coco

resultado = procesar_dataset_coco(
    excel_path=Path("data/anotaciones.xlsx"),
    images_dir=Path("data/images"),
    output_dir=Path("output"),
    columna_imagen="Nombre",
    columna_anotacion="posicion_anotacion",
    columna_tipo_lesion="tipo_lesion",
    tolerancia=0.50
)

print(resultado)
```

## Consideraciones técnicas

- El procesamiento se ejecuta en un hilo separado desde la GUI para mantener la ventana responsiva.
- El parámetro `tolerancia` en `processor.py` representa semánticamente el fondo adicional del recorte.
- La función `procesar_dataset_coco` retorna un diccionario con rutas de salida, número de imágenes generadas, número de anotaciones y cantidad de omisiones o errores.
- La lógica crítica de transformación de coordenadas debe mantenerse consistente con el formato COCO: `bbox = [x_min, y_min, width, height]`.
- Si se recorta una imagen, el bounding box debe desplazarse al nuevo origen `(0, 0)` del recorte.

## Limitaciones actuales

- El proyecto depende de un módulo `utils.py` no mostrado aquí, donde se implementa la exportación real de recortes y anotaciones.
- La aplicación actualmente está orientada a ejecución local mediante interfaz gráfica.
- No incluye todavía pruebas automatizadas.
- No incluye empaquetado como ejecutable.

## Recomendaciones para producción

Para robustecer el proyecto, se recomienda añadir:

- Archivo `requirements.txt` o `pyproject.toml`.
- Pruebas unitarias para la conversión de coordenadas.
- Validación visual opcional de bounding boxes sobre los recortes generados.
- Manejo explícito de extensiones de imagen soportadas.
- Logs persistentes en archivo.
- Modo CLI para procesamiento por lotes sin interfaz gráfica.
- Integración continua con GitHub Actions.



