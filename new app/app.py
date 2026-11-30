# Ricardo Almonte, matricula 2019-2079

# Este es el archivo principal de la aplicación DentalClinicaDB. Contiene la clase DentalApp que define la interfaz gráfica y la lógica para mostrar el catálogo de servicios.



import customtkinter as ctk
from db import get_servicios

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class DentalApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("DentalClinicaDB - Gestión Clínica (SOF-108)")
        self.geometry("900x550")

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Menú lateral
        self.sidebar = ctk.CTkFrame(self, width=200, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")

        ctk.CTkLabel(
            self.sidebar,
            text="Clínica Dental",
            font=ctk.CTkFont(size=20, weight="bold"),
        ).pack(pady=(24, 16))

        ctk.CTkButton(
            self.sidebar, text="Catálogo de Servicios", command=self.mostrar_servicios
        ).pack(pady=8, padx=16, fill="x")

        # Área principal
        self.main_frame = ctk.CTkFrame(self)
        self.main_frame.grid(row=0, column=1, padx=16, pady=16, sticky="nsew")

        self.titulo_vista = ctk.CTkLabel(
            self.main_frame,
            text="Bienvenido a DentalClinicaDB",
            font=ctk.CTkFont(size=18, weight="bold"),
        )
        self.titulo_vista.pack(pady=(16, 10))

        self.salida = ctk.CTkTextbox(self.main_frame, width=620, height=380)
        self.salida.pack(padx=16, pady=10, fill="both", expand=True)

    def mostrar_servicios(self):
        self.titulo_vista.configure(text="Catálogo de Servicios")
        self.salida.delete("1.0", "end")
        try:
            filas = get_servicios()
            for fila in filas:
                estado = "Disponible" if fila["Disponible"] else "No disponible"
                self.salida.insert(
                    "end",
                    f"ID: {fila['ID_servicio']} | {fila['Nombre']} | RD${fila['Precio']:.2f} | {estado}\n",
                )
        except Exception as e:
            self.salida.insert("end", f"Error al consultar SQL Server:\n{e}\n")


if __name__ == "__main__":
    app = DentalApp()
    app.mainloop()
    