# Selectores de fecha (calendario) y de hora (reloj) para DentalClinicaDB.
# Solo usa customtkinter y la libreria estandar de Python: no hay que instalar nada mas.

import calendar
import math
import tkinter
from datetime import date

import customtkinter as ctk

MESES = [
    "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
    "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre",
]
DIAS = ["Lu", "Ma", "Mi", "Ju", "Vi", "Sa", "Do"]
AZUL = "#1F6AA5"
GRIS = "gray30"


class _Ventana(ctk.CTkToplevel):
    """Ventana emergente modal que aparece junto al boton que la abrio."""

    def __init__(self, ancla, titulo: str):
        super().__init__(ancla.winfo_toplevel())
        self.title(titulo)
        self.resizable(False, False)
        self.transient(ancla.winfo_toplevel())
        x = ancla.winfo_rootx()
        y = ancla.winfo_rooty() + ancla.winfo_height() + 4
        # Evita que la ventana quede fuera de la pantalla
        x = max(0, min(x, self.winfo_screenwidth() - 420))
        y = max(0, min(y, self.winfo_screenheight() - 560))
        self.geometry(f"+{x}+{y}")
        self.bind("<Escape>", lambda _e: self.destroy())
        # CTkToplevel necesita un instante antes de poder tomar el foco (Windows)
        self.after(150, self._enfocar)

    def _enfocar(self):
        if not self.winfo_exists():
            return
        self.lift()
        self.focus_force()
        try:
            self.grab_set()
        except tkinter.TclError:
            pass


class VentanaCalendario(_Ventana):
    """Calendario con tres niveles: anios -> meses -> dias."""

    def __init__(self, ancla, al_elegir, inicial=None, minimo=None, maximo=None,
                 permitir_vacio=False, empezar_por_anio=False):
        super().__init__(ancla, "Seleccionar fecha")
        self.al_elegir = al_elegir
        self.minimo = minimo or date(1900, 1, 1)
        self.maximo = maximo or date(date.today().year + 5, 12, 31)
        self.seleccion = inicial
        base = inicial or min(max(date.today(), self.minimo), self.maximo)
        self.anio, self.mes = base.year, base.month
        self.vista = "anios" if empezar_por_anio and inicial is None else "dias"
        self.pagina_anio = self.anio - 19  # la pagina de anios termina en el anio base

        cab = ctk.CTkFrame(self, fg_color="transparent")
        cab.pack(fill="x", padx=10, pady=(10, 4))
        ctk.CTkButton(cab, text="<", width=36, command=lambda: self._mover(-1)).pack(side="left")
        ctk.CTkButton(cab, text=">", width=36, command=lambda: self._mover(1)).pack(side="right")
        self.btn_titulo = ctk.CTkButton(cab, text="", fg_color=GRIS, command=self._subir_nivel)
        self.btn_titulo.pack(side="left", fill="x", expand=True, padx=6)

        self.cuerpo = ctk.CTkFrame(self)
        self.cuerpo.pack(padx=10, pady=4)

        if permitir_vacio:
            ctk.CTkButton(self, text="Dejar sin fecha", fg_color=GRIS,
                          command=lambda: self._terminar(None)).pack(fill="x", padx=10, pady=(4, 10))
        else:
            ctk.CTkLabel(self, text="", height=6).pack()
        self._dibujar()

    # ---- navegacion ----
    def _mover(self, paso: int):
        if self.vista == "dias":
            total = self.anio * 12 + (self.mes - 1) + paso
            anio, mes = divmod(total, 12)
            if (self.minimo.year, self.minimo.month) <= (anio, mes + 1) <= (self.maximo.year, self.maximo.month):
                self.anio, self.mes = anio, mes + 1
        elif self.vista == "meses":
            self.anio = min(max(self.anio + paso, self.minimo.year), self.maximo.year)
        else:
            nueva = self.pagina_anio + paso * 20
            if nueva <= self.maximo.year and nueva + 19 >= self.minimo.year:
                self.pagina_anio = nueva
        self._dibujar()

    def _subir_nivel(self):
        if self.vista == "dias":
            self.vista = "meses"
        elif self.vista == "meses":
            self.vista = "anios"
            self.pagina_anio = self.anio - 12
        self._dibujar()

    def _elegir_anio(self, anio: int):
        self.anio, self.vista = anio, "meses"
        self._dibujar()

    def _elegir_mes(self, mes: int):
        self.mes, self.vista = mes, "dias"
        self._dibujar()

    def _terminar(self, valor):
        self.al_elegir(valor)
        self.destroy()

    # ---- dibujo ----
    def _boton(self, texto, fila, col, ancho, habilitado, marcado, accion):
        ctk.CTkButton(
            self.cuerpo, text=texto, width=ancho, height=32,
            fg_color=AZUL if marcado else GRIS,
            state="normal" if habilitado else "disabled",
            command=accion,
        ).grid(row=fila, column=col, padx=2, pady=2)

    def _dibujar(self):
        for w in self.cuerpo.winfo_children():
            w.destroy()

        if self.vista == "dias":
            self.btn_titulo.configure(text=f"{MESES[self.mes - 1]} {self.anio}")
            for col, nombre in enumerate(DIAS):
                ctk.CTkLabel(self.cuerpo, text=nombre, width=38).grid(row=0, column=col)
            for fila, semana in enumerate(calendar.Calendar(0).monthdayscalendar(self.anio, self.mes), start=1):
                for col, dia in enumerate(semana):
                    if dia == 0:
                        continue
                    f = date(self.anio, self.mes, dia)
                    self._boton(str(dia), fila, col, 38, self.minimo <= f <= self.maximo,
                                f == self.seleccion, lambda x=f: self._terminar(x))

        elif self.vista == "meses":
            self.btn_titulo.configure(text=str(self.anio))
            for i, nombre in enumerate(MESES):
                mes = i + 1
                ok = (self.minimo.year, self.minimo.month) <= (self.anio, mes) <= (self.maximo.year, self.maximo.month)
                self._boton(nombre, i // 3, i % 3, 94, ok, mes == self.mes,
                            lambda m=mes: self._elegir_mes(m))

        else:
            self.btn_titulo.configure(text=f"{self.pagina_anio} - {self.pagina_anio + 19}")
            for i in range(20):
                anio = self.pagina_anio + i
                self._boton(str(anio), i // 4, i % 4, 68, self.minimo.year <= anio <= self.maximo.year,
                            anio == self.anio, lambda a=anio: self._elegir_anio(a))


class VentanaReloj(_Ventana):
    """Reloj circular: primero se toca la hora y luego los minutos (de 5 en 5)."""

    TAM = 260

    def __init__(self, ancla, al_elegir, inicial: str = ""):
        super().__init__(ancla, "Seleccionar hora")
        self.al_elegir = al_elegir
        h24, minuto = (int(x) for x in (inicial or "09:00").split(":"))
        self.hora = h24 % 12 or 12
        self.minuto = minuto
        self.modo = "hora"

        try:
            self.escala = ctk.ScalingTracker.get_widget_scaling(self)
        except Exception:
            self.escala = 1.0

        cab = ctk.CTkFrame(self, fg_color="transparent")
        cab.pack(padx=10, pady=(10, 4))
        self.btn_hora = ctk.CTkButton(cab, text="", width=70, font=("Arial", 24, "bold"),
                                      command=lambda: self._cambiar_modo("hora"))
        self.btn_hora.pack(side="left")
        ctk.CTkLabel(cab, text=":", font=("Arial", 24, "bold")).pack(side="left", padx=4)
        self.btn_min = ctk.CTkButton(cab, text="", width=70, font=("Arial", 24, "bold"),
                                     command=lambda: self._cambiar_modo("minuto"))
        self.btn_min.pack(side="left")
        self.ampm = ctk.CTkSegmentedButton(cab, values=["AM", "PM"])
        self.ampm.set("PM" if h24 >= 12 else "AM")
        self.ampm.pack(side="left", padx=(10, 0))

        lado = int(self.TAM * self.escala)
        self.lienzo = tkinter.Canvas(self, width=lado, height=lado, bg="#2b2b2b", highlightthickness=0)
        self.lienzo.pack(padx=16, pady=8)
        self.lienzo.bind("<Button-1>", self._tocar)
        self.lienzo.bind("<B1-Motion>", self._tocar)
        self.lienzo.bind("<ButtonRelease-1>", self._soltar)

        pie = ctk.CTkFrame(self, fg_color="transparent")
        pie.pack(fill="x", padx=10, pady=(0, 10))
        pie.grid_columnconfigure((0, 1), weight=1)
        ctk.CTkButton(pie, text="Aceptar", command=self._aceptar).grid(row=0, column=0, padx=4, sticky="ew")
        ctk.CTkButton(pie, text="Cancelar", fg_color=GRIS, command=self.destroy).grid(
            row=0, column=1, padx=4, sticky="ew")
        self._dibujar()

    def _cambiar_modo(self, modo: str):
        self.modo = modo
        self._dibujar()

    def _tocar(self, evento):
        centro = self.TAM * self.escala / 2
        dx, dy = evento.x - centro, evento.y - centro
        angulo = math.degrees(math.atan2(dx, -dy)) % 360  # 0 grados = las 12
        if self.modo == "hora":
            self.hora = round(angulo / 30) % 12 or 12
        else:
            self.minuto = (round(angulo / 30) % 12) * 5
        self._dibujar()

    def _soltar(self, _evento):
        if self.modo == "hora":
            self._cambiar_modo("minuto")

    def _dibujar(self):
        self.btn_hora.configure(text=f"{self.hora:02d}", fg_color=AZUL if self.modo == "hora" else GRIS)
        self.btn_min.configure(text=f"{self.minuto:02d}", fg_color=AZUL if self.modo == "minuto" else GRIS)
        c, e = self.lienzo, self.escala
        c.delete("all")
        centro = self.TAM * e / 2
        c.create_oval(8 * e, 8 * e, (self.TAM - 8) * e, (self.TAM - 8) * e, fill="#1e1e1e", outline="")

        paso = (self.hora % 12) if self.modo == "hora" else self.minuto / 5
        ang = math.radians(paso * 30)
        px, py = centro + 98 * e * math.sin(ang), centro - 98 * e * math.cos(ang)
        c.create_line(centro, centro, px, py, fill=AZUL, width=max(2, int(3 * e)))
        c.create_oval(px - 18 * e, py - 18 * e, px + 18 * e, py + 18 * e, fill=AZUL, outline="")
        c.create_oval(centro - 4 * e, centro - 4 * e, centro + 4 * e, centro + 4 * e, fill=AZUL, outline="")

        for i in range(12):
            a = math.radians(i * 30)
            x, y = centro + 98 * e * math.sin(a), centro - 98 * e * math.cos(a)
            texto = str(i or 12) if self.modo == "hora" else f"{i * 5:02d}"
            c.create_text(x, y, text=texto, fill="white", font=("Arial", -int(15 * e), "bold"))

    def _aceptar(self):
        h24 = self.hora % 12 + (12 if self.ampm.get() == "PM" else 0)
        self.al_elegir(f"{h24:02d}:{self.minuto:02d}")
        self.destroy()


class CampoFecha(ctk.CTkButton):
    """Boton que abre el calendario. obtener() devuelve 'YYYY-MM-DD' o ''."""

    def __init__(self, master, texto="Seleccionar fecha", minimo=None, maximo=None,
                 permitir_vacio=False, empezar_por_anio=False, **kwargs):
        super().__init__(master, text="", command=self._abrir, anchor="w",
                         fg_color=GRIS, hover_color="gray40", **kwargs)
        self.texto_vacio = texto
        self.minimo, self.maximo = minimo, maximo
        self.permitir_vacio = permitir_vacio
        self.empezar_por_anio = empezar_por_anio
        self.valor = None
        self.poner(None)

    def _abrir(self):
        VentanaCalendario(self, self.poner, self.valor, self.minimo, self.maximo,
                          self.permitir_vacio, self.empezar_por_anio)

    def poner(self, valor):
        """Acepta un date, un texto 'YYYY-MM-DD...' o None."""
        if valor and not isinstance(valor, date):
            valor = date.fromisoformat(str(valor)[:10])
        self.valor = valor or None
        texto = self.valor.strftime("%d/%m/%Y") if self.valor else self.texto_vacio
        self.configure(text=f"📅  {texto}")

    def obtener(self) -> str:
        return self.valor.isoformat() if self.valor else ""

    def limpiar(self):
        self.poner(None)


class CampoHora(ctk.CTkButton):
    """Boton que abre el reloj. obtener() devuelve 'HH:MM' (24 horas) o ''."""

    def __init__(self, master, texto="Seleccionar hora", **kwargs):
        super().__init__(master, text="", command=self._abrir, anchor="w",
                         fg_color=GRIS, hover_color="gray40", **kwargs)
        self.texto_vacio = texto
        self.valor = ""
        self.poner("")

    def _abrir(self):
        VentanaReloj(self, self.poner, self.valor)

    def poner(self, valor: str):
        self.valor = valor or ""
        if self.valor:
            h, m = (int(x) for x in self.valor.split(":"))
            texto = f"{h % 12 or 12:02d}:{m:02d} {'PM' if h >= 12 else 'AM'}"
        else:
            texto = self.texto_vacio
        self.configure(text=f"🕒  {texto}")

    def obtener(self) -> str:
        return self.valor

    def limpiar(self):
        self.poner("")
