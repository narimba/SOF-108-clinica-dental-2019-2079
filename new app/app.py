# Ricardo Almonte, matricula 2019-2079

# Archivo principal de la aplicacion de la clinica dental (base de datos FinalClinicaDental).

import re
from datetime import date, datetime

import customtkinter as ctk
from tkinter import messagebox

import db
from selectores import CampoFecha, CampoHora

DIGITOS = "0123456789"
ROJO = "#8B1E1E"
NARANJA = "#7A4912"
GRIS = "gray40"
TITULO = ("Arial", 16, "bold")
PRECIO_MAXIMO = 99999999.99
DIAS_PAPELERA = 30


# ----------------------------- AYUDAS GENERALES -----------------------------

def limitar_entrada(entry, maximo: int, permitidos: str | None = None):
    """Impide escribir más caracteres (o caracteres distintos) de los que admite el campo."""
    def filtrar(_evento=None):
        texto = entry.get()
        nuevo = "".join(c for c in texto if permitidos is None or c in permitidos)[:maximo]
        if nuevo != texto:
            posicion = entry.index("insert")
            entry.delete(0, "end")
            entry.insert(0, nuevo)
            entry.icursor(max(0, posicion - (len(texto) - len(nuevo))))

    entry.bind("<KeyRelease>", filtrar)
    entry.bind("<FocusOut>", filtrar)


def poner_texto(entry, valor):
    entry.delete(0, "end")
    if valor not in (None, ""):
        entry.insert(0, str(valor))


def solo_digitos(texto) -> str:
    return "".join(c for c in str(texto or "") if c in DIGITOS)


def dinero(valor) -> str:
    return f"RD$ {float(valor or 0):,.2f}"


def leer_numero(texto: str, minimo: float, maximo: float) -> float:
    """Convierte el texto a número dentro del rango; si no se puede lanza ValueError."""
    numero = float(texto.strip())
    if not minimo <= numero <= maximo:
        raise ValueError
    return numero


def error_en_contacto(d: dict) -> str | None:
    """Valida cédula, teléfono y correo (todos opcionales)."""
    if d["cedula"].strip() and len(solo_digitos(d["cedula"])) != 11:
        return "La cédula debe tener 11 dígitos."
    if d["telefono"].strip() and len(solo_digitos(d["telefono"])) != 10:
        return "El teléfono debe tener 10 dígitos."
    if d["correo"].strip() and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", d["correo"].strip()):
        return "El correo no es válido (ejemplo: nombre@dominio.com)."
    return None


def mensaje_error(exc: Exception) -> str:
    """Traduce los errores más comunes de SQL Server a un mensaje entendible."""
    texto = str(exc)
    repetidos = {
        "_Cedula": "Ya existe un registro con esa cédula.",
        "_Correo": "Ya existe un registro con ese correo.",
        "UQ_Servicios_Nombre": "Ya existe un servicio con ese nombre.",
        "Citas_horario_profesional": "Ese profesional ya tiene una cita en esa fecha y hora.",
        "UX_Detalle_servicio_vigente": "Ese servicio ya está facturado.",
    }
    if "(2627)" in texto or "(2601)" in texto:
        for clave, mensaje in repetidos.items():
            if clave in texto:
                return mensaje
    # Mensajes propios lanzados desde triggers y procedimientos (códigos 50000 a 50009)
    hallado = re.search(r"\[SQL Server\]([^\[\]]*?)\s*\(5000\d\)", texto)
    return hallado.group(1) if hallado else texto


def es_error_de_relacion(exc: Exception) -> bool:
    texto = str(exc)
    return "(547)" in texto or "REFERENCE" in texto


def mostrar_error(exc: Exception):
    messagebox.showerror("Error BD", mensaje_error(exc))


def avisar(mensaje: str):
    messagebox.showwarning("Aviso", mensaje)


def llenar_combo(combo, claves: list, vacio: str):
    """Actualiza las opciones de un combo conservando la selección si todavía existe."""
    actual = combo.get()
    combo.configure(values=claves)
    combo.set(actual if actual in claves else (claves[0] if claves else vacio))


def etiqueta_persona(fila: dict, campo_id: str) -> str:
    return f"{fila[campo_id]} - {fila['Apellidos']}, {fila['Nombres']}"


# ------------------------------- VISTA BASE ---------------------------------

class Vista(ctk.CTkFrame):
    """Funciones comunes a todas las pestañas."""

    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self.filas = []
        self.caja = None

    def paneles(self, titulo: str):
        """Formulario a la izquierda (ancho fijo) y lista a la derecha. Devuelve (formulario, barra)."""
        self.grid_columnconfigure(0, weight=0, minsize=330)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        izq = ctk.CTkFrame(self)
        izq.grid(row=0, column=0, padx=(10, 5), pady=10, sticky="nsew")
        izq.grid_columnconfigure(0, weight=1)
        self.lbl_titulo = ctk.CTkLabel(izq, text=titulo, font=TITULO)
        self.lbl_titulo.grid(row=0, column=0, padx=12, pady=(12, 6), sticky="w")

        der = ctk.CTkFrame(self)
        der.grid(row=0, column=1, padx=(5, 10), pady=10, sticky="nsew")
        der.grid_columnconfigure(0, weight=1)
        der.grid_rowconfigure(1, weight=1)
        barra = ctk.CTkFrame(der, fg_color="transparent")
        barra.grid(row=0, column=0, padx=12, pady=(12, 6), sticky="ew")
        self.caja = ctk.CTkScrollableFrame(der)
        self.caja.grid(row=1, column=0, padx=12, pady=(0, 12), sticky="nsew")
        self.caja.grid_columnconfigure(0, weight=1)
        return izq, barra

    def botones_formulario(self, marco, fila: int):
        botones = ctk.CTkFrame(marco, fg_color="transparent")
        botones.grid(row=fila, column=0, padx=12, pady=10, sticky="ew")
        botones.grid_columnconfigure((0, 1), weight=1)
        self.btn_guardar = ctk.CTkButton(botones, text="Guardar", command=self.guardar)
        self.btn_guardar.grid(row=0, column=0, padx=(0, 4), sticky="ew")
        ctk.CTkButton(botones, text="Limpiar", fg_color=GRIS, command=self.limpiar).grid(
            row=0, column=1, padx=(4, 0), sticky="ew")

    def barra_busqueda(self, barra, texto: str):
        barra.grid_columnconfigure(0, weight=1)
        self.txt_buscar = ctk.CTkEntry(barra, placeholder_text=texto)
        self.txt_buscar.grid(row=0, column=0, padx=(0, 6), sticky="ew")
        self.txt_buscar.bind("<Return>", lambda _e: self.refrescar())
        ctk.CTkButton(barra, text="Buscar", width=75, command=self.refrescar).grid(row=0, column=2)

    def consultar(self, funcion, *args):
        """Ejecuta una consulta; si falla muestra el error y devuelve None."""
        try:
            return funcion(*args)
        except db.DatabaseError as exc:
            mostrar_error(exc)
            return None

    def ejecutar(self, funcion, *args) -> bool:
        """Ejecuta un cambio en la base de datos y refresca la lista."""
        try:
            funcion(*args)
        except db.DatabaseError as exc:
            mostrar_error(exc)
            return False
        self.refrescar()
        return True

    def limpiar_lista(self):
        for w in self.filas:
            w.destroy()
        self.filas.clear()

    def agregar_fila(self, texto: str, botones=()):
        """Agrega una tarjeta; botones es una lista de (texto, color o None, acción)."""
        f = ctk.CTkFrame(self.caja)
        f.grid(row=len(self.filas), column=0, pady=4, sticky="ew")
        f.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(f, text=texto, justify="left", anchor="w").grid(row=0, column=0, padx=10, pady=6, sticky="w")
        if botones:
            acciones = ctk.CTkFrame(f, fg_color="transparent")
            acciones.grid(row=1, column=0, padx=8, pady=(0, 6), sticky="e")
            for nombre, color, accion in botones:
                extra = {"fg_color": color} if color else {}
                ctk.CTkButton(acciones, text=nombre, width=85, command=accion, **extra).pack(side="left", padx=2)
        self.filas.append(f)

    def sin_registros(self, texto: str = "No hay registros."):
        etiqueta = ctk.CTkLabel(self.caja, text=texto)
        etiqueta.grid(row=0, column=0, pady=20)
        self.filas.append(etiqueta)

    def al_mostrar(self):
        self.refrescar()


# ----------------------- PACIENTES Y PROFESIONALES --------------------------

class PersonaView(Vista):
    """Base del CRUD de personas (pacientes y profesionales)."""

    NOMBRE = ""
    CAMPO_ID = ""

    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self.id_editando = None
        izq, barra = self.paneles(f"Nuevo {self.NOMBRE}")

        campos = {
            "nombres": ("Nombres *", 60, None),
            "apellidos": ("Apellidos *", 60, None),
            "cedula": ("Cédula (11 dígitos)", 11, DIGITOS),
            "telefono": ("Teléfono (10 dígitos)", 10, DIGITOS),
            "correo": ("Correo", 80, None),
        }
        self.inputs = {}
        for fila, (clave, (texto, maximo, permitidos)) in enumerate(campos.items(), start=1):
            e = ctk.CTkEntry(izq, placeholder_text=texto)
            e.grid(row=fila, column=0, padx=12, pady=3, sticky="ew")
            limitar_entrada(e, maximo, permitidos)
            self.inputs[clave] = e
        self.campo_nac = CampoFecha(izq, texto="Fecha de nacimiento", maximo=date.today(),
                                    permitir_vacio=True, empezar_por_anio=True)
        self.campo_nac.grid(row=6, column=0, padx=12, pady=3, sticky="ew")
        self.campos_extra(izq, 7)
        self.botones_formulario(izq, 8)
        self.barra_busqueda(barra, "Buscar nombre, apellido o cédula...")
        self.filtros_extra(barra)
        self.refrescar()

    # Puntos que cada clase hija puede completar
    def campos_extra(self, marco, fila):
        pass

    def filtros_extra(self, barra):
        pass

    def cargar_extra(self, reg):
        pass

    def limpiar(self):
        self.id_editando = None
        self.lbl_titulo.configure(text=f"Nuevo {self.NOMBRE}")
        self.btn_guardar.configure(text="Guardar")
        for e in self.inputs.values():
            e.delete(0, "end")
        self.campo_nac.limpiar()

    def cargar_edicion(self, reg: dict):
        self.limpiar()
        self.id_editando = reg[self.CAMPO_ID]
        self.lbl_titulo.configure(text=f"Editar {self.NOMBRE} #{self.id_editando}")
        self.btn_guardar.configure(text="Actualizar")
        poner_texto(self.inputs["nombres"], reg["Nombres"])
        poner_texto(self.inputs["apellidos"], reg["Apellidos"])
        poner_texto(self.inputs["cedula"], solo_digitos(reg["Cedula"]))
        poner_texto(self.inputs["telefono"], solo_digitos(reg["Telefono"]))
        poner_texto(self.inputs["correo"], reg["Correo"])
        self.campo_nac.poner(reg["Fecha_de_nacimiento"])
        self.cargar_extra(reg)

    def guardar(self):
        d = {k: v.get().strip() for k, v in self.inputs.items()}
        if not d["nombres"] or not d["apellidos"]:
            avisar("Nombres y Apellidos son obligatorios.")
            return
        error = error_en_contacto(d)
        if error:
            avisar(error)
            return
        datos = [d["nombres"], d["apellidos"], d["cedula"], d["telefono"], d["correo"], self.campo_nac.obtener()]
        if self.guardar_en_bd(datos):
            self.limpiar()
            messagebox.showinfo("Listo", f"{self.NOMBRE} guardado.")

    def borrar(self, reg: dict):
        nombre = f"{reg['Nombres']} {reg['Apellidos']}"
        if not messagebox.askyesno("Confirmar", f"¿Eliminar definitivamente a {nombre}?"):
            return
        try:
            self.eliminar_en_bd(reg[self.CAMPO_ID])
        except db.DatabaseError as exc:
            if es_error_de_relacion(exc):
                self.no_se_puede_borrar(reg, nombre)
            else:
                mostrar_error(exc)
            return
        if self.id_editando == reg[self.CAMPO_ID]:
            self.limpiar()
        self.refrescar()

    def refrescar(self):
        self.limpiar_lista()
        registros = self.consultar(self.listar)
        if registros is None:
            return
        for reg in registros:
            self.agregar_fila(self.texto_fila(reg), self.botones_fila(reg))
        if not registros:
            self.sin_registros()

    def texto_fila(self, reg):
        return (
            f"#{reg[self.CAMPO_ID]} — {reg['Apellidos']}, {reg['Nombres']}\n"
            f"Cédula: {reg['Cedula'] or '-'} | Tel: {reg['Telefono'] or '-'}\n"
            f"Correo: {reg['Correo'] or '-'}"
        )

    def botones_fila(self, reg):
        return [
            ("Editar", None, lambda: self.cargar_edicion(reg)),
            ("Borrar", ROJO, lambda: self.borrar(reg)),
        ]


class PacientesView(PersonaView):
    NOMBRE = "Paciente"
    CAMPO_ID = "ID_paciente"

    def listar(self):
        return db.get_pacientes(self.txt_buscar.get())

    def guardar_en_bd(self, datos):
        if self.id_editando is None:
            return self.ejecutar(db.crear_paciente, *datos)
        return self.ejecutar(db.actualizar_paciente, self.id_editando, *datos)

    def eliminar_en_bd(self, id_paciente):
        db.eliminar_paciente(id_paciente)

    def no_se_puede_borrar(self, reg, nombre):
        messagebox.showerror(
            "No se puede eliminar",
            f"{nombre} tiene citas o facturas asociadas.\n"
            "Se puede eliminar si se borran sus citas y nunca se le ha facturado.",
        )


class ProfesionalesView(PersonaView):
    NOMBRE = "Profesional"
    CAMPO_ID = "ID_profesional"

    def campos_extra(self, marco, fila):
        caja = ctk.CTkFrame(marco, fg_color="transparent")
        caja.grid(row=fila, column=0, padx=12, pady=3, sticky="ew")
        caja.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(caja, text="Comisión %").grid(row=0, column=0, padx=(0, 8))
        self.txt_comision = ctk.CTkEntry(caja)
        self.txt_comision.grid(row=0, column=1, sticky="ew")
        self.txt_comision.insert(0, "30")
        limitar_entrada(self.txt_comision, 6, DIGITOS + ".")

    def filtros_extra(self, barra):
        self.chk_activos = ctk.CTkCheckBox(barra, text="Solo activos", command=self.refrescar)
        self.chk_activos.select()
        self.chk_activos.grid(row=0, column=1, padx=(0, 6))

    def limpiar(self):
        super().limpiar()
        poner_texto(self.txt_comision, "30")

    def cargar_extra(self, reg):
        poner_texto(self.txt_comision, reg["Porcentaje_de_comision"])

    def listar(self):
        registros = db.get_profesionales(bool(self.chk_activos.get()))
        q = self.txt_buscar.get().strip().lower()
        return [
            r for r in registros
            if q in f"{r['Nombres']} {r['Apellidos']} {r['Cedula'] or ''}".lower()
        ]

    def guardar_en_bd(self, datos):
        try:
            comision = leer_numero(self.txt_comision.get(), 0, 100)
        except ValueError:
            avisar("La comisión debe ser un número entre 0 y 100.")
            return False
        if self.id_editando is None:
            return self.ejecutar(db.crear_profesional, *datos, comision)
        return self.ejecutar(db.actualizar_profesional, self.id_editando, *datos, comision)

    def eliminar_en_bd(self, id_profesional):
        db.eliminar_profesional(id_profesional)

    def no_se_puede_borrar(self, reg, nombre):
        motivo = f"{nombre} tiene citas o servicios registrados, por eso no se puede borrar."
        if not reg["Activo"]:
            messagebox.showinfo("No se puede eliminar", f"{motivo}\nYa está inactivo.")
        elif messagebox.askyesno(
            "No se puede eliminar",
            f"{motivo}\n\n¿Quieres desactivarlo? No aparecerá en citas nuevas y se conserva su historial.",
        ):
            self.alternar_activo(reg)

    def alternar_activo(self, reg):
        self.ejecutar(db.set_profesional_activo, reg["ID_profesional"], not reg["Activo"])

    def texto_fila(self, reg):
        estado = "Activo" if reg["Activo"] else "Inactivo"
        return f"{super().texto_fila(reg)}\n{estado} | Comisión: {reg['Porcentaje_de_comision']}%"

    def botones_fila(self, reg):
        editar, borrar = super().botones_fila(reg)
        alternar = ("Desactivar" if reg["Activo"] else "Activar", GRIS, lambda: self.alternar_activo(reg))
        return [editar, alternar, borrar]


# --------------------------------- SERVICIOS --------------------------------

class ServiciosView(Vista):
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self.id_editando = None
        izq, barra = self.paneles("Nuevo Servicio")

        self.txt_nombre = ctk.CTkEntry(izq, placeholder_text="Nombre del servicio *")
        self.txt_nombre.grid(row=1, column=0, padx=12, pady=4, sticky="ew")
        self.txt_precio = ctk.CTkEntry(izq, placeholder_text="Precio (ej. 1500.00) *")
        self.txt_precio.grid(row=2, column=0, padx=12, pady=4, sticky="ew")
        limitar_entrada(self.txt_nombre, 80)
        limitar_entrada(self.txt_precio, 11, DIGITOS + ".")
        self.chk_disponible = ctk.CTkCheckBox(izq, text="Disponible")
        self.chk_disponible.select()
        self.chk_disponible.grid(row=3, column=0, padx=12, pady=8, sticky="w")
        self.botones_formulario(izq, 4)

        self.barra_busqueda(barra, "Buscar servicio...")
        self.chk_solo_disp = ctk.CTkCheckBox(barra, text="Solo disponibles", command=self.refrescar)
        self.chk_solo_disp.grid(row=0, column=1, padx=(0, 6))
        self.refrescar()

    def limpiar(self):
        self.id_editando = None
        self.lbl_titulo.configure(text="Nuevo Servicio")
        self.btn_guardar.configure(text="Guardar")
        self.txt_nombre.delete(0, "end")
        self.txt_precio.delete(0, "end")
        self.chk_disponible.select()

    def cargar_edicion(self, s: dict):
        self.limpiar()
        self.id_editando = s["ID_servicio"]
        self.lbl_titulo.configure(text=f"Editar Servicio #{self.id_editando}")
        self.btn_guardar.configure(text="Actualizar")
        poner_texto(self.txt_nombre, s["Nombre"])
        poner_texto(self.txt_precio, s["Precio"])
        if not s["Disponible"]:
            self.chk_disponible.deselect()

    def guardar(self):
        nombre = self.txt_nombre.get().strip()
        if not nombre:
            avisar("El nombre es obligatorio.")
            return
        try:
            precio = leer_numero(self.txt_precio.get(), 0.01, PRECIO_MAXIMO)
        except ValueError:
            avisar("Escribe un precio mayor que 0.")
            return
        disponible = bool(self.chk_disponible.get())
        if self.id_editando is None:
            ok = self.ejecutar(db.crear_servicio, nombre, precio, disponible)
        else:
            ok = self.ejecutar(db.actualizar_servicio, self.id_editando, nombre, precio, disponible)
        if ok:
            self.limpiar()
            messagebox.showinfo("Listo", "Servicio guardado.")

    def alternar_disponible(self, s: dict):
        self.ejecutar(db.actualizar_servicio, s["ID_servicio"], s["Nombre"], s["Precio"], not s["Disponible"])

    def borrar(self, s: dict):
        if not messagebox.askyesno("Confirmar", f"¿Eliminar el servicio '{s['Nombre']}'?"):
            return
        try:
            db.eliminar_servicio(s["ID_servicio"])
        except db.DatabaseError as exc:
            if not es_error_de_relacion(exc):
                mostrar_error(exc)
            elif not s["Disponible"]:
                messagebox.showinfo("No se puede eliminar", "El servicio tiene historial. Ya no está disponible.")
            elif messagebox.askyesno(
                "No se puede eliminar",
                "El servicio ya se usó en citas.\n\n¿Quieres marcarlo como no disponible?",
            ):
                self.alternar_disponible(s)
            return
        if self.id_editando == s["ID_servicio"]:
            self.limpiar()
        self.refrescar()

    def refrescar(self):
        self.limpiar_lista()
        servicios = self.consultar(db.get_servicios, bool(self.chk_solo_disp.get()))
        if servicios is None:
            return
        q = self.txt_buscar.get().strip().lower()
        servicios = [s for s in servicios if q in s["Nombre"].lower()]
        for s in servicios:
            disponible = "Disponible" if s["Disponible"] else "No disponible"
            self.agregar_fila(
                f"#{s['ID_servicio']} — {s['Nombre']}  |  {dinero(s['Precio'])}  [{disponible}]",
                [
                    ("Editar", None, lambda x=s: self.cargar_edicion(x)),
                    ("Desactivar" if s["Disponible"] else "Activar", GRIS,
                     lambda x=s: self.alternar_disponible(x)),
                    ("Borrar", ROJO, lambda x=s: self.borrar(x)),
                ],
            )
        if not servicios:
            self.sin_registros()


# ----------------------------------- CITAS ----------------------------------

class CitasView(Vista):
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self.editando = None
        self.pacientes_map = {}
        self.profesionales_map = {}
        izq, barra = self.paneles("Agendar Cita")

        ctk.CTkLabel(izq, text="Paciente *").grid(row=1, column=0, padx=12, sticky="w")
        self.cmb_pac = ctk.CTkComboBox(izq, values=[], state="readonly")
        self.cmb_pac.grid(row=2, column=0, padx=12, pady=(0, 6), sticky="ew")
        ctk.CTkLabel(izq, text="Profesional *").grid(row=3, column=0, padx=12, sticky="w")
        self.cmb_prof = ctk.CTkComboBox(izq, values=[], state="readonly")
        self.cmb_prof.grid(row=4, column=0, padx=12, pady=(0, 6), sticky="ew")

        ctk.CTkLabel(izq, text="Fecha y hora *").grid(row=5, column=0, padx=12, sticky="w")
        momento = ctk.CTkFrame(izq, fg_color="transparent")
        momento.grid(row=6, column=0, padx=12, pady=(0, 6), sticky="ew")
        momento.grid_columnconfigure((0, 1), weight=1)
        self.campo_fecha = CampoFecha(momento, texto="Fecha", minimo=date.today())
        self.campo_fecha.grid(row=0, column=0, padx=(0, 4), sticky="ew")
        self.campo_hora = CampoHora(momento, texto="Hora")
        self.campo_hora.grid(row=0, column=1, padx=(4, 0), sticky="ew")

        ctk.CTkLabel(izq, text="Comentario").grid(row=7, column=0, padx=12, sticky="w")
        self.txt_com = ctk.CTkEntry(izq, placeholder_text="Motivo o nota")
        self.txt_com.grid(row=8, column=0, padx=12, pady=(0, 6), sticky="ew")
        limitar_entrada(self.txt_com, 500)
        self.botones_formulario(izq, 9)

        ctk.CTkLabel(barra, text="Estado:").pack(side="left", padx=(0, 6))
        self.cmb_estado = ctk.CTkComboBox(
            barra, values=["Todas", "Programada", "Atendida", "Cancelada"], state="readonly",
            width=140, command=lambda _v: self.refrescar())
        self.cmb_estado.set("Todas")
        self.cmb_estado.pack(side="left")
        self.chk_papelera = ctk.CTkCheckBox(barra, text="Ver papelera", command=self.refrescar)
        self.chk_papelera.pack(side="left", padx=12)
        ctk.CTkButton(barra, text="Refrescar", width=85, command=self.refrescar).pack(side="right")
        self.al_mostrar()

    def recargar_combos(self):
        pacientes = self.consultar(db.get_pacientes)
        profesionales = self.consultar(db.get_profesionales, True)
        if pacientes is None or profesionales is None:
            return
        self.pacientes_map = {etiqueta_persona(p, "ID_paciente"): p["ID_paciente"] for p in pacientes}
        self.profesionales_map = {
            etiqueta_persona(p, "ID_profesional"): p["ID_profesional"] for p in profesionales
        }
        llenar_combo(self.cmb_pac, list(self.pacientes_map), "Sin pacientes")
        llenar_combo(self.cmb_prof, list(self.profesionales_map), "Sin profesionales activos")

    def al_mostrar(self):
        self.recargar_combos()
        self.refrescar()

    def limpiar(self):
        self.editando = None
        self.lbl_titulo.configure(text="Agendar Cita")
        self.btn_guardar.configure(text="Guardar")
        self.campo_fecha.limpiar()
        self.campo_hora.limpiar()
        self.txt_com.delete(0, "end")

    def cargar_edicion(self, c: dict):
        self.limpiar()
        self.recargar_combos()
        self.editando = c
        self.lbl_titulo.configure(text=f"Editar Cita #{c['ID_cita']}")
        self.btn_guardar.configure(text="Actualizar")
        for combo, mapa, id_actual, nombre in (
            (self.cmb_pac, self.pacientes_map, c["ID_paciente"], c["Paciente"]),
            (self.cmb_prof, self.profesionales_map, c["ID_profesional"], c["Profesional"]),
        ):
            clave = next((k for k, v in mapa.items() if v == id_actual), None)
            if clave is None:  # por ejemplo, un profesional que ahora está inactivo
                clave = f"{id_actual} - {nombre}"
                mapa[clave] = id_actual
                combo.configure(values=list(mapa))
            combo.set(clave)
        texto = str(c["Fecha_y_hora"])
        self.campo_fecha.poner(texto[:10])
        self.campo_hora.poner(texto[11:16])
        poner_texto(self.txt_com, c["Comentario"])

    def guardar(self):
        id_pac = self.pacientes_map.get(self.cmb_pac.get())
        id_prof = self.profesionales_map.get(self.cmb_prof.get())
        fecha, hora = self.campo_fecha.obtener(), self.campo_hora.obtener()
        if not id_pac or not id_prof or not fecha or not hora:
            avisar("Selecciona paciente, profesional, fecha y hora.")
            return
        momento = f"{fecha} {hora}:00"
        sin_cambio_de_hora = (
            self.editando is not None and str(self.editando["Fecha_y_hora"])[:16] == momento[:16])
        if not sin_cambio_de_hora and datetime.fromisoformat(momento) < datetime.now():
            avisar("La fecha y hora de la cita ya pasaron.")
            return
        datos = (id_pac, id_prof, momento, self.txt_com.get())
        if self.editando is None:
            ok = self.ejecutar(db.crear_cita, *datos)
        else:
            ok = self.ejecutar(db.actualizar_cita, self.editando["ID_cita"], *datos)
        if ok:
            self.limpiar()
            messagebox.showinfo("Listo", "Cita guardada.")

    def soltar_edicion(self, id_cita):
        if self.editando and self.editando["ID_cita"] == id_cita:
            self.limpiar()

    def cambiar_estado(self, id_cita: int, estado: str):
        if self.ejecutar(db.actualizar_estado_cita, id_cita, estado):
            self.soltar_edicion(id_cita)

    def alternar_papelera(self, c: dict):
        if self.ejecutar(db.set_cita_activa, c["ID_cita"], not c["Activo"]):
            self.soltar_edicion(c["ID_cita"])

    def borrar(self, c: dict):
        if c["Facturada"]:
            avisar("Esta cita tiene facturas y se conserva como historial.\nPuedes enviarla a la papelera.")
            return
        pregunta = (f"¿Borrar definitivamente la cita #{c['ID_cita']} de {c['Paciente']}?\n"
                    "También se borran los servicios registrados en ella.")
        if messagebox.askyesno("Confirmar", pregunta) and self.ejecutar(db.eliminar_cita, c["ID_cita"]):
            self.soltar_edicion(c["ID_cita"])

    def refrescar(self):
        self.limpiar_lista()
        citas = self.consultar(db.get_citas, bool(self.chk_papelera.get()))
        if citas is None:
            return
        estado = self.cmb_estado.get()
        citas = [c for c in citas if estado == "Todas" or c["Estado"] == estado]
        for c in citas:
            self.agregar_fila(self.texto_fila(c), self.botones_fila(c))
        if not citas:
            self.sin_registros("No hay citas para mostrar.")

    def texto_fila(self, c):
        situacion = "Activa"
        if not c["Activo"]:
            situacion = "Papelera"
            if c["Facturada"]:
                situacion += ", se conserva por tener factura"
            elif c["Fecha_eliminacion"]:
                borrada = datetime.fromisoformat(str(c["Fecha_eliminacion"])[:19])
                restantes = max(0, DIAS_PAPELERA - (datetime.now() - borrada).days)
                situacion += f", se borra en {restantes} días"
        return (
            f"Cita #{c['ID_cita']} — {str(c['Fecha_y_hora'])[:16]}  [{c['Estado']} | {situacion}]\n"
            f"Paciente: {c['Paciente']}  |  Prof.: {c['Profesional']}\n"
            f"Nota: {c['Comentario'] or '-'}"
        )

    def botones_fila(self, c):
        cid = c["ID_cita"]
        botones = []
        if c["Activo"]:
            if c["Estado"] == "Programada":
                botones += [
                    ("Editar", None, lambda: self.cargar_edicion(c)),
                    ("Atendida", None, lambda: self.cambiar_estado(cid, "Atendida")),
                    ("Cancelar", NARANJA, lambda: self.cambiar_estado(cid, "Cancelada")),
                ]
            else:
                botones.append(("Reabrir", NARANJA, lambda: self.cambiar_estado(cid, "Programada")))
        botones += [
            ("Papelera" if c["Activo"] else "Restaurar", GRIS, lambda: self.alternar_papelera(c)),
            ("Borrar", ROJO, lambda: self.borrar(c)),
        ]
        return botones


# ------------------------------- FACTURACION --------------------------------

class FacturacionView(Vista):
    """Registra los servicios de una cita atendida y genera su factura."""

    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self.citas_map = {}
        self.servicios_map = {}
        izq, barra = self.paneles("Servicios y Facturación")

        ctk.CTkLabel(izq, text="Cita atendida *").grid(row=1, column=0, padx=12, sticky="w")
        self.cmb_cita = ctk.CTkComboBox(izq, values=[], state="readonly", command=lambda _v: self.refrescar())
        self.cmb_cita.grid(row=2, column=0, padx=12, pady=(0, 6), sticky="ew")
        ctk.CTkLabel(izq, text="Servicio *").grid(row=3, column=0, padx=12, sticky="w")
        self.cmb_serv = ctk.CTkComboBox(izq, values=[], state="readonly", command=self.autocompletar_precio)
        self.cmb_serv.grid(row=4, column=0, padx=12, pady=(0, 6), sticky="ew")
        ctk.CTkLabel(izq, text="Precio cobrado *").grid(row=5, column=0, padx=12, sticky="w")
        self.txt_precio = ctk.CTkEntry(izq)
        self.txt_precio.grid(row=6, column=0, padx=12, pady=(0, 6), sticky="ew")
        self.txt_com = ctk.CTkEntry(izq, placeholder_text="Comentario")
        self.txt_com.grid(row=7, column=0, padx=12, pady=4, sticky="ew")
        limitar_entrada(self.txt_precio, 11, DIGITOS + ".")
        limitar_entrada(self.txt_com, 500)
        ctk.CTkButton(izq, text="Registrar Servicio", command=self.registrar).grid(
            row=8, column=0, padx=12, pady=8, sticky="ew")

        ctk.CTkLabel(izq, text="La factura queda como:").grid(row=9, column=0, padx=12, pady=(14, 0), sticky="w")
        self.cmb_estado = ctk.CTkComboBox(izq, values=["Pagada", "Pendiente"], state="readonly")
        self.cmb_estado.set("Pagada")
        self.cmb_estado.grid(row=10, column=0, padx=12, pady=(0, 6), sticky="ew")
        ctk.CTkButton(izq, text="Generar Factura", command=self.generar).grid(
            row=11, column=0, padx=12, pady=8, sticky="ew")

        self.lbl_total = ctk.CTkLabel(barra, text="", font=("Arial", 14, "bold"))
        self.lbl_total.pack(side="left")
        self.al_mostrar()

    def al_mostrar(self):
        citas = self.consultar(db.get_citas, False)
        servicios = self.consultar(db.get_servicios, True)
        profesionales = self.consultar(db.get_profesionales, False)
        if citas is None or servicios is None or profesionales is None:
            return
        comisiones = {p["ID_profesional"]: float(p["Porcentaje_de_comision"] or 0) for p in profesionales}
        self.citas_map = {
            f"Cita #{c['ID_cita']} — {c['Paciente']} ({str(c['Fecha_y_hora'])[:10]})":
                {**c, "comision": comisiones.get(c["ID_profesional"], 0.0)}
            for c in citas if c["Estado"] == "Atendida"
        }
        self.servicios_map = {f"{s['Nombre']} ({dinero(s['Precio'])})": s for s in servicios}
        llenar_combo(self.cmb_cita, list(self.citas_map), "Sin citas atendidas")
        llenar_combo(self.cmb_serv, list(self.servicios_map), "Sin servicios disponibles")
        self.autocompletar_precio(self.cmb_serv.get())
        self.refrescar()

    def autocompletar_precio(self, seleccion: str):
        servicio = self.servicios_map.get(seleccion)
        poner_texto(self.txt_precio, servicio["Precio"] if servicio else "")

    def refrescar(self):
        self.limpiar_lista()
        self.lbl_total.configure(text=f"Pendiente de facturar: {dinero(0)}")
        cita = self.citas_map.get(self.cmb_cita.get())
        if not cita:
            self.sin_registros("Marca una cita como 'Atendida' en la pestaña Citas.")
            return
        realizados = self.consultar(db.get_servicios_realizados, cita["ID_cita"])
        if realizados is None:
            return
        pendiente = sum(float(r["Precio_cobrado"]) for r in realizados if not r["Facturado"])
        self.lbl_total.configure(text=f"Pendiente de facturar: {dinero(pendiente)}")
        for r in realizados:
            estado = "Facturado" if r["Facturado"] else "Sin facturar"
            botones = [] if r["Facturado"] else [("Quitar", ROJO, lambda x=r: self.quitar(x))]
            self.agregar_fila(
                f"{r['Servicio']} — {dinero(r['Precio_cobrado'])}  [{estado}]\nNota: {r['Comentario'] or '-'}",
                botones,
            )
        if not realizados:
            self.sin_registros("Esta cita todavía no tiene servicios.")

    def registrar(self):
        cita = self.citas_map.get(self.cmb_cita.get())
        servicio = self.servicios_map.get(self.cmb_serv.get())
        if not cita or not servicio:
            avisar("Selecciona una cita atendida y un servicio.")
            return
        try:
            precio = leer_numero(self.txt_precio.get(), 0, PRECIO_MAXIMO)
        except ValueError:
            avisar("Precio inválido.")
            return
        if self.ejecutar(db.registrar_servicio_realizado, cita["ID_cita"], servicio["ID_servicio"],
                         cita["ID_profesional"], precio, cita["comision"], self.txt_com.get()):
            self.txt_com.delete(0, "end")

    def quitar(self, r: dict):
        if messagebox.askyesno("Confirmar", f"¿Quitar el servicio '{r['Servicio']}' de la cita?"):
            self.ejecutar(db.quitar_servicio_realizado, r["ID_Servicios_realizados"])

    def generar(self):
        cita = self.citas_map.get(self.cmb_cita.get())
        if not cita:
            avisar("Selecciona una cita atendida.")
            return
        try:
            factura = db.generar_factura_cita(cita["ID_cita"], self.cmb_estado.get())
        except db.DatabaseError as exc:
            mostrar_error(exc)
            return
        self.refrescar()
        detalle = (
            f"Factura #{factura['ID_Factura']}\nTotal: {dinero(factura['Total'])}\nEstado: {factura['Estado']}"
            if factura else "Factura creada."
        )
        messagebox.showinfo("Factura generada", detalle)


# --------------------------------- FACTURAS ---------------------------------

class FacturasView(Vista):
    """Historial de facturas: ver detalle, cobrar y anular."""

    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        barra = ctk.CTkFrame(self)
        barra.grid(row=0, column=0, padx=10, pady=(10, 5), sticky="ew")
        self.txt_buscar = ctk.CTkEntry(barra, placeholder_text="Buscar por paciente...", width=300)
        self.txt_buscar.pack(side="left", padx=10, pady=8)
        self.txt_buscar.bind("<Return>", lambda _e: self.refrescar())
        self.cmb_estado = ctk.CTkComboBox(
            barra, values=["Todas", "Pendiente", "Pagada", "Anulada"], state="readonly",
            command=lambda _v: self.refrescar())
        self.cmb_estado.set("Todas")
        self.cmb_estado.pack(side="left", padx=4)
        ctk.CTkButton(barra, text="Buscar", width=85, command=self.refrescar).pack(side="left", padx=8)
        self.caja = ctk.CTkScrollableFrame(self)
        self.caja.grid(row=1, column=0, padx=10, pady=(0, 10), sticky="nsew")
        self.caja.grid_columnconfigure(0, weight=1)
        self.refrescar()

    def refrescar(self):
        self.limpiar_lista()
        estado = self.cmb_estado.get()
        facturas = self.consultar(
            db.get_facturas, None if estado == "Todas" else estado, self.txt_buscar.get())
        if facturas is None:
            return
        for f in facturas:
            botones = [("Ver", None, lambda x=f: self.ver(x))]
            if f["Estado"] == "Pendiente":
                botones.append(("Cobrar", None, lambda x=f: self.cambiar(x, "Pagada")))
            if f["Estado"] != "Anulada":
                botones.append(("Anular", ROJO, lambda x=f: self.cambiar(x, "Anulada")))
            self.agregar_fila(
                f"Factura #{f['ID_Factura']} — {str(f['Fecha_factura'])[:16]}  [{f['Estado']}]\n"
                f"Paciente: {f['Paciente']}  |  Total: {dinero(f['Total'])}",
                botones,
            )
        if not facturas:
            self.sin_registros("No hay facturas.")

    def ver(self, f: dict):
        lineas = self.consultar(db.get_detalle_factura, f["ID_Factura"])
        if lineas is None:
            return
        detalle = "\n".join(
            f"• {x['Servicio']} ({x['Profesional']}): {dinero(x['Precio_aplicado'])}" for x in lineas)
        messagebox.showinfo(
            f"Factura #{f['ID_Factura']}",
            f"Paciente: {f['Paciente']}\nFecha: {str(f['Fecha_factura'])[:16]}\nEstado: {f['Estado']}\n\n"
            f"{detalle}\n\nTOTAL: {dinero(f['Total'])}",
        )

    def cambiar(self, f: dict, estado: str):
        accion = "cobrar" if estado == "Pagada" else "anular"
        if messagebox.askyesno("Confirmar", f"¿Quieres {accion} la factura #{f['ID_Factura']}?"):
            self.ejecutar(db.cambiar_estado_factura, f["ID_Factura"], estado)


# --------------------------------- GANANCIAS --------------------------------

class GananciasView(Vista):
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self.prof_map = {}
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        filtros = ctk.CTkFrame(self)
        filtros.grid(row=0, column=0, padx=10, pady=(10, 5), sticky="ew")
        ctk.CTkLabel(filtros, text="Profesional:").pack(side="left", padx=(10, 4), pady=8)
        self.cmb_prof = ctk.CTkComboBox(filtros, values=[], width=220, state="readonly",
                                        command=lambda _v: self.refrescar())
        self.cmb_prof.pack(side="left", padx=4)
        ctk.CTkLabel(filtros, text="Desde:").pack(side="left", padx=(10, 4))
        self.campo_ini = CampoFecha(filtros, width=150)
        self.campo_ini.poner(date(date.today().year, 1, 1))
        self.campo_ini.pack(side="left", padx=4)
        ctk.CTkLabel(filtros, text="Hasta:").pack(side="left", padx=(8, 4))
        self.campo_fin = CampoFecha(filtros, width=150)
        self.campo_fin.poner(date(date.today().year, 12, 31))
        self.campo_fin.pack(side="left", padx=4)
        ctk.CTkButton(filtros, text="Calcular", command=self.refrescar).pack(side="left", padx=10)

        self.lbl_resumen = ctk.CTkLabel(self, text="", font=("Arial", 14, "bold"))
        self.lbl_resumen.grid(row=1, column=0, padx=12, pady=6, sticky="w")
        self.caja = ctk.CTkScrollableFrame(self)
        self.caja.grid(row=2, column=0, padx=10, pady=(0, 10), sticky="nsew")
        self.caja.grid_columnconfigure(0, weight=1)
        self.al_mostrar()

    def al_mostrar(self):
        profesionales = self.consultar(db.get_profesionales, False)
        if profesionales is None:
            return
        self.prof_map = {etiqueta_persona(p, "ID_profesional"): p["ID_profesional"] for p in profesionales}
        llenar_combo(self.cmb_prof, list(self.prof_map), "Sin profesionales")
        self.refrescar()

    def mostrar_resumen(self, cantidad=0, facturado=0, pagar=0):
        self.lbl_resumen.configure(text=(
            f"Servicios cobrados: {cantidad}  |  Total facturado pagado: {dinero(facturado)}  |  "
            f"Total a pagar: {dinero(pagar)}"))

    def refrescar(self):
        self.limpiar_lista()
        self.mostrar_resumen()
        id_prof = self.prof_map.get(self.cmb_prof.get())
        if not id_prof:
            return
        ini, fin = self.campo_ini.obtener(), self.campo_fin.obtener()
        if ini > fin:
            avisar("La fecha 'Desde' no puede ser posterior a 'Hasta'.")
            return
        resumen = self.consultar(db.get_resumen_ganancias_profesional, id_prof, ini, fin)
        detalle = self.consultar(db.get_detalle_ganancias_profesional, id_prof, ini, fin)
        if detalle is None:
            return
        if resumen:
            self.mostrar_resumen(
                resumen["Servicios_Cobrados"], resumen["Total_Facturado_Pagado"], resumen["Total_A_Pagar"])
        for d in detalle:
            self.agregar_fila(
                f"{str(d['Fecha_realizacion'])[:10]} — {d['Servicio']} (Factura #{d['ID_Factura']}) | "
                f"Cobrado: {dinero(d['Monto_Cobrado'])} ({d['Porcentaje_comision']}%) -> "
                f"Ganancia: {dinero(d['Ganancia_Servicio'])}")
        if not detalle:
            self.sin_registros("No hay servicios cobrados en ese período.")


# --- VENTANA PRINCIPAL Y NAVEGACIÓN POR PESTAÑAS (AL FINAL) ---

def main():
    ctk.set_appearance_mode("dark")
    root = ctk.CTk()
    root.title("Clínica Dental — Ricardo Almonte (2019-2079) | SOF-108")
    root.geometry("1150x700")
    root.minsize(1000, 650)

    # Comprueba la conexión una sola vez y limpia las citas vencidas de la papelera
    try:
        db.purgar_papelera()
    except db.DatabaseError as exc:
        root.withdraw()
        messagebox.showerror(
            "No se pudo iniciar",
            "Revisa SERVIDOR en config.py y que hayas ejecutado FinalClinicaDental.sql.\n\n"
            f"{mensaje_error(exc)}",
        )
        root.destroy()
        return

    # Cualquier error inesperado se muestra en pantalla en vez de quedar oculto en la consola
    root.report_callback_exception = lambda _t, exc, _tb: messagebox.showerror("Error inesperado", repr(exc))

    instancias = {}
    tabs = ctk.CTkTabview(root, command=lambda: instancias[tabs.get()].al_mostrar())
    tabs.pack(fill="both", expand=True, padx=10, pady=10)

    vistas = {
        "Pacientes": PacientesView,
        "Profesionales": ProfesionalesView,
        "Servicios": ServiciosView,
        "Citas": CitasView,
        "Facturación": FacturacionView,
        "Facturas": FacturasView,
        "Ganancias": GananciasView,
    }
    for nombre, clase_vista in vistas.items():
        instancias[nombre] = clase_vista(tabs.add(nombre))
        instancias[nombre].pack(fill="both", expand=True)

    root.mainloop()


if __name__ == "__main__":
    main()
