# Ricardo Almonte, matricula 2019-2079

# Este es el archivo principal de la aplicación DentalClinicaDB. Contiene la clase DentalApp que define la interfaz gráfica y la lógica para mostrar el catálogo de servicios.


import customtkinter as ctk
from tkinter import messagebox
import db


class PacientesView(ctk.CTkFrame):
    """Vista compacta de Pacientes: formulario a la izquierda y lista a la derecha."""

    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self.id_editando = None  # None = creando nuevo | int = editando ese ID_paciente
        self.filas = []          # Guarda los cuadros de cada paciente para limpiarlos al refrescar

        self.grid_columnconfigure((0, 1), weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._armar_formulario()
        self._armar_lista()
        self.refrescar()

    def _armar_formulario(self):
        """Crea las cajas de texto y los botones Guardar y Limpiar."""
        panel = ctk.CTkFrame(self)
        panel.grid(row=0, column=0, padx=(10, 5), pady=10, sticky="nsew")
        panel.grid_columnconfigure(0, weight=1)

        self.lbl_titulo = ctk.CTkLabel(panel, text="Nuevo Paciente", font=("Arial", 16, "bold"))
        self.lbl_titulo.grid(row=0, column=0, padx=12, pady=(12, 6), sticky="w")

        campos = {
            "nombres": "Nombres *",
            "apellidos": "Apellidos *",
            "cedula": "Cédula",
            "telefono": "Teléfono",
            "correo": "Correo",
            "fecha_nac": "Nacimiento (YYYY-MM-DD)",
        }
        self.inputs = {}
        for i, (clave, texto) in enumerate(campos.items(), start=1):
            entry = ctk.CTkEntry(panel, placeholder_text=texto)
            entry.grid(row=i, column=0, padx=12, pady=4, sticky="ew")
            self.inputs[clave] = entry

        btns = ctk.CTkFrame(panel, fg_color="transparent")
        btns.grid(row=7, column=0, padx=12, pady=12, sticky="ew")
        btns.grid_columnconfigure((0, 1), weight=1)

        self.btn_guardar = ctk.CTkButton(btns, text="Guardar", command=self.guardar)
        self.btn_guardar.grid(row=0, column=0, padx=(0, 4), sticky="ew")
        ctk.CTkButton(btns, text="Limpiar", fg_color="gray40", command=self.limpiar).grid(
            row=0, column=1, padx=(4, 0), sticky="ew"
        )

    def _armar_lista(self):
        """Crea el buscador y el área desplazable donde se listan los pacientes."""
        panel = ctk.CTkFrame(self)
        panel.grid(row=0, column=1, padx=(5, 10), pady=10, sticky="nsew")
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(1, weight=1)

        buscar_box = ctk.CTkFrame(panel, fg_color="transparent")
        buscar_box.grid(row=0, column=0, padx=12, pady=(12, 6), sticky="ew")
        buscar_box.grid_columnconfigure(0, weight=1)

        self.txt_buscar = ctk.CTkEntry(buscar_box, placeholder_text="Buscar nombre, apellido o cédula...")
        self.txt_buscar.grid(row=0, column=0, padx=(0, 6), sticky="ew")
        self.txt_buscar.bind("<Return>", lambda _e: self.refrescar())
        ctk.CTkButton(buscar_box, text="Buscar", width=80, command=self.refrescar).grid(row=0, column=1)

        self.lista_box = ctk.CTkScrollableFrame(panel)
        self.lista_box.grid(row=1, column=0, padx=12, pady=(0, 12), sticky="nsew")
        self.lista_box.grid_columnconfigure(0, weight=1)

    def limpiar(self):
        """Limpia las cajas y vuelve el formulario a modo crear."""
        self.id_editando = None
        self.lbl_titulo.configure(text="Nuevo Paciente")
        self.btn_guardar.configure(text="Guardar")
        for entry in self.inputs.values():
            entry.delete(0, "end")

    def cargar_edicion(self, pac: dict):
        """Pasa los datos de un paciente al formulario para editarlo."""
        self.limpiar()
        self.id_editando = pac["ID_paciente"]
        self.lbl_titulo.configure(text=f"Editar #{pac['ID_paciente']}")
        self.btn_guardar.configure(text="Actualizar")

        valores = {
            "nombres": pac["Nombres"],
            "apellidos": pac["Apellidos"],
            "cedula": pac["Cedula"],
            "telefono": pac["Telefono"],
            "correo": pac["Correo"],
            "fecha_nac": str(pac["Fecha_de_nacimiento"])[:10] if pac["Fecha_de_nacimiento"] else "",
        }
        for clave, val in valores.items():
            if val:
                self.inputs[clave].insert(0, str(val))

    def guardar(self):
        """Llama a crear_paciente o actualizar_paciente según haya un ID seleccionado."""
        datos = {k: v.get() for k, v in self.inputs.items()}
        if not datos["nombres"].strip() or not datos["apellidos"].strip():
            messagebox.showwarning("Aviso", "Nombres y Apellidos son obligatorios.")
            return

        try:
            if self.id_editando is None:
                db.crear_paciente(
                    datos["nombres"], datos["apellidos"], datos["cedula"],
                    datos["telefono"], datos["correo"], datos["fecha_nac"]
                )
            else:
                db.actualizar_paciente(
                    self.id_editando, datos["nombres"], datos["apellidos"],
                    datos["cedula"], datos["telefono"], datos["correo"], datos["fecha_nac"]
                )
            self.limpiar()
            self.refrescar()
            messagebox.showinfo("Listo", "Paciente guardado.")
        except db.DatabaseError as exc:
            messagebox.showerror("Error BD", str(exc))

    def borrar(self, pac: dict):
        """Pide confirmación y elimina el paciente."""
        # Muestra ventana Sí/No; si el usuario responde No, salimos de la función sin hacer nada.
        if not messagebox.askyesno("Confirmar", f"¿Eliminar a {pac['Nombres']} {pac['Apellidos']}?"):
            return

        try:
            # Llama a db.py para ejecutar DELETE FROM dbo.Pacientes WHERE ID_paciente = ?
            db.eliminar_paciente(pac["ID_paciente"])

            # Si justo estabas editando ese mismo paciente en el formulario, limpiamos los campos.
            if self.id_editando == pac["ID_paciente"]:
                self.limpiar()

            # Recarga la lista para que ya no aparezca el paciente borrado.
            self.refrescar()

        except db.DatabaseError as exc:
            # Convertimos el error a texto para revisar qué devolvió SQL Server / pyodbc.
            detalle = str(exc)

            # Si el error es por clave foránea (ej. tiene citas o facturas), damos un mensaje claro.
            if "REFERENCE constraint" in detalle or "FK_" in detalle:
                mensaje = (
                    "No se puede eliminar este paciente porque tiene citas u otros registros asociados.\n\n"
                )
            else:
                # Cualquier otro error de base de datos se muestra tal cual.
                mensaje = f"No se pudo eliminar:\n{detalle}"

            messagebox.showerror("Error BD", mensaje)

    def refrescar(self):
        """Consulta pacientes y redibuja la lista en pantalla."""
        for w in self.filas:
            w.destroy()
        self.filas.clear()

        try:
            pacientes = db.get_pacientes(self.txt_buscar.get())
        except db.DatabaseError as exc:
            messagebox.showerror("Error BD", str(exc))
            return

        for idx, pac in enumerate(pacientes):
            fila = ctk.CTkFrame(self.lista_box)
            fila.grid(row=idx, column=0, pady=4, sticky="ew")
            fila.grid_columnconfigure(0, weight=1)

            resumen = (
                f"#{pac['ID_paciente']} — {pac['Apellidos']}, {pac['Nombres']}\n"
                f"Cédula: {pac['Cedula'] or '-'} | Tel: {pac['Telefono'] or '-'} | Correo: {pac['Correo'] or '-'}"
            )
            ctk.CTkLabel(fila, text=resumen, justify="left", anchor="w").grid(
                row=0, column=0, padx=10, pady=6, sticky="w"
            )
            ctk.CTkButton(fila, text="Editar", width=65, command=lambda p=pac: self.cargar_edicion(p)).grid(
                row=0, column=1, padx=(0, 4)
            )
            ctk.CTkButton(
                fila, text="Borrar", width=65, fg_color="#8B1E1E", command=lambda p=pac: self.borrar(p)
            ).grid(row=0, column=2, padx=(0, 10))
            self.filas.append(fila)


# --- DISEÑO PRINCIPAL DE LA APP (VA AL FINAL) ---
if __name__ == "__main__":
    ctk.set_appearance_mode("dark")
    root = ctk.CTk()
    root.title("SistemaClinicaDental - 2019-2079")
    root.geometry("1000x600")

    tabs = ctk.CTkTabview(root)
    tabs.pack(fill="both", expand=True, padx=10, pady=10)

    tab_pacientes = tabs.add("Pacientes")
    PacientesView(tab_pacientes).pack(fill="both", expand=True)

    root.mainloop()