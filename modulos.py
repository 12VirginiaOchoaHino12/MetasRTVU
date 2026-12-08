"""Opciones: Metas, Resúmenes y Prompts.
Sólo agrega botones debajo del encabezado."""
import json
import os
import re
import tkinter as tk
import uuid
from datetime import date
from tkinter import ttk, messagebox, simpledialog

NUMEROS = [f"{n}\ufe0f\u20e3" for n in range(10)] + ["\U0001F51F"]
PROMPTS_INICIALES = ["Liz Melbi", "Liz Gladys", "Liz Marcelo", "Resúmenes"]

app = {}  # funciones, colores y ventana del main.py


# ---------- datos (un archivo .json por opción) ----------
def leer(ruta):
    if not ruta.exists():
        return []
    with open(ruta, "r", encoding="utf-8") as archivo:
        return json.load(archivo)


def escribir(ruta, datos):
    temporal = ruta.with_name(f"{ruta.stem}.{uuid.uuid4().hex}.tmp")
    with open(temporal, "w", encoding="utf-8") as archivo:
        json.dump(datos, archivo, ensure_ascii=False, indent=4)
    os.replace(temporal, ruta)


def corregir_melbi(texto):
    """Cambia «Melby» por «Melbi» (el nombre correcto es con B chica e I)."""
    def cambiar(m):
        palabra = m.group()
        if palabra.isupper():
            return "MELBI"
        return "melbi" if palabra.islower() else "Melbi"
    return re.sub(r"melby", cambiar, texto, flags=re.IGNORECASE)


def corregir_archivo(ruta):
    """Corrige «Melby» en los datos ya guardados (solo escribe si hay cambios)."""
    try:
        datos = leer(ruta)
        cambiado = False
        for item in datos:
            for campo in ("nombre", "texto", "categoria"):
                if isinstance(item.get(campo), str):
                    nuevo = corregir_melbi(item[campo])
                    if nuevo != item[campo]:
                        item[campo] = nuevo
                        cambiado = True
        if cambiado:
            escribir(ruta, datos)
    except (OSError, ValueError, AttributeError):
        pass


# ---------- pantalla común ----------
class Modulo(tk.Frame):
    def __init__(self, padre, tipo):
        c = app
        super().__init__(padre, bg=c["C_FONDO"])
        self.tipo = tipo
        self.ruta = c["CARPETA"] / {"resumenes": "resumenes.json",
                                    "prompts": "prompts.json"}[tipo]
        self.actual = None      # copia de lo que se abrió
        self.tarea = None
        self.items = []
        self.hoy = date.today().isoformat()

        # Primera vez: los prompts empiezan con las cuatro opciones de siempre
        if tipo == "prompts" and not self.ruta.exists():
            try:
                escribir(self.ruta, [
                    {"id": uuid.uuid4().hex, "nombre": n, "texto": ""}
                    for n in PROMPTS_INICIALES])
            except OSError:
                pass
        corregir_archivo(self.ruta)
        corregir_archivo(self.ruta.with_name("papelera.json"))

        self.columnconfigure(0, weight=1, minsize=300)
        self.columnconfigure(1, weight=3)
        self.rowconfigure(0, weight=1)
        boton = c["crear_boton"]
        tricolor = c["barra_tricolor"]

        # Izquierda: (día), lista y botones
        izq = tk.Frame(self, bg=c["C_FONDO"])
        izq.grid(row=0, column=0, sticky="nsew")
        izq.columnconfigure(0, weight=1)
        izq.rowconfigure(1, weight=1)
        self.grupo_filtro = self.hoy
        if tipo == "resumenes":
            self.filtro = ttk.Combobox(izq, state="readonly",
                                       font=(c["FUENTE"], 10))
            self.filtro.grid(row=0, column=0, sticky="ew", pady=(0, 8))
            self.filtro.bind("<<ComboboxSelected>>", self.cambiar_filtro)
        self.tree = ttk.Treeview(izq, style="Metas.Treeview", show="tree",
                                 selectmode="browse")
        self.tree.grid(row=1, column=0, sticky="nsew")
        self.tree.bind("<<TreeviewSelect>>", self.seleccionar)
        botones = tk.Frame(izq, bg=c["C_FONDO"])
        botones.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        lista = [("＋ Nuevo", self.nuevo, "primario"),
                 ("✎ Renombrar", self.renombrar, "secundario"),
                 ("🗑 Eliminar", self.eliminar, "peligro")]
        for n, (texto, comando, estilo) in enumerate(lista):
            botones.columnconfigure(n, weight=1, uniform="b")
            boton(botones, texto, comando, estilo).grid(
                row=0, column=n, sticky="ew", padx=2, pady=2)

        # Derecha: solo el texto (y el enlace en los resúmenes)
        der = tk.Frame(self, bg=c["C_PANEL"], highlightthickness=1,
                       highlightbackground=c["C_BORDE"])
        der.grid(row=0, column=1, sticky="nsew", padx=(18, 0))
        der.columnconfigure(0, weight=1)

        self.enlace = tk.StringVar()
        fila = 0
        if tipo == "resumenes":
            tk.Label(der, text="Enlace de TikTok", bg=c["C_PANEL"],
                     fg=c["C_AZUL"], font=(c["FUENTE"], 10, "bold")).grid(
                row=fila, column=0, sticky="w", padx=16, pady=(8, 2))
            fila += 1
            caja = tk.Entry(der, textvariable=self.enlace)
            c["estilo_entrada"](caja)
            caja.grid(row=fila, column=0, sticky="ew", padx=16, ipady=4)
            fila += 1
            barra = tk.Frame(der, bg=c["C_PANEL"])
            barra.grid(row=fila, column=0, sticky="ew", padx=16, pady=(8, 4))
            for n, emoji in enumerate(NUMEROS):
                boton(barra, str(n), lambda e=emoji: self.insertar(e + " "),
                      width=2).pack(side="left", padx=1)
            fila += 1

        # Tarjeta de texto, enmarcada con líneas azul / blanco / rojo
        der.rowconfigure(fila, weight=1)
        tarjeta = tk.Frame(der, bg=c["C_PANEL"])
        tarjeta.grid(row=fila, column=0, sticky="nsew", padx=16, pady=(10, 0))
        tarjeta.columnconfigure(1, weight=1)
        tarjeta.rowconfigure(1, weight=1)
        tricolor(tarjeta, True).grid(row=0, column=0, columnspan=4, sticky="ew")
        tricolor(tarjeta, False).grid(row=1, column=0, sticky="ns")
        tricolor(tarjeta, False).grid(row=1, column=3, sticky="ns")
        tricolor(tarjeta, True).grid(row=2, column=0, columnspan=4, sticky="ew")
        self.area = tk.Text(tarjeta, wrap="word", font=(c["FUENTE"], 11),
                            padx=12, pady=10, undo=True, height=5)
        c["estilo_texto"](self.area)
        self.area.config(highlightthickness=0)
        self.area.grid(row=1, column=1, sticky="nsew", padx=(6, 0), pady=6)
        barra_texto = ttk.Scrollbar(tarjeta, orient="vertical",
                                    command=self.area.yview)
        barra_texto.grid(row=1, column=2, sticky="ns", pady=6)
        self.area.config(yscrollcommand=barra_texto.set)
        fila += 1

        abajo = tk.Frame(der, bg=c["C_PANEL"])
        abajo.grid(row=fila, column=0, sticky="ew", padx=16, pady=(8, 0))
        boton(abajo, "Guardar", self.guardar, padx=16).pack(side="left")
        if tipo == "resumenes":
            boton(abajo, "Limpiar", self.limpiar, "peligro",
                  padx=16).pack(side="left", padx=8)
        fila += 1
        c["crear_boton_imagen"](
            der, "⧉   Copiar", self.copiar,
            c["ARCHIVO_FONDO_COPIAR"], c["ALTO_BOTON_COPIAR"]
        ).grid(row=fila, column=0, sticky="ew", padx=16, pady=10)

        self.enlace.trace_add("write", self.programar)
        self.area.bind("<KeyRelease>", self.programar)
        self.cargar()

    # ----- lista -----
    def campo_grupo(self):
        """Los resúmenes se agrupan por día; los prompts van en una sola lista."""
        return "dia" if self.tipo == "resumenes" else None

    def pedir_nombre(self, titulo, inicial=""):
        texto = ("Título del resumen:" if self.tipo == "resumenes"
                 else "Nombre del prompt:")
        nombre = simpledialog.askstring(titulo, texto, initialvalue=inicial,
                                        parent=app["ventana"])
        nombre = (nombre or "").strip()
        return nombre or None

    def cargar(self, elegir=None):
        try:
            todos = leer(self.ruta)
        except (OSError, ValueError) as error:
            messagebox.showerror("Error al leer", f"{self.ruta.name}:\n{error}")
            return
        campo = self.campo_grupo()
        if campo:
            grupos = {i.get(campo, "") for i in todos} - {""}
            opciones = sorted(grupos | {self.hoy, self.grupo_filtro},
                              reverse=True)
            self.filtro.config(values=opciones)
            self.filtro.set(self.grupo_filtro)
            self.items = [i for i in todos if i.get(campo) == self.grupo_filtro]
        else:
            self.items = list(todos)
        ids = [i["id"] for i in self.items]
        elegir = elegir or (self.actual and self.actual["id"])
        if elegir not in ids:
            elegir = ids[0] if ids else None
        self.tree.delete(*self.tree.get_children())
        for item in self.items:
            self.tree.insert("", "end", iid=item["id"],
                             text="  " + (item["nombre"] or "(sin título)"))
        self.mostrar(next((i for i in self.items if i["id"] == elegir), None))
        if elegir:
            self.tree.selection_set(elegir)

    def mostrar(self, item):
        self.actual = None      # evita guardar mientras se rellena
        self.area.config(state="normal")
        self.area.delete("1.0", "end")
        item = dict(item) if item else None
        self.enlace.set(item.get("enlace", "") if item else "")
        if item:
            self.area.insert("1.0", item["texto"])
        else:
            self.area.config(state="disabled")   # pulsa "Nuevo"
        self.area.edit_reset()
        self.actual = item

    def seleccionar(self, event=None):
        elegido = self.tree.selection()
        if not elegido or (self.actual and elegido[0] == self.actual["id"]):
            return
        ident = elegido[0]
        if self.guardar():
            self.cargar(ident)

    def cambiar_filtro(self, event=None):
        nuevo = self.filtro.get()
        if self.guardar():
            self.grupo_filtro = nuevo
            self.cargar()

    # ----- guardar -----
    def datos_en_pantalla(self):
        datos = {"texto": self.area.get("1.0", "end-1c")}
        if self.tipo == "resumenes":
            datos["enlace"] = self.enlace.get()
        return datos

    def programar(self, *args):
        if not self.actual:
            return
        if self.tarea:
            self.after_cancel(self.tarea)
        self.tarea = self.after(1500, self.guardar)

    def guardar(self):
        """Guarda solo este elemento. Devuelve False si no se pudo."""
        if self.tarea:
            self.after_cancel(self.tarea)
            self.tarea = None
        if not self.actual:
            return True
        datos = self.datos_en_pantalla()
        if all(self.actual.get(k, "") == v for k, v in datos.items()):
            return True
        try:
            todos = leer(self.ruta)
            guardado = next((i for i in todos if i["id"] == self.actual["id"]), None)
            if guardado == self.actual:
                guardado.update(datos)
            else:
                # Otra computadora lo cambió: se conservan los dos textos.
                guardado = dict(self.actual, **datos)
                guardado["id"] = uuid.uuid4().hex
                guardado["nombre"] += " (mi copia)"
                todos.append(guardado)
                app["mensaje"]("Otra PC cambió este texto: guardé el tuyo como copia.")
            escribir(self.ruta, todos)
        except (OSError, ValueError) as error:
            messagebox.showerror("Error al guardar", str(error))
            return False
        copia_nueva = guardado["id"] != self.actual["id"]
        self.actual = dict(guardado)
        if copia_nueva:
            self.after_idle(lambda: self.cargar(guardado["id"]))
        elif self.tree.exists(guardado["id"]):
            self.tree.item(guardado["id"],
                           text="  " + (guardado["nombre"] or "(sin título)"))
        return True

    def cambiar_lista(self, funcion):
        """Lee, aplica el cambio y escribe. Devuelve True si salió bien."""
        try:
            todos = leer(self.ruta)
            funcion(todos)
            escribir(self.ruta, todos)
            return True
        except (OSError, ValueError) as error:
            messagebox.showerror("Error al guardar", str(error))
            return False

    # ----- botones -----
    def nuevo(self):
        if not self.guardar():
            return
        nombre = self.pedir_nombre("Nuevo")
        if not nombre:
            return
        item = {"id": uuid.uuid4().hex, "nombre": nombre, "texto": ""}
        if self.tipo == "resumenes":
            item["enlace"] = ""
            item["dia"] = self.grupo_filtro
        if self.cambiar_lista(lambda todos: todos.append(item)):
            self.cargar(item["id"])

    def renombrar(self):
        if not self.actual or not self.guardar():
            return
        ident = self.actual["id"]
        nombre = self.pedir_nombre("Renombrar", self.actual["nombre"])
        if not nombre or nombre == self.actual["nombre"]:
            return

        def cambiar(todos):
            for i in todos:
                if i["id"] == ident:
                    i["nombre"] = nombre

        if self.cambiar_lista(cambiar):
            self.cargar(ident)

    def eliminar(self):
        if not self.actual or not messagebox.askyesno(
                "Eliminar", f"¿Eliminar «{self.actual['nombre']}»?"):
            return
        if not self.guardar():
            return
        ident = self.actual["id"]
        papelera = self.ruta.with_name("papelera.json")

        def quitar(todos):
            eliminados = [i for i in todos if i["id"] == ident]
            escribir(papelera, leer(papelera) + eliminados)
            todos[:] = [i for i in todos if i["id"] != ident]

        if self.cambiar_lista(quitar):
            self.actual = None
            self.cargar()

    def insertar(self, texto):
        if self.actual:
            self.area.insert("insert", texto)
            self.area.focus_set()
            self.programar()

    def limpiar(self):
        if self.actual and messagebox.askyesno("Limpiar", "¿Borrar este texto?"):
            self.area.delete("1.0", "end")   # Ctrl+Z lo recupera
            self.programar()

    def copiar(self):
        if not self.actual:
            return
        texto = self.area.get("1.0", "end-1c")
        app["ventana"].clipboard_clear()
        app["ventana"].clipboard_append(texto)
        app["ventana"].update()
        app["mensaje"]("Texto copiado.")
        self.guardar()

    def revisar_dia(self):
        nuevo = date.today().isoformat()
        if nuevo != self.hoy and self.guardar():
            if self.grupo_filtro == self.hoy:
                self.grupo_filtro = nuevo
            self.hoy = nuevo
            self.cargar()


# ---------- RESÚMENES: 3 opciones fijas, cada día vuelven a su plantilla ----------
_NUM = ["1\ufe0f\u20e3", "2\ufe0f\u20e3", "3\ufe0f\u20e3", "4\ufe0f\u20e3", "5\ufe0f\u20e3", "6\ufe0f\u20e3", "7\ufe0f\u20e3", "8\ufe0f\u20e3", "9\ufe0f\u20e3", "1\ufe0f\u20e30\ufe0f\u20e3"]
_REDES = (
    "\U0001f4f2 *No te quedes afuera de las noticias\u2026 S\u00edguenos en:*\n"
    "*Facebook:* https://tinyurl.com/2t3d2xf2\n"
    "*Instagram:* https://surl.li/wuvntk\n"
    "*TikTok:* https://surl.li/liklmj\n"
    "*WhatsApp:* https://is.gd/D9UhBl"
)


def _plantilla(titulo, descripcion, cantidad):
    items = "".join(f"{n} **\n\n\n" for n in _NUM[:cantidad])
    return f"{titulo}\n\n{descripcion}\n\n{items}{_REDES}"


# Plantillas de fábrica. Si alguien usa "Modificar plantilla", la versión nueva
# se guarda en resumenes.json y reemplaza a esta.
RESUMENES_OPCIONES = [
    {"clave": "Gladys", "emoji": "\U0001f4f0", "nombre": "Gladys", "detalle": "Noticias locales",
     "color": "#F57C00", "tinte": "#FFF1E0",
     "plantilla": _plantilla(
         "\U0001f4f1 TikTok | Noticias locales",
         "\U0001f4f0 RTvU te acerca los acontecimientos m\u00e1s relevantes de nuestra "
         "ciudad y el departamento, en un formato \u00e1gil y din\u00e1mico.", 10)},
    {"clave": "Melby", "emoji": "\U0001f4e9", "nombre": "Melby", "detalle": "Noticias universitarias",
     "color": "#1E88E5", "tinte": "#E6F2FD",
     "plantilla": _plantilla(
         "\U0001f4e9 TikTok | Noticias universitarias",
         "\U0001f4da RTvU te acerca las actividades, logros y acontecimientos m\u00e1s "
         "destacados de la comunidad universitaria.", 10)},
    {"clave": "Marcelo", "emoji": "\U0001f694", "nombre": "Lic. Marcelo", "detalle": "Noticias policiales",
     "color": "#D32F2F", "tinte": "#FDECEC",
     "plantilla": _plantilla(
         "\U0001f694 TikTok | Noticias policiales",
         "Conoce los principales hechos, operativos y acontecimientos "
         "policiales que marcaron la jornada", 6)},
]
_FONDO_MODO_PLANTILLA = "#FFFBEA"


def _opcion(clave):
    return next(o for o in RESUMENES_OPCIONES if o["clave"] == clave)


class ResumenesPanel(tk.Frame):
    """Res\u00famenes: 3 opciones fijas, cada una con su hoja editable.

    - La hoja del d\u00eda se escribe libremente y se guarda sola.
    - Cada d\u00eda la hoja vuelve a la PLANTILLA (lo de ayer queda en "Historial").
    - "Modificar plantilla" cambia la plantilla para siempre.
    Los res\u00famenes viejos del archivo no se tocan.
    """

    def __init__(self, padre):
        c = app
        super().__init__(padre, bg=c["C_FONDO"])
        self.c = c
        self.ruta = c["CARPETA"] / "resumenes.json"
        self.actual = None          # elemento que se est\u00e1 editando
        self.tarea = None           # guardado autom\u00e1tico pendiente
        self.modo_plantilla = False
        self.dia = date.today().isoformat()
        self.clave_actual = RESUMENES_OPCIONES[0]["clave"]
        self.columnconfigure(0, weight=1, minsize=310)
        self.columnconfigure(1, weight=3)
        self.rowconfigure(0, weight=1)
        boton = c["crear_boton"]

        # ----- izquierda: tarjetas de colores -----
        izq = tk.Frame(self, bg=c["C_FONDO"])
        izq.grid(row=0, column=0, sticky="nsew")
        izq.columnconfigure(0, weight=1)
        izq.rowconfigure(1, weight=1)
        tk.Label(izq, text="RES\u00daMENES", bg=c["C_FONDO"], fg=c["C_AZUL"],
                 font=(c["FUENTE"], 10, "bold")).grid(
            row=0, column=0, sticky="w", pady=(0, 6))
        lista = tk.Frame(izq, bg=c["C_FONDO"])
        lista.grid(row=1, column=0, sticky="new")
        self.tarjetas = {}
        for o in RESUMENES_OPCIONES:
            self._crear_tarjeta(lista, o)
        boton(izq, "\U0001f4da  Ver lista completa", self.abrir_lista, "primario",
              pady=8).grid(row=2, column=0, sticky="ew", pady=(6, 0))

        # ----- derecha: hoja de trabajo -----
        der = tk.Frame(self, bg=c["C_PANEL"], highlightthickness=1,
                       highlightbackground=c["C_BORDE"])
        der.grid(row=0, column=1, sticky="nsew", padx=(18, 0))
        der.columnconfigure(0, weight=1)
        der.rowconfigure(4, weight=1)

        self.franja = tk.Frame(der, height=6, bg=c["C_AZUL"])
        self.franja.grid(row=0, column=0, sticky="ew")

        cabecera = tk.Frame(der, bg=c["C_PANEL"])
        cabecera.grid(row=1, column=0, sticky="ew", padx=16, pady=(10, 6))
        cabecera.columnconfigure(0, weight=1)
        self.titulo = tk.Label(cabecera, text="", bg=c["C_PANEL"], fg=c["C_AZUL"],
                               font=(c["FUENTE"], 14, "bold"), anchor="w")
        self.titulo.grid(row=0, column=0, sticky="w")
        self.aviso = tk.Label(cabecera, bg=c["C_PANEL"], fg=c["C_SUAVE"],
                              font=(c["FUENTE"], 9), anchor="w",
                              text="Mañana esta hoja vuelve a su plantilla.")
        self.aviso.grid(row=1, column=0, sticky="w")
        self.boton_numeros = boton(cabecera, "\U0001f522 N\u00fameros de WhatsApp: ACTIVAR",
                                   self.alternar_numeros, padx=12)
        self.boton_numeros.grid(row=0, column=1, rowspan=2, sticky="e", padx=(0, 8))
        boton(cabecera, "⤢ Ventana aparte", self.abrir_pantalla_completa,
              "primario", padx=12).grid(row=0, column=2, rowspan=2, sticky="e")

        self.banner = tk.Label(
            der, bg="#FFE082", fg="#5D4037", font=(c["FUENTE"], 10, "bold"),
            text="\u270f\ufe0f  MODO PLANTILLA: lo que guardes aqu\u00ed ser\u00e1 la plantilla de TODOS los d\u00edas.")
        self.banner.grid(row=2, column=0, sticky="ew", padx=16, pady=(0, 6), ipady=5)
        self.banner.grid_remove()

        # barra de n\u00fameros (oculta hasta pulsar el bot\u00f3n)
        self.barra = tk.Frame(der, bg=c["C_PANEL"])
        self.barra.grid(row=3, column=0, sticky="ew", padx=16, pady=(0, 6))
        for n, emoji in enumerate(NUMEROS):
            boton(self.barra, str(n), lambda e=emoji: self.insertar(e + " "),
                  width=2).pack(side="left", padx=1)
        self.barra.grid_remove()

        self.area = tk.Text(der, wrap="word", font=(c["FUENTE"], 11),
                            padx=12, pady=10, undo=True, height=5)
        c["estilo_texto"](self.area)
        self.fondo_area = self.area.cget("bg")
        self.area.grid(row=4, column=0, sticky="nsew", padx=16)

        # botones de abajo: uno u otro seg\u00fan el modo
        self.abajo_normal = tk.Frame(der, bg=c["C_PANEL"])
        boton(self.abajo_normal, "Guardar", self.guardar, padx=14).pack(side="left")
        boton(self.abajo_normal, "\u270f\ufe0f Modificar plantilla", self.entrar_plantilla,
              padx=14).pack(side="left", padx=8)
        boton(self.abajo_normal, "\u21ba Plantilla original", self.restaurar_plantilla,
              padx=14).pack(side="left")
        self.abajo_plantilla = tk.Frame(der, bg=c["C_PANEL"])
        boton(self.abajo_plantilla, "\U0001f4be Guardar plantilla", self.guardar_plantilla,
              "primario", padx=14).pack(side="left")
        boton(self.abajo_plantilla, "Cancelar", self.cancelar_plantilla,
              "peligro", padx=14).pack(side="left", padx=8)
        self.abajo_normal.grid(row=5, column=0, sticky="ew", padx=16, pady=(8, 0))

        c["crear_boton_imagen"](
            der, "\u23e9   Copiar", self.copiar,
            c["ARCHIVO_FONDO_COPIAR"], c["ALTO_BOTON_COPIAR"]
        ).grid(row=6, column=0, sticky="ew", padx=16, pady=10)

        self.area.bind("<KeyRelease>", self.programar)
        self.cargar()

    # ----- tarjetas de la izquierda -----
    def _crear_tarjeta(self, padre, o):
        c = self.c
        tarjeta = tk.Frame(padre, bg=c["C_PANEL"], highlightthickness=2,
                           highlightbackground=c["C_BORDE"], cursor="hand2")
        tarjeta.pack(fill="x", pady=(0, 10))
        franja = tk.Frame(tarjeta, bg=o["color"], width=9)
        franja.pack(side="left", fill="y")
        insignia = tk.Canvas(tarjeta, width=60, height=60, bg=c["C_PANEL"],
                             highlightthickness=0)
        insignia.create_oval(4, 4, 56, 56, fill=o["color"], outline="")
        insignia.create_text(30, 31, text=o["emoji"], fill="#FFFFFF",
                             font=("Segoe UI Emoji", 20))
        insignia.pack(side="left", padx=(12, 8), pady=10)
        textos = tk.Frame(tarjeta, bg=c["C_PANEL"])
        textos.pack(side="left", fill="x", expand=True, pady=10)
        nombre = tk.Label(textos, text=o["nombre"], bg=c["C_PANEL"], fg=o["color"],
                          font=(c["FUENTE"], 13, "bold"), anchor="w")
        nombre.pack(fill="x")
        detalle = tk.Label(textos, text=o["detalle"], bg=c["C_PANEL"], fg=c["C_TEXTO"],
                           font=(c["FUENTE"], 10), anchor="w")
        detalle.pack(fill="x")
        fondos = [tarjeta, insignia, textos, nombre, detalle]
        for w in (tarjeta, franja, insignia, textos, nombre, detalle):
            w.bind("<Button-1>", lambda e, k=o["clave"]: self.elegir(k))
        self.tarjetas[o["clave"]] = (tarjeta, fondos)

    def marcar(self, clave):
        c = self.c
        for k, (tarjeta, fondos) in self.tarjetas.items():
            o = _opcion(k)
            activa = k == clave
            fondo = o["tinte"] if activa else c["C_PANEL"]
            for w in fondos:
                w.config(bg=fondo)
            tarjeta.config(highlightbackground=o["color"] if activa else c["C_BORDE"])

    def elegir(self, clave):
        if clave == self.clave_actual:
            return
        if self.modo_plantilla:
            messagebox.showinfo("Modo plantilla",
                                "Primero guarda la plantilla o pulsa Cancelar.")
            return
        if self.guardar():
            self.cargar(clave)

    # ----- n\u00fameros de WhatsApp -----
    def alternar_numeros(self):
        if self.barra.winfo_viewable():
            self.barra.grid_remove()
            self.boton_numeros.config(text="\U0001f522 N\u00fameros de WhatsApp: ACTIVAR")
        else:
            self.barra.grid()
            self.boton_numeros.config(text="\U0001f522 N\u00fameros de WhatsApp: OCULTAR")

    def insertar(self, texto):
        self.area.insert("insert", texto)
        self.area.focus_set()
        self.programar()

    # ----- ventana aparte: solo los botones 1-10 y la hoja (angosta y vertical) -----
    def abrir_pantalla_completa(self):
        if not self.actual:
            return
        c = self.c
        v = tk.Toplevel(self)
        v.title("Hoja de resumen")
        v.configure(bg=c["C_FONDO"])
        v.minsize(300, 320)
        ancho = 460                          # angosta, pegada al lado derecho
        alto = max(480, v.winfo_screenheight() - 120)
        x = max(0, v.winfo_screenwidth() - ancho - 10)
        v.geometry(f"{ancho}x{alto}+{x}+10")  # se puede achicar, estirar y acoplar (Win + flechas)
        pendiente = {"t": None}

        def volcar():                       # pasa lo escrito a la hoja normal
            pendiente["t"] = None
            self.area.delete("1.0", "end")
            self.area.insert("1.0", texto.get("1.0", "end-1c"))
            self.programar()

        def programar_volcado(event=None):
            if pendiente["t"]:
                v.after_cancel(pendiente["t"])
            pendiente["t"] = v.after(800, volcar)

        def poner_numero(emoji):
            texto.insert("insert", emoji + " ")
            texto.focus_set()
            programar_volcado()

        def salir(event=None):
            if pendiente["t"]:
                v.after_cancel(pendiente["t"])
            volcar()
            v.destroy()
            if not self.modo_plantilla:
                self.guardar()
            self.area.focus_set()

        def fijar():                        # mantiene la ventana por encima de las demás
            encima = not bool(v.attributes("-topmost"))
            v.attributes("-topmost", encima)
            boton_fijar.config(text="\U0001f4cc Fijada encima" if encima else "\U0001f4cc Fijar encima")

        arriba = tk.Frame(v, bg=c["C_FONDO"])
        arriba.pack(fill="x", padx=12, pady=(10, 4))
        boton_fijar = c["crear_boton"](arriba, "\U0001f4cc Fijar encima", fijar, padx=10, pady=4)
        boton_fijar.pack(side="left")
        c["crear_boton"](arriba, "\u2715 Salir", salir, "peligro",
                         padx=12, pady=4).pack(side="right")

        # botones 1-10: en una fila si hay espacio, en dos filas si la ventana es angosta
        numeros = tk.Frame(v, bg=c["C_FONDO"])
        numeros.pack(fill="x", padx=12, pady=(0, 6))
        botones = [c["crear_boton"](numeros, str(n + 1),
                                    lambda e=emoji: poner_numero(e), width=3, pady=5,
                                    font=(c["FUENTE"], 12, "bold"))
                   for n, emoji in enumerate(_NUM)]
        columnas = {"n": 0}

        def acomodar(event=None):
            n = 10 if v.winfo_width() >= 680 else 5
            if n == columnas["n"]:
                return
            columnas["n"] = n
            for i, b in enumerate(botones):
                b.grid(row=i // n, column=i % n, padx=2, pady=2, sticky="ew")
            for col in range(10):
                numeros.columnconfigure(col, weight=1 if col < n else 0)

        v.bind("<Configure>", acomodar)
        acomodar()

        texto = tk.Text(v, wrap="word", font=(c["FUENTE"], 12),
                        padx=12, pady=10, undo=True)
        c["estilo_texto"](texto)
        if self.modo_plantilla:
            texto.config(bg=_FONDO_MODO_PLANTILLA)
        texto.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        texto.insert("1.0", self.area.get("1.0", "end-1c"))
        texto.edit_reset()
        texto.bind("<KeyRelease>", programar_volcado)
        v.bind("<Escape>", salir)
        v.protocol("WM_DELETE_WINDOW", salir)
        texto.focus_set()

    # ----- cargar / mostrar -----
    @staticmethod
    def plantilla_de(item):
        return item.get("plantilla") or _opcion(item["categoria"])["plantilla"]

    def cargar(self, clave=None):
        """Lee el archivo, deja cada hoja en la plantilla de hoy y muestra una."""
        if self.modo_plantilla:
            return
        hoy = date.today().isoformat()
        try:
            todos = leer(self.ruta)
            cambio = False
            for o in RESUMENES_OPCIONES:
                k = o["clave"]
                item = next((i for i in todos if i.get("categoria") == k), None)
                if item is None:
                    todos.append({"id": uuid.uuid4().hex, "categoria": k, "nombre": k,
                                  "texto": o["plantilla"], "fecha": hoy})
                    cambio = True
                elif item.get("fecha") != hoy:
                    plantilla = self.plantilla_de(item)
                    viejo = item.get("texto", "")
                    if viejo.strip() and viejo != plantilla:   # guarda lo de ayer
                        todos.append({"id": uuid.uuid4().hex, "categoria": "Historial",
                                      "clave": k, "fecha": item.get("fecha", ""),
                                      "nombre": f"{k} {item.get('fecha', '')}".strip(),
                                      "texto": viejo})
                    item["texto"] = plantilla
                    item["fecha"] = hoy
                    cambio = True
            if cambio:
                escribir(self.ruta, todos)
        except (OSError, ValueError) as error:
            messagebox.showerror("Error al leer", f"{self.ruta.name}:\n{error}")
            return
        self.dia = hoy
        clave = clave or self.clave_actual
        self.clave_actual = clave
        self.mostrar(next(i for i in todos if i.get("categoria") == clave))
        self.marcar(clave)

    def mostrar(self, item):
        self.actual = None          # evita guardar mientras se rellena
        o = _opcion(item["categoria"])
        self.titulo.config(text=f"{o['emoji']} {o['detalle']} \u00b7 {o['nombre']}",
                           fg=o["color"])
        self.franja.config(bg=o["color"])
        self.area.delete("1.0", "end")
        self.area.insert("1.0", item.get("texto", ""))
        self.area.edit_reset()
        self.actual = dict(item)

    # ----- guardar la hoja del d\u00eda -----
    def programar(self, *args):
        if not self.actual or self.modo_plantilla:
            return
        if self.tarea:
            self.after_cancel(self.tarea)
        self.tarea = self.after(1500, self.guardar)

    def guardar(self):
        """Guarda la hoja abierta. Devuelve False si no se pudo (o se canceló)."""
        if self.tarea:
            self.after_cancel(self.tarea)
            self.tarea = None
        if self.modo_plantilla:
            return self._resolver_plantilla_pendiente()
        if not self.actual:
            return True
        texto = self.area.get("1.0", "end-1c")
        if texto == self.actual.get("texto", ""):
            return True
        try:
            todos = leer(self.ruta)
            guardado = next((i for i in todos if i["id"] == self.actual["id"]), None)
            if guardado is None:
                guardado = dict(self.actual)
                todos.append(guardado)
            elif guardado.get("texto", "") != self.actual.get("texto", ""):
                # Otra PC lo cambi\u00f3: su texto se conserva como respaldo.
                todos.append({"id": uuid.uuid4().hex, "categoria": "Respaldo",
                              "nombre": guardado.get("categoria", "") + " (otra PC)",
                              "texto": guardado.get("texto", "")})
                app["mensaje"]("Otra PC cambi\u00f3 este resumen: su texto qued\u00f3 de respaldo.")
            guardado["texto"] = texto
            escribir(self.ruta, todos)
        except (OSError, ValueError) as error:
            messagebox.showerror("Error al guardar", str(error))
            return False
        self.actual = dict(guardado)
        return True

    # ----- modo plantilla -----
    def entrar_plantilla(self):
        if not self.actual or not self.guardar():
            return
        self.modo_plantilla = True
        self.banner.grid()
        self.abajo_normal.grid_remove()
        self.abajo_plantilla.grid(row=5, column=0, sticky="ew", padx=16, pady=(8, 0))
        self.aviso.config(text="Est\u00e1s editando la plantilla, no la hoja de hoy.")
        self.area.config(bg=_FONDO_MODO_PLANTILLA)
        self.area.delete("1.0", "end")
        self.area.insert("1.0", self.plantilla_de(self.actual))
        self.area.edit_reset()
        self.area.focus_set()

    def _salir_plantilla(self):
        self.modo_plantilla = False
        self.banner.grid_remove()
        self.abajo_plantilla.grid_remove()
        self.abajo_normal.grid(row=5, column=0, sticky="ew", padx=16, pady=(8, 0))
        self.aviso.config(text="Mañana esta hoja vuelve a su plantilla.")
        self.area.config(bg=self.fondo_area)
        self.mostrar(self.actual)   # vuelve la hoja del d\u00eda

    def guardar_plantilla(self):
        if not self.modo_plantilla:
            return False
        texto = self.area.get("1.0", "end-1c")
        if not texto.strip():
            messagebox.showwarning("Plantilla", "La plantilla no puede quedar vac\u00eda.")
            return False
        try:
            todos = leer(self.ruta)
            item = next((i for i in todos if i["id"] == self.actual["id"]), None)
            if item is None:
                item = dict(self.actual)
                todos.append(item)
            anterior = self.plantilla_de(item)
            item["plantilla"] = texto
            if item.get("texto", "") == anterior:   # hoja sin tocar: sigue la nueva
                item["texto"] = texto
            escribir(self.ruta, todos)
        except (OSError, ValueError) as error:
            messagebox.showerror("Error al guardar", str(error))
            return False
        self.actual = dict(item)
        self._salir_plantilla()
        app["mensaje"]("Plantilla guardada.")
        return True

    def cancelar_plantilla(self):
        if not self.modo_plantilla:
            return
        cambiado = self.area.get("1.0", "end-1c") != self.plantilla_de(self.actual)
        if cambiado and not messagebox.askyesno(
                "Cancelar", "\u00bfDescartar los cambios de la plantilla?"):
            return
        self._salir_plantilla()

    def _resolver_plantilla_pendiente(self):
        """Se intent\u00f3 salir (otra opci\u00f3n, otra pesta\u00f1a, cerrar) en modo plantilla."""
        if self.area.get("1.0", "end-1c") == self.plantilla_de(self.actual):
            self._salir_plantilla()
            return True
        respuesta = messagebox.askyesnocancel(
            "Plantilla", "Tienes cambios sin guardar en la plantilla.\n\u00bfGuardarla?")
        if respuesta is None:
            return False
        if respuesta:
            return self.guardar_plantilla()
        self._salir_plantilla()
        return True

    def restaurar_plantilla(self):
        if self.actual and messagebox.askyesno(
                "Plantilla original", "\u00bfVolver a la plantilla? Se reemplaza lo "
                "escrito hoy (Ctrl+Z lo recupera)."):
            self.area.delete("1.0", "end")
            self.area.insert("1.0", self.plantilla_de(self.actual))
            self.programar()

    # ----- copiar -----
    def copiar(self):
        if not self.actual:
            return
        texto = self.area.get("1.0", "end-1c")
        app["ventana"].clipboard_clear()
        app["ventana"].clipboard_append(texto)
        app["ventana"].update()
        app["mensaje"]("Texto copiado.")
        if not self.modo_plantilla:
            self.guardar()

    def revisar_dia(self):
        """La app lo llama cada minuto: al cambiar el d\u00eda, vuelve a las plantillas."""
        if (not self.modo_plantilla and date.today().isoformat() != self.dia
                and self.guardar()):
            self.cargar()

    # ----- lista completa -----
    def abrir_lista(self):
        if not self.guardar():
            return
        c = self.c
        try:
            todos = leer(self.ruta)
        except (OSError, ValueError) as error:
            messagebox.showerror("Error al leer", str(error))
            return
        v = tk.Toplevel(self)
        v.title("Lista completa de res\u00famenes")
        v.geometry("1000x620")
        v.configure(bg=c["C_FONDO"])
        v.transient(self.winfo_toplevel())
        v.columnconfigure(1, weight=1)
        v.rowconfigure(0, weight=1)

        arbol = ttk.Treeview(v, style="Metas.Treeview", show="tree", selectmode="browse")
        arbol.grid(row=0, column=0, sticky="ns", padx=(12, 6), pady=12)
        arbol.column("#0", width=330)
        contenido = {}

        def grupo(clave, titulo, filas):
            if not filas:
                return
            arbol.insert("", "end", iid=clave, text=titulo, open=(clave == "hoy"))
            for iid, texto, cuerpo in filas:
                arbol.insert(clave, "end", iid=iid, text=texto)
                contenido[iid] = cuerpo

        def emoji_de(clave):
            return next((o["emoji"] for o in RESUMENES_OPCIONES if o["clave"] == clave), "\U0001f4f4")

        hoy = []
        for o in RESUMENES_OPCIONES:
            it = next((i for i in todos if i.get("categoria") == o["clave"]), None)
            if it:
                hoy.append((it["id"], f"{o['emoji']}  {o['nombre']} \u00b7 {o['detalle']}",
                            it.get("texto", "")))
        grupo("hoy", "\U0001f4c5  HOY", hoy)

        hist = sorted((i for i in todos if i.get("categoria") == "Historial"),
                      key=lambda i: i.get("fecha", ""), reverse=True)
        grupo("hist", "\U0001f570  D\u00cdAS ANTERIORES", [
            (i["id"],
             f"{emoji_de(i.get('clave') or i.get('nombre', '').split(' ')[0])}  "
             f"{i.get('clave') or i.get('nombre', '')} \u00b7 {i.get('fecha', '')}",
             i.get("texto", "")) for i in hist])

        resp = [i for i in todos if i.get("categoria") == "Respaldo"]
        grupo("resp", "\U0001f6df  RESPALDOS (otra PC)", [
            (i["id"], f"\U0001f6df  {i.get('nombre', '')}", i.get("texto", "")) for i in resp])

        viejos = [i for i in todos if "categoria" not in i]
        grupo("viejos", "\U0001f5c2  RES\u00daMENES ANTIGUOS", [
            (i["id"], f"\U0001f5c2  {i.get('dia', '')} \u00b7 {i.get('nombre') or '(sin t\u00edtulo)'}",
             (f"{i['nombre']}\n" if i.get("nombre") else "")
             + (f"TikTok: {i['enlace']}\n\n" if i.get("enlace") else "")
             + i.get("texto", "")) for i in viejos])

        der = tk.Frame(v, bg=c["C_PANEL"], highlightthickness=1,
                       highlightbackground=c["C_BORDE"])
        der.grid(row=0, column=1, sticky="nsew", padx=(6, 12), pady=12)
        der.columnconfigure(0, weight=1)
        der.rowconfigure(0, weight=1)
        visor = tk.Text(der, wrap="word", font=(c["FUENTE"], 11), padx=12, pady=10,
                        state="disabled")
        c["estilo_texto"](visor)
        visor.grid(row=0, column=0, sticky="nsew", padx=12, pady=(12, 6))

        def ver(event=None):
            elegido = arbol.selection()
            if not elegido or elegido[0] not in contenido:
                return
            visor.config(state="normal")
            visor.delete("1.0", "end")
            visor.insert("1.0", contenido[elegido[0]])
            visor.config(state="disabled")

        def copiar_visor():
            texto = visor.get("1.0", "end-1c")
            v.clipboard_clear()
            v.clipboard_append(texto)
            v.update()
            app["mensaje"]("Texto copiado.")

        botones = tk.Frame(der, bg=c["C_PANEL"])
        botones.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 12))
        c["crear_boton"](botones, "\u23e9  Copiar", copiar_visor, "primario",
                         padx=16).pack(side="left")
        c["crear_boton"](botones, "Cerrar", v.destroy, padx=16).pack(side="left", padx=8)
        arbol.bind("<<TreeviewSelect>>", ver)
        if hoy:
            arbol.selection_set(hoy[0][0])


# ---------- botones para cambiar de opción ----------
def agregar(principal_py):
    app.update(principal_py)
    ventana = app["ventana"]
    paneles = {"Metas": app["principal"]}
    for titulo, tipo in (("Resúmenes", "resumenes"),
                         ("Prompts", "prompts")):
        paneles[titulo] = (ResumenesPanel(ventana) if tipo == "resumenes" else Modulo(ventana, tipo))

    menu = tk.Frame(app["contenedor_header"], bg=app["C_AZUL"])
    menu.pack(fill="x")
    botones = {}
    visible = {"titulo": "Metas"}

    def mostrar(titulo):
        anterior = paneles[visible["titulo"]]
        if isinstance(anterior, (Modulo, ResumenesPanel)) and not anterior.guardar():
            return
        anterior.grid_remove()
        panel = paneles[titulo]
        if isinstance(panel, (Modulo, ResumenesPanel)):
            panel.cargar()      # trae los cambios de otras computadoras
        panel.grid(row=1, column=0, sticky="nsew", padx=20, pady=(10, 6))
        visible["titulo"] = titulo
        for nombre, b in botones.items():
            b.config(bg=app["C_AZUL_OSC"] if nombre == titulo else app["C_AZUL"])

    for titulo in paneles:
        botones[titulo] = tk.Button(
            menu, text=titulo, command=lambda t=titulo: mostrar(t),
            font=(app["FUENTE"], 10, "bold"), fg="#FFFFFF", bg=app["C_AZUL"],
            activebackground=app["C_AZUL_OSC"], activeforeground="#FFFFFF",
            relief="flat", bd=0, padx=20, pady=6, cursor="hand2")
        botones[titulo].pack(side="left")
    mostrar("Metas")

    def cerrar():
        if all(p.guardar() for p in paneles.values() if isinstance(p, (Modulo, ResumenesPanel))):
            ventana.destroy()

    def reloj():
        ventana.after(60000, reloj)

    ventana.protocol("WM_DELETE_WINDOW", cerrar)
    reloj()
