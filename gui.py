import threading
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from processor import procesar_dataset_coco


class CocoConverterGUI(tk.Tk):
    def __init__(self):
        super().__init__()

        self.title("Convertidor COCO - Recortes de Lesiones")
        self.geometry("820x560")
        self.resizable(False, False)

        self.images_dir = tk.StringVar()
        self.excel_path = tk.StringVar()
        self.output_dir = tk.StringVar()

        self.columna_imagen = tk.StringVar(value="Nombre")
        self.columna_anotacion = tk.StringVar(value="posicion_anotacion")
        self.columna_tipo_lesion = tk.StringVar(value="tipo_lesion")
        self.tolerancia_fondo = tk.DoubleVar(value=0.50)

        self._build_ui()

    def _build_ui(self):
        padding = {"padx": 12, "pady": 6}

        title = ttk.Label(
            self,
            text="Generador de recortes + anotaciones COCO",
            font=("Segoe UI", 16, "bold")
        )
        title.pack(pady=14)

        subtitle = ttk.Label(
            self,
            text=(
                "Recorta cada lesión usando bbox + fondo adicional, "
                "y genera anotaciones COCO relativas al recorte."
            ),
            font=("Segoe UI", 9)
        )
        subtitle.pack(pady=(0, 8))

        form = ttk.Frame(self)
        form.pack(fill="x", padx=20)

        self._path_row(
            form,
            label="Carpeta de imágenes:",
            variable=self.images_dir,
            command=self.seleccionar_carpeta_imagenes,
            row=0
        )

        self._path_row(
            form,
            label="Archivo Excel (.xlsx):",
            variable=self.excel_path,
            command=self.seleccionar_excel,
            row=1
        )

        self._path_row(
            form,
            label="Carpeta de salida:",
            variable=self.output_dir,
            command=self.seleccionar_carpeta_salida,
            row=2
        )

        options = ttk.LabelFrame(self, text="Configuración")
        options.pack(fill="x", padx=20, pady=12)

        ttk.Label(options, text="Columna imagen:").grid(
            row=0, column=0, sticky="w", **padding
        )
        ttk.Entry(options, textvariable=self.columna_imagen, width=24).grid(
            row=0, column=1, **padding
        )

        ttk.Label(options, text="Columna anotación:").grid(
            row=0, column=2, sticky="w", **padding
        )
        ttk.Entry(options, textvariable=self.columna_anotacion, width=24).grid(
            row=0, column=3, **padding
        )

        ttk.Label(options, text="Columna tipo lesión:").grid(
            row=1, column=0, sticky="w", **padding
        )
        ttk.Entry(options, textvariable=self.columna_tipo_lesion, width=24).grid(
            row=1, column=1, **padding
        )

        ttk.Label(options, text="Fondo adicional del recorte:").grid(
            row=1, column=2, sticky="w", **padding
        )
        ttk.Entry(options, textvariable=self.tolerancia_fondo, width=24).grid(
            row=1, column=3, **padding
        )

        help_text = ttk.Label(
            options,
            text=(
                "Ejemplo: 0.50 genera un recorte con 50% más contexto "
                "respecto al bounding box real."
            ),
            font=("Segoe UI", 8)
        )
        help_text.grid(
            row=2,
            column=0,
            columnspan=4,
            sticky="w",
            padx=12,
            pady=(0, 8)
        )

        self.convert_button = ttk.Button(
            self,
            text="Generar recortes y anotaciones COCO",
            command=self.iniciar_conversion
        )
        self.convert_button.pack(pady=8)

        log_frame = ttk.LabelFrame(self, text="Registro")
        log_frame.pack(fill="both", expand=True, padx=20, pady=10)

        self.log_text = tk.Text(log_frame, height=14, state="disabled")
        self.log_text.pack(fill="both", expand=True, padx=8, pady=8)

    def _path_row(self, parent, label, variable, command, row):
        ttk.Label(parent, text=label).grid(
            row=row, column=0, sticky="w", padx=8, pady=8
        )

        entry = ttk.Entry(parent, textvariable=variable, width=74)
        entry.grid(row=row, column=1, padx=8, pady=8)

        button = ttk.Button(parent, text="Seleccionar", command=command)
        button.grid(row=row, column=2, padx=8, pady=8)

    def seleccionar_carpeta_imagenes(self):
        folder = filedialog.askdirectory(
            title="Selecciona la carpeta de imágenes"
        )

        if folder:
            self.images_dir.set(folder)
            self.log(f"Carpeta de imágenes recibida: {folder}")

    def seleccionar_excel(self):
        file = filedialog.askopenfilename(
            title="Selecciona el archivo Excel",
            filetypes=[("Excel files", "*.xlsx")]
        )

        if file:
            self.excel_path.set(file)
            self.log(f"Archivo Excel recibido: {file}")

    def seleccionar_carpeta_salida(self):
        folder = filedialog.askdirectory(
            title="Selecciona la carpeta de salida"
        )

        if folder:
            self.output_dir.set(folder)
            self.log(f"Carpeta de salida seleccionada: {folder}")

    def validar_entradas(self):
        if not self.images_dir.get():
            messagebox.showerror(
                "Error",
                "Debes seleccionar una carpeta de imágenes."
            )
            return False

        if not self.excel_path.get():
            messagebox.showerror(
                "Error",
                "Debes seleccionar un archivo Excel."
            )
            return False

        if not self.output_dir.get():
            messagebox.showerror(
                "Error",
                "Debes seleccionar una carpeta de salida."
            )
            return False

        if not self.columna_imagen.get().strip():
            messagebox.showerror(
                "Error",
                "Debes indicar la columna que contiene el nombre de la imagen."
            )
            return False

        if not self.columna_anotacion.get().strip():
            messagebox.showerror(
                "Error",
                "Debes indicar la columna que contiene la anotación."
            )
            return False

        if not self.columna_tipo_lesion.get().strip():
            messagebox.showerror(
                "Error",
                "Debes indicar la columna que contiene el tipo de lesión."
            )
            return False

        try:
            tolerancia = float(self.tolerancia_fondo.get())
        except Exception:
            messagebox.showerror(
                "Error",
                "El fondo adicional debe ser un número válido. Ejemplo: 0.50"
            )
            return False

        if tolerancia < 0:
            messagebox.showerror(
                "Error",
                "El fondo adicional no puede ser negativo."
            )
            return False

        if tolerancia > 3:
            confirmar = messagebox.askyesno(
                "Valor alto de fondo adicional",
                (
                    "El valor ingresado es mayor que 3.0. "
                    "Esto puede generar recortes muy grandes.\n\n"
                    "¿Deseas continuar?"
                )
            )

            if not confirmar:
                return False

        return True

    def iniciar_conversion(self):
        if not self.validar_entradas():
            return

        self.convert_button.config(state="disabled")
        self.log("")
        self.log("Iniciando conversión...")
        self.log(
            f"Fondo adicional del recorte: {float(self.tolerancia_fondo.get()):.2f}"
        )

        thread = threading.Thread(target=self.ejecutar_conversion)
        thread.daemon = True
        thread.start()

    def ejecutar_conversion(self):
        try:
            resultado = procesar_dataset_coco(
                excel_path=Path(self.excel_path.get()),
                images_dir=Path(self.images_dir.get()),
                output_dir=Path(self.output_dir.get()),
                columna_imagen=self.columna_imagen.get().strip(),
                columna_anotacion=self.columna_anotacion.get().strip(),
                columna_tipo_lesion=self.columna_tipo_lesion.get().strip(),

                # El processor sigue recibiendo "tolerancia",
                # pero ahora semánticamente significa fondo adicional del crop.
                tolerancia=float(self.tolerancia_fondo.get()),

                progress_callback=self.log_threadsafe
            )

            self.log_threadsafe("")
            self.log_threadsafe("Dataset de recortes COCO generado correctamente.")
            self.log_threadsafe(f"Imágenes recortadas: {resultado.get('num_images', 0)}")
            self.log_threadsafe(
                f"Anotaciones generadas: {resultado.get('num_annotations', 0)}"
            )
            self.log_threadsafe(f"Errores u omisiones: {resultado.get('num_errors', 0)}")

            if "images_dir" in resultado:
                self.log_threadsafe(f"Carpeta de recortes: {resultado['images_dir']}")

            if "annotations_dir" in resultado:
                self.log_threadsafe(
                    f"Carpeta de anotaciones: {resultado['annotations_dir']}"
                )

            if "annotations_path" in resultado:
                self.log_threadsafe(f"JSON COCO global: {resultado['annotations_path']}")

            if "errores_path" in resultado:
                self.log_threadsafe(
                    f"Resumen / reporte de errores: {resultado['errores_path']}"
                )

            self.after(
                0,
                lambda: messagebox.showinfo(
                    "Proceso completado",
                    (
                        "Los recortes y las anotaciones COCO fueron generados "
                        "correctamente."
                    )
                )
            )

        except Exception as e:
            error_msg = str(e)

            self.log_threadsafe(f"ERROR: {error_msg}")

            self.after(
                0,
                lambda msg=error_msg: messagebox.showerror("Error", msg)
            )

        finally:
            self.after(
                0,
                lambda: self.convert_button.config(state="normal")
            )

    def log(self, message: str):
        self.log_text.config(state="normal")
        self.log_text.insert("end", message + "\n")
        self.log_text.see("end")
        self.log_text.config(state="disabled")

    def log_threadsafe(self, message: str):
        self.after(0, lambda: self.log(message))


if __name__ == "__main__":
    app = CocoConverterGUI()
    app.mainloop()
