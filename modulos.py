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


RESUMENES_OPCIONES = [
    # (clave en el .json, texto de la lista, t\u00edtulo de la hoja, plantilla del d\u00eda)
    ("Gladys", "\U0001f4f0   Gladys \u00b7 Noticias locales", "\U0001f4f0 Noticias locales \u00b7 Gladys",
     _plantilla("\U0001f4f1 TikTok | Noticias locales",
                "\U0001f4f0 RTvU te acerca los acontecimientos m\u00e1s relevantes de nuestra "
                "ciudad y el departamento, en un formato \u00e1gil y din\u00e1mico.", 10)),
    ("Melby", "\U0001f4e9   Melby \u00b7 Noticias universitarias", "\U0001f4e9 Noticias universitarias \u00b7 Melby",
     _plantilla("\U0001f4e9 TikTok | Noticias universitarias",
                "\U0001f4da RTvU te acerca las actividades, logros y acontecimientos m\u00e1s "
                "destacados de la comunidad universitaria.", 10)),
    ("Marcelo", "\U0001f694   Lic. Marcelo \u00b7 Policiales", "\U0001f694 Noticias policiales \u00b7 Lic. Marcelo",
     _plantilla("\U0001f694 TikTok | Noticias policiales",
                "Conoce los principales hechos, operativos y acontecimientos "
                "policiales que marcaron la jornada", 6)),
]


class ResumenesPanel(tk.Frame):
    """Res\u00famenes: 3 opciones fijas, cada una con su hoja editable.

    Cada d\u00eda la hoja vuelve a la plantilla original. Lo escrito el d\u00eda anterior
    se guarda en resumenes.json como "Historial" (no se pierde, pero no se ve).
    Los res\u00famenes viejos del archivo no se tocan.
    """

    def __init__(self, padre):
        c = app
        super().__init__(padre, bg=c["C_FONDO"])
        self.ruta = c["CARPETA"] / "resumenes.json"
        self.actual = None          # elemento que se est\u00e1 editando
        self.tarea = None           # guardado autom\u00e1tico pendiente
        self.dia = date.today().isoformat()
        self.clave_actual = RESUMENES_OPCIONES[0][0]
        self.columnconfigure(0, weight=1, minsize=300)
        self.columnconfigure(1, weight=3)
        self.rowconfigure(0, weight=1)
        boton = c["crear_boton"]

        # ----- izquierda: las 3 opciones -----
        izq = tk.Frame(self, bg=c["C_FONDO"])
        izq.grid(row=0, column=0, sticky="nsew")
        izq.columnconfigure(0, weight=1)
        izq.rowconfigure(1, weight=1)
        tk.Label(izq, text="RES\u00daMENES", bg=c["C_FONDO"], fg=c["C_AZUL"],
                 font=(c["FUENTE"], 10, "bold")).grid(
            row=0, column=0, sticky="w", pady=(0, 6))
        marco = tk.Frame(izq, bg=c["C_PANEL"], highlightthickness=1,
                         highlightbackground=c["C_BORDE"])
        marco.grid(row=1, column=0, sticky="nsew")
        self.tree = ttk.Treeview(marco, style="Metas.Treeview", show="tree",
                                 selectmode="browse", height=len(RESUMENES_OPCIONES))
        self.tree.pack(fill="both", expand=True)
        for clave, lista, _, _ in RESUMENES_OPCIONES:
            self.tree.insert("", "end", iid=clave, text=lista)
        self.tree.bind("<<TreeviewSelect>>", self.seleccionar)

        # ----- derecha: hoja de trabajo -----
        der = tk.Frame(self, bg=c["C_PANEL"], highlightthickness=1,
                       highlightbackground=c["C_BORDE"])
        der.grid(row=0, column=1, sticky="nsew", padx=(18, 0))
        der.columnconfigure(0, weight=1)
        der.rowconfigure(2, weight=1)

        cabecera = tk.Frame(der, bg=c["C_PANEL"])
        cabecera.grid(row=0, column=0, sticky="ew", padx=16, pady=(12, 6))
        cabecera.columnconfigure(0, weight=1)
        self.titulo = tk.Label(cabecera, text="", bg=c["C_PANEL"], fg=c["C_AZUL"],
                               font=(c["FUENTE"], 14, "bold"), anchor="w")
        self.titulo.grid(row=0, column=0, sticky="w")
        tk.Label(cabecera, text="Mañana esta hoja vuelve a su plantilla original.",
                 bg=c["C_PANEL"], fg=c["C_SUAVE"], font=(c["FUENTE"], 9),
                 anchor="w").grid(row=1, column=0, sticky="w")
        self.boton_numeros = boton(cabecera, "\U0001f522 N\u00fameros de WhatsApp: ACTIVAR",
                                   self.alternar_numeros, padx=12)
        self.boton_numeros.grid(row=0, column=1, rowspan=2, sticky="e")

        # barra de n\u00fameros (oculta hasta pulsar el bot\u00f3n)
        self.barra = tk.Frame(der, bg=c["C_PANEL"])
        self.barra.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 6))
        for n, emoji in enumerate(NUMEROS):
            boton(self.barra, str(n), lambda e=emoji: self.insertar(e + " "),
                  width=2).pack(side="left", padx=1)
        self.barra.grid_remove()

        self.area = tk.Text(der, wrap="word", font=(c["FUENTE"], 11),
                            padx=12, pady=10, undo=True, height=5)
        c["estilo_texto"](self.area)
        self.area.grid(row=2, column=0, sticky="nsew", padx=16)

        abajo = tk.Frame(der, bg=c["C_PANEL"])
        abajo.grid(row=3, column=0, sticky="ew", padx=16, pady=(8, 0))
        boton(abajo, "Guardar", self.guardar, padx=16).pack(side="left")
        boton(abajo, "Limpiar", self.limpiar, "peligro",
              padx=16).pack(side="left", padx=8)
        boton(abajo, "\u21ba Plantilla original", self.restaurar_plantilla,
              padx=16).pack(side="left")
        c["crear_boton_imagen"](
            der, "\u23e9   Copiar", self.copiar,
            c["ARCHIVO_FONDO_COPIAR"], c["ALTO_BOTON_COPIAR"]
        ).grid(row=4, column=0, sticky="ew", padx=16, pady=10)

        self.area.bind("<KeyRelease>", self.programar)
        self.cargar()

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

    # ----- cargar / mostrar -----
    def cargar(self, clave=None):
        """Lee el archivo, deja cada hoja en la plantilla de hoy y muestra una."""
        hoy = date.today().isoformat()
        try:
            todos = leer(self.ruta)
            cambio = False
            for k, _, _, plantilla in RESUMENES_OPCIONES:
                item = next((i for i in todos if i.get("categoria") == k), None)
                if item is None:
                    todos.append({"id": uuid.uuid4().hex, "categoria": k,
                                  "nombre": k, "texto": plantilla, "fecha": hoy})
                    cambio = True
                elif item.get("fecha") != hoy:
                    viejo = item.get("texto", "")
                    if viejo.strip() and viejo != plantilla:   # guarda lo de ayer
                        todos.append({"id": uuid.uuid4().hex, "categoria": "Historial",
                                      "nombre": f"{k} {item.get('fecha', '')}".strip(),
                                      "fecha": item.get("fecha", ""), "texto": viejo})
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
        if self.tree.selection() != (clave,):
            self.tree.selection_set(clave)

    def mostrar(self, item):
        self.actual = None          # evita guardar mientras se rellena
        titulo = next(t for k, _, t, _ in RESUMENES_OPCIONES if k == item["categoria"])
        self.titulo.config(text=titulo)
        self.area.delete("1.0", "end")
        self.area.insert("1.0", item.get("texto", ""))
        self.area.edit_reset()
        self.actual = dict(item)

    def seleccionar(self, event=None):
        elegido = self.tree.selection()
        if not elegido or elegido[0] == self.clave_actual:
            return
        if self.guardar():
            self.cargar(elegido[0])
        else:                       # no se pudo guardar: se queda donde estaba
            self.tree.selection_set(self.clave_actual)

    # ----- guardar -----
    def programar(self, *args):
        if not self.actual:
            return
        if self.tarea:
            self.after_cancel(self.tarea)
        self.tarea = self.after(1500, self.guardar)

    def guardar(self):
        """Guarda solo la opci\u00f3n abierta. Devuelve False si no se pudo."""
        if self.tarea:
            self.after_cancel(self.tarea)
            self.tarea = None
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
                # Otra PC cambi\u00f3: su texto se conserva como respaldo.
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

    # ----- botones -----
    def limpiar(self):
        if self.actual and messagebox.askyesno("Limpiar", "\u00bfBorrar este texto?"):
            self.area.delete("1.0", "end")   # Ctrl+Z lo recupera
            self.programar()

    def restaurar_plantilla(self):
        if self.actual and messagebox.askyesno(
                "Plantilla original", "\u00bfVolver a la plantilla original? "
                "Se reemplaza lo escrito (Ctrl+Z lo recupera)."):
            plantilla = next(p for k, _, _, p in RESUMENES_OPCIONES
                             if k == self.actual["categoria"])
            self.area.delete("1.0", "end")
            self.area.insert("1.0", plantilla)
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
        """La app lo llama cada minuto: al cambiar el d\u00eda, vuelve a las plantillas."""
        if date.today().isoformat() != self.dia and self.guardar():
            self.cargar()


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
