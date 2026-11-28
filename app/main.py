
import tkinter as tk
from tkinter import ttk, messagebox
import pyodbc
import configparser
from pathlib import Path

# ==========================================
# CONFIGURACION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

config = configparser.ConfigParser()
config.read(BASE_DIR / "config.ini", encoding="utf-8")


def conectar():
    try:
        cfg = config["sqlserver"]

        conexion = pyodbc.connect(
            f"DRIVER={{{cfg['driver']}}};"
            f"SERVER={cfg['server']};"
            f"DATABASE={cfg['database']};"
            "Trusted_Connection=yes;"
            "TrustServerCertificate=yes;"
        )

        return conexion

    except Exception as error:
        messagebox.showerror(
            "Error de conexión",
            f"No se pudo conectar con SQL Server:\n{error}"
        )
        return None


# ==========================================
# FUNCIONES DE BASE DE DATOS
# ==========================================

def consultar(sql, parametros=()):
    conexion = conectar()

    if conexion is None:
        return [], []

    try:
        cursor = conexion.cursor()
        cursor.execute(sql, parametros)

        columnas = [col[0] for col in cursor.description]
        registros = cursor.fetchall()

        return columnas, registros

    except Exception as error:
        messagebox.showerror("Error SQL", str(error))
        return [], []

    finally:
        conexion.close()


def ejecutar(sql, parametros=()):
    conexion = conectar()

    if conexion is None:
        return False

    try:
        cursor = conexion.cursor()
        cursor.execute(sql, parametros)
        conexion.commit()
        return True

    except Exception as error:
        conexion.rollback()
        messagebox.showerror("Error SQL", str(error))
        return False

    finally:
        conexion.close()


# ==========================================
# APLICACION
# ==========================================

class ClinicaDental:

    def __init__(self, ventana):

        self.ventana = ventana

        self.ventana.title(
            "Sistema de Gestión - Clínica Dental"
        )

        self.ventana.geometry("1150x720")
        self.ventana.minsize(950, 600)

        self.crear_interfaz()

    # ======================================
    # INTERFAZ PRINCIPAL
    # ======================================

    def crear_interfaz(self):

        encabezado = tk.Frame(
            self.ventana,
            bg="#17324D",
            height=85
        )

        encabezado.pack(fill="x")

        tk.Label(
            encabezado,
            text="CLÍNICA DENTAL",
            font=("Segoe UI", 21, "bold"),
            bg="#17324D",
            fg="white"
        ).pack(anchor="w", padx=25, pady=(12, 0))

        tk.Label(
            encabezado,
            text="Sistema de administración y control",
            font=("Segoe UI", 10),
            bg="#17324D",
            fg="#DCE7F1"
        ).pack(anchor="w", padx=27)

        self.estado = tk.StringVar(
            value="Sistema iniciado"
        )

        tk.Label(
            self.ventana,
            textvariable=self.estado,
            bg="#E8EDF2",
            anchor="w",
            padx=12
        ).pack(side="bottom", fill="x")

        self.tabs = ttk.Notebook(self.ventana)
        self.tabs.pack(
            fill="both",
            expand=True,
            padx=12,
            pady=12
        )

        self.crear_tab_pacientes()
        self.crear_tab_profesionales()
        self.crear_tab_servicios()
        self.crear_tab_citas()
        self.crear_tab_realizados()
        self.crear_tab_facturas()
        self.crear_tab_reportes()

    # ======================================
    # FUNCIONES GENERALES DE INTERFAZ
    # ======================================

    def crear_tabla(self, parent):

        contenedor = ttk.Frame(parent)
        contenedor.pack(fill="both", expand=True)

        tabla = ttk.Treeview(
            contenedor,
            show="headings"
        )

        barra = ttk.Scrollbar(
            contenedor,
            orient="vertical",
            command=tabla.yview
        )

        tabla.configure(yscrollcommand=barra.set)

        tabla.pack(
            side="left",
            fill="both",
            expand=True
        )

        barra.pack(side="right", fill="y")

        return tabla

    def mostrar_datos(self, tabla, columnas, registros):

        tabla.delete(*tabla.get_children())

        tabla["columns"] = columnas

        for columna in columnas:

            tabla.heading(
                columna,
                text=columna
            )

            tabla.column(
                columna,
                width=140,
                anchor="center"
            )

        for registro in registros:

            tabla.insert(
                "",
                "end",
                values=[
                    str(valor) if valor is not None else ""
                    for valor in registro
                ]
            )

    def crear_campos(self, parent, campos):

        entradas = {}

        for i, campo in enumerate(campos):

            fila = i // 3
            columna = i % 3

            contenedor = ttk.Frame(parent)

            contenedor.grid(
                row=fila,
                column=columna,
                padx=8,
                pady=5,
                sticky="ew"
            )

            ttk.Label(
                contenedor,
                text=campo
            ).pack(anchor="w")

            entrada = ttk.Entry(
                contenedor,
                width=30
            )

            entrada.pack(fill="x")

            entradas[campo] = entrada

        for i in range(3):
            parent.columnconfigure(i, weight=1)

        return entradas

    def obtener_id(self, combo):

        valor = combo.get()

        if not valor:
            raise ValueError("Debes seleccionar un registro.")

        return int(valor.split(" - ")[0])

    def crear_combo(self, parent, sql):

        columnas, registros = consultar(sql)

        valores = [
            f"{r[0]} - {r[1]}"
            for r in registros
        ]

        combo = ttk.Combobox(
            parent,
            values=valores,
            state="readonly",
            width=30
        )

        if valores:
            combo.current(0)

        return combo

    # ======================================
    # PACIENTES
    # ======================================

    def crear_tab_pacientes(self):

        tab = ttk.Frame(self.tabs, padding=12)

        self.tabs.add(tab, text="Pacientes")

        formulario = ttk.LabelFrame(
            tab,
            text="Registrar paciente",
            padding=12
        )

        formulario.pack(fill="x", pady=10)

        self.paciente_campos = self.crear_campos(
            formulario,
            [
                "Nombres",
                "Apellidos",
                "Telefono",
                "Correo",
                "Fecha de nacimiento"
            ]
        )

        ttk.Button(
            formulario,
            text="Guardar paciente",
            command=self.guardar_paciente
        ).grid(row=2, column=0, pady=10)

        self.tabla_pacientes = self.crear_tabla(tab)

        self.actualizar_pacientes()

    def guardar_paciente(self):

        e = self.paciente_campos

        sql = """
        INSERT INTO Pacientes
        (Nombres, Apellidos, Telefono, Correo, FechaNacimiento)
        VALUES (?, ?, ?, ?, ?)
        """

        datos = (
            e["Nombres"].get(),
            e["Apellidos"].get(),
            e["Telefono"].get() or None,
            e["Correo"].get() or None,
            e["Fecha de nacimiento"].get() or None
        )

        if not datos[0] or not datos[1]:
            messagebox.showwarning(
                "Datos incompletos",
                "Nombres y apellidos son obligatorios."
            )
            return

        if ejecutar(sql, datos):

            self.actualizar_pacientes()
            self.estado.set("Paciente registrado correctamente.")

    def actualizar_pacientes(self):

        columnas, registros = consultar("""
        SELECT PacienteID, Nombres, Apellidos,
               Telefono, Correo, FechaNacimiento
        FROM Pacientes
        ORDER BY PacienteID DESC
        """)

        self.mostrar_datos(
            self.tabla_pacientes,
            columnas,
            registros
        )

    # ======================================
    # PROFESIONALES
    # ======================================

    def crear_tab_profesionales(self):

        tab = ttk.Frame(self.tabs, padding=12)

        self.tabs.add(tab, text="Profesionales")

        formulario = ttk.LabelFrame(
            tab,
            text="Registrar profesional",
            padding=12
        )

        formulario.pack(fill="x", pady=10)

        self.prof_campos = self.crear_campos(
            formulario,
            [
                "Nombres",
                "Apellidos",
                "Especialidad",
                "Telefono",
                "Correo",
                "PorcentajeComision"
            ]
        )

        ttk.Button(
            formulario,
            text="Guardar profesional",
            command=self.guardar_profesional
        ).grid(row=2, column=0, pady=10)

        self.tabla_profesionales = self.crear_tabla(tab)

        self.actualizar_profesionales()

    def guardar_profesional(self):

        e = self.prof_campos

        try:
            comision = float(
                e["PorcentajeComision"].get() or 30
            )

            if not 0 <= comision <= 100:
                raise ValueError("La comisión debe estar entre 0 y 100.")

            sql = """
            INSERT INTO Profesionales
            (Nombres, Apellidos, Especialidad,
             Telefono, Correo, PorcentajeComision)
            VALUES (?, ?, ?, ?, ?, ?)
            """

            datos = (
                e["Nombres"].get(),
                e["Apellidos"].get(),
                e["Especialidad"].get(),
                e["Telefono"].get() or None,
                e["Correo"].get() or None,
                comision
            )

            if not all(datos[:3]):
                raise ValueError("Completa los datos obligatorios.")

            if ejecutar(sql, datos):
                self.actualizar_profesionales()

        except ValueError as error:
            messagebox.showwarning("Validación", str(error))

    def actualizar_profesionales(self):

        columnas, registros = consultar("""
        SELECT ProfesionalID, Nombres, Apellidos,
               Especialidad, Telefono, Correo,
               PorcentajeComision
        FROM Profesionales
        ORDER BY ProfesionalID DESC
        """)

        self.mostrar_datos(
            self.tabla_profesionales,
            columnas,
            registros
        )

    # ======================================
    # SERVICIOS
    # ======================================

    def crear_tab_servicios(self):

        tab = ttk.Frame(self.tabs, padding=12)

        self.tabs.add(tab, text="Servicios")

        formulario = ttk.LabelFrame(
            tab,
            text="Registrar servicio",
            padding=12
        )

        formulario.pack(fill="x", pady=10)

        self.serv_campos = self.crear_campos(
            formulario,
            ["Nombre", "Descripcion", "Precio"]
        )

        ttk.Button(
            formulario,
            text="Guardar servicio",
            command=self.guardar_servicio
        ).grid(row=1, column=0, pady=10)

        self.tabla_servicios = self.crear_tabla(tab)

        self.actualizar_servicios()

    def guardar_servicio(self):

        e = self.serv_campos

        try:

            precio = float(e["Precio"].get())

            if not e["Nombre"].get():
                raise ValueError("El nombre es obligatorio.")

            if precio < 0:
                raise ValueError("El precio no puede ser negativo.")

            sql = """
            INSERT INTO Servicios
            (Nombre, Descripcion, Precio)
            VALUES (?, ?, ?)
            """

            datos = (
                e["Nombre"].get(),
                e["Descripcion"].get() or None,
                precio
            )

            if ejecutar(sql, datos):
                self.actualizar_servicios()

        except ValueError as error:
            messagebox.showwarning("Validación", str(error))

    def actualizar_servicios(self):

        columnas, registros = consultar("""
        SELECT ServicioID, Nombre, Descripcion,
               Precio, Disponible
        FROM Servicios
        ORDER BY ServicioID DESC
        """)

        self.mostrar_datos(
            self.tabla_servicios,
            columnas,
            registros
        )

    # ======================================
    # CITAS
    # ======================================

    def crear_tab_citas(self):

        tab = ttk.Frame(self.tabs, padding=12)

        self.tabs.add(tab, text="Citas")

        formulario = ttk.LabelFrame(
            tab,
            text="Programar cita",
            padding=12
        )

        formulario.pack(fill="x", pady=10)

        ttk.Label(formulario, text="Paciente").grid(
            row=0, column=0
        )

        self.combo_paciente = self.crear_combo(
            formulario,
            """SELECT PacienteID,
               CONCAT(Nombres,' ',Apellidos)
               FROM Pacientes"""
        )

        self.combo_paciente.grid(row=1, column=0, padx=8)

        ttk.Label(formulario, text="Profesional").grid(
            row=0, column=1
        )

        self.combo_profesional = self.crear_combo(
            formulario,
            """SELECT ProfesionalID,
               CONCAT(Nombres,' ',Apellidos)
               FROM Profesionales WHERE Activo=1"""
        )

        self.combo_profesional.grid(row=1, column=1, padx=8)

        ttk.Label(
            formulario,
            text="Fecha y hora (AAAA-MM-DD HH:MM:SS)"
        ).grid(row=0, column=2)

        self.fecha_cita = ttk.Entry(
            formulario,
            width=27
        )

        self.fecha_cita.grid(row=1, column=2, padx=8)

        ttk.Button(
            formulario,
            text="Crear cita",
            command=self.guardar_cita
        ).grid(row=1, column=3, padx=8)

        self.tabla_citas = self.crear_tabla(tab)

        self.actualizar_citas()

    def guardar_cita(self):

        try:

            sql = """
            INSERT INTO Citas
            (PacienteID, ProfesionalID, FechaHora)
            VALUES (?, ?, ?)
            """

            datos = (
                self.obtener_id(self.combo_paciente),
                self.obtener_id(self.combo_profesional),
                self.fecha_cita.get()
            )

            if ejecutar(sql, datos):
                self.actualizar_citas()

        except Exception as error:
            messagebox.showerror("Error", str(error))

    def actualizar_citas(self):

        columnas, registros = consultar("""
        SELECT CitaID,
               CONCAT(pa.Nombres,' ',pa.Apellidos) AS Paciente,
               CONCAT(pr.Nombres,' ',pr.Apellidos) AS Profesional,
               c.FechaHora, c.Estado
        FROM Citas c
        JOIN Pacientes pa ON pa.PacienteID=c.PacienteID
        JOIN Profesionales pr ON pr.ProfesionalID=c.ProfesionalID
        ORDER BY c.FechaHora DESC
        """)

        self.mostrar_datos(
            self.tabla_citas,
            columnas,
            registros
        )

    # ======================================
    # SERVICIOS REALIZADOS
    # ======================================

    def crear_tab_realizados(self):

        tab = ttk.Frame(self.tabs, padding=12)

        self.tabs.add(tab, text="Servicios realizados")

        formulario = ttk.LabelFrame(
            tab,
            text="Registrar procedimiento",
            padding=12
        )

        formulario.pack(fill="x", pady=10)

        ttk.Label(formulario, text="Cita atendida").grid(
            row=0, column=0
        )

        self.combo_cita = self.crear_combo(
            formulario,
            """SELECT CitaID, CONCAT('Cita ',CitaID)
               FROM Citas WHERE Estado='Atendida'"""
        )

        self.combo_cita.grid(row=1, column=0, padx=8)

        ttk.Label(formulario, text="Servicio").grid(
            row=0, column=1
        )

        self.combo_servicio = self.crear_combo(
            formulario,
            """SELECT ServicioID, Nombre
               FROM Servicios WHERE Disponible=1"""
        )

        self.combo_servicio.grid(row=1, column=1, padx=8)

        ttk.Label(formulario, text="Profesional").grid(
            row=0, column=2
        )

        self.combo_prof_realizado = self.crear_combo(
            formulario,
            """SELECT ProfesionalID,
               CONCAT(Nombres,' ',Apellidos)
               FROM Profesionales WHERE Activo=1"""
        )

        self.combo_prof_realizado.grid(row=1, column=2, padx=8)

        ttk.Button(
            formulario,
            text="Registrar procedimiento",
            command=self.guardar_realizado
        ).grid(row=1, column=3, padx=8)

        self.tabla_realizados = self.crear_tabla(tab)

        self.actualizar_realizados()

    def guardar_realizado(self):

        try:

            servicio_id = self.obtener_id(
                self.combo_servicio
            )

            profesional_id = self.obtener_id(
                self.combo_prof_realizado
            )

            _, precio = consultar(
                "SELECT Precio FROM Servicios WHERE ServicioID=?",
                (servicio_id,)
            )

            _, comision = consultar(
                """SELECT PorcentajeComision
                   FROM Profesionales WHERE ProfesionalID=?""",
                (profesional_id,)
            )

            if not precio or not comision:
                raise ValueError("No se encontraron los datos seleccionados.")

            sql = """
            INSERT INTO ServiciosRealizados
            (CitaID, ServicioID, ProfesionalID,
             PrecioAplicado, PorcentajeComisionAplicado)
            VALUES (?, ?, ?, ?, ?)
            """

            datos = (
                self.obtener_id(self.combo_cita),
                servicio_id,
                profesional_id,
                precio[0][0],
                comision[0][0]
            )

            if ejecutar(sql, datos):
                self.actualizar_realizados()

        except Exception as error:
            messagebox.showerror("Error", str(error))

    def actualizar_realizados(self):

        columnas, registros = consultar("""
        SELECT sr.ServicioRealizadoID,
               sr.CitaID,
               s.Nombre AS Servicio,
               CONCAT(p.Nombres,' ',p.Apellidos) AS Profesional,
               sr.FechaRealizacion,
               sr.PrecioAplicado
        FROM ServiciosRealizados sr
        JOIN Servicios s ON s.ServicioID=sr.ServicioID
        JOIN Profesionales p ON p.ProfesionalID=sr.ProfesionalID
        ORDER BY sr.ServicioRealizadoID DESC
        """)

        self.mostrar_datos(
            self.tabla_realizados,
            columnas,
            registros
        )

    # ======================================
    # FACTURACION
    # ======================================

    def crear_tab_facturas(self):

        tab = ttk.Frame(self.tabs, padding=12)

        self.tabs.add(tab, text="Facturación")

        formulario = ttk.LabelFrame(
            tab,
            text="Generar factura",
            padding=12
        )

        formulario.pack(fill="x", pady=10)

        ttk.Label(
            formulario,
            text="Selecciona una cita atendida"
        ).pack(anchor="w")

        self.combo_factura = self.crear_combo(
            formulario,
            """SELECT CitaID, CONCAT('Cita ',CitaID)
               FROM Citas WHERE Estado='Atendida'"""
        )

        self.combo_factura.pack(
            side="left",
            padx=8,
            pady=8
        )

        ttk.Button(
            formulario,
            text="Generar factura",
            command=self.generar_factura
        ).pack(side="left", padx=8)

        self.tabla_facturas = self.crear_tabla(tab)

        self.actualizar_facturas()

    def generar_factura(self):

        try:

            cita_id = self.obtener_id(
                self.combo_factura
            )

            columnas, registros = consultar(
                "EXEC dbo.sp_GenerarFactura @CitaID=?",
                (cita_id,)
            )

            if registros:
                messagebox.showinfo(
                    "Factura generada",
                    f"Factura #{registros[0][0]}\n"
                    f"Total: RD$ {registros[0][1]:,.2f}"
                )

            self.actualizar_facturas()

        except Exception as error:
            messagebox.showerror(
                "No se pudo generar la factura",
                str(error)
            )

    def actualizar_facturas(self):

        columnas, registros = consultar("""
        SELECT FacturaID, FechaEmision,
               Paciente, Servicio, Profesional,
               PrecioFacturado
        FROM vw_DetalleFacturas
        ORDER BY FacturaID DESC
        """)

        self.mostrar_datos(
            self.tabla_facturas,
            columnas,
            registros
        )

    # ======================================
    # REPORTES DE PAGOS
    # ======================================

    def crear_tab_reportes(self):

        tab = ttk.Frame(self.tabs, padding=12)

        self.tabs.add(tab, text="Reportes")

        formulario = ttk.LabelFrame(
            tab,
            text="Consultar pagos a profesionales",
            padding=12
        )

        formulario.pack(fill="x", pady=10)

        ttk.Label(
            formulario,
            text="Desde (AAAA-MM-DD)"
        ).grid(row=0, column=0)

        self.fecha_desde = ttk.Entry(
            formulario,
            width=18
        )

        self.fecha_desde.insert(0, "2026-01-01")
        self.fecha_desde.grid(row=1, column=0, padx=8)

        ttk.Label(
            formulario,
            text="Hasta (AAAA-MM-DD)"
        ).grid(row=0, column=1)

        self.fecha_hasta = ttk.Entry(
            formulario,
            width=18
        )

        self.fecha_hasta.insert(0, "2026-12-31")
        self.fecha_hasta.grid(row=1, column=1, padx=8)

        ttk.Button(
            formulario,
            text="Consultar pagos",
            command=self.consultar_pagos
        ).grid(row=1, column=2, padx=10)

        self.tabla_reportes = self.crear_tabla(tab)

    def consultar_pagos(self):

        sql = """
        SELECT Profesional, Servicio,
               FechaEmision, PrecioFacturado,
               PorcentajeComisionAplicado,
               MontoProfesional
        FROM vw_PagosProfesionales
        WHERE FechaEmision >= ?
          AND FechaEmision < DATEADD(DAY, 1, ?)
        ORDER BY Profesional, FechaEmision
        """

        columnas, registros = consultar(
            sql,
            (
                self.fecha_desde.get(),
                self.fecha_hasta.get()
            )
        )

        self.mostrar_datos(
            self.tabla_reportes,
            columnas,
            registros
        )

        total = sum(
            float(registro[-1])
            for registro in registros
        )

        self.estado.set(
            f"Total a pagar a los profesionales: RD$ {total:,.2f}"
        )


# ==========================================
# INICIAR PROGRAMA
# ==========================================

if __name__ == "__main__":

    ventana = tk.Tk()

    aplicacion = ClinicaDental(ventana)

    ventana.mainloop()
