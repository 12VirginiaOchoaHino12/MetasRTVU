"""Opciones nuevas: Metas, Resúmenes y Prompts.
No cambia Transmisiones: solo agrega botones debajo del encabezado."""
import json
import os
import tkinter as tk
import uuid
from datetime import date
from tkinter import ttk, messagebox

NUMEROS = [f"{n}\ufe0f\u20e3" for n in range(10)] + ["\U0001F51F"]
CATEGORIAS = ["Liz Melby", "Liz Gladys", "Liz Marcelo", "Resúmenes"]
TODOS = "Todos los programas"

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


# ---------- pantalla común ----------
class Modulo(tk.Frame):
    def __init__(self, padre, tipo):
        c = app
        super().__init__(padre, bg=c["C_FONDO"])
        self.tipo = tipo
        self.ruta = c["CARPETA"] / {"metas": "metas_programas.json",
                                    "resumenes": "resumenes.json",
                                    "prompts": "prompts.json"}[tipo]
        self.actual = None      # copia de lo que se abrió
        self.tarea = None
        self.items = []
        self.hoy = date.today().isoformat()
        self.columnconfigure(0, weight=1, minsize=300)
        self.columnconfigure(1, weight=3)
        self.rowconfigure(0, weight=1)
        boton = c["crear_boton"]

        # Izquierda: filtro, lista y botones
        izq = tk.Frame(self, bg=c["C_FONDO"])
        izq.grid(row=0, column=0, sticky="nsew")
        izq.columnconfigure(0, weight=1)
        izq.rowconfigure(1, weight=1)
        self.filtro = ttk.Combobox(izq, state="readonly", font=(c["FUENTE"], 10))
        self.filtro.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        self.filtro.bind("<<ComboboxSelected>>", self.cambiar_filtro)
        self.grupo_filtro = {"metas": TODOS, "resumenes": self.hoy,
                             "prompts": CATEGORIAS[0]}[tipo]
        self.tree = ttk.Treeview(izq, style="Metas.Treeview", show="tree",
                                 selectmode="browse")
        self.tree.grid(row=1, column=0, sticky="nsew")
        self.tree.bind("<<TreeviewSelect>>", self.seleccionar)
        botones = tk.Frame(izq, bg=c["C_FONDO"])
        botones.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        lista = [("＋ Nuevo", self.nuevo, "primario"),
                 ("⧉ Duplicar", self.duplicar, "secundario"),
                 ("🗑 Eliminar", self.eliminar, "peligro"),
                 ("▲ Subir", lambda: self.mover(-1), "secundario"),
                 ("▼ Bajar", lambda: self.mover(1), "secundario")]
        for n, (texto, comando, estilo) in enumerate(lista):
            botones.columnconfigure(n % 3, weight=1, uniform="b")
            boton(botones, texto, comando, estilo).grid(
                row=n // 3, column=n % 3, sticky="ew", padx=2, pady=2)

        # Derecha: editor
        der = tk.Frame(self, bg=c["C_PANEL"], highlightthickness=1,
                       highlightbackground=c["C_BORDE"])
        der.grid(row=0, column=1, sticky="nsew", padx=(18, 0))
        der.columnconfigure(0, weight=1)

        def etiqueta(fila, texto):
            tk.Label(der, text=texto, bg=c["C_PANEL"], fg=c["C_AZUL"],
                     font=(c["FUENTE"], 10, "bold")).grid(
                row=fila, column=0, sticky="w", padx=16, pady=(8, 2))

        def entrada(fila, var):
            caja = tk.Entry(der, textvariable=var)
            c["estilo_entrada"](caja)
            caja.grid(row=fila, column=0, sticky="ew", padx=16, ipady=4)

        self.nombre = tk.StringVar()
        self.grupo = tk.StringVar()
        self.enlace = tk.StringVar()
        etiqueta(0, "Título" if tipo == "resumenes" else "Nombre")
        entrada(1, self.nombre)
        if tipo == "resumenes":
            etiqueta(2, "Enlace de TikTok")
            entrada(3, self.enlace)
        else:
            etiqueta(2, "Programa" if tipo == "metas" else "Categoría")
            self.combo_grupo = ttk.Combobox(
                der, textvariable=self.grupo, font=(c["FUENTE"], 10),
                values=CATEGORIAS if tipo == "prompts" else [],
                state="readonly" if tipo == "prompts" else "normal")
            self.combo_grupo.grid(row=3, column=0, sticky="ew", padx=16)

        barra = tk.Frame(der, bg=c["C_PANEL"])
        barra.grid(row=4, column=0, sticky="ew", padx=16, pady=(8, 4))
        if tipo == "resumenes":
            for n, emoji in enumerate(NUMEROS):
                boton(barra, str(n), lambda e=emoji: self.insertar(e + " "),
                      width=2).pack(side="left", padx=1)
        elif tipo == "metas":
            boton(barra, "Insertar {fecha}",
                  lambda: self.insertar("{fecha}")).pack(side="left")

        der.rowconfigure(5, weight=1)
        self.area = tk.Text(der, wrap="word", font=(c["FUENTE"], 11),
                            padx=12, pady=10, undo=True, height=5)
        c["estilo_texto"](self.area)
        self.area.grid(row=5, column=0, sticky="nsew", padx=16)

        abajo = tk.Frame(der, bg=c["C_PANEL"])
        abajo.grid(row=6, column=0, sticky="ew", padx=16, pady=(8, 0))
        boton(abajo, "Guardar", self.guardar, padx=16).pack(side="left")
        if tipo == "resumenes":
            boton(abajo, "Limpiar", self.limpiar, "peligro",
                  padx=16).pack(side="left", padx=8)
        c["crear_boton_imagen"](
            der, "⧉   Copiar", self.copiar,
            c["ARCHIVO_FONDO_COPIAR"], c["ALTO_BOTON_COPIAR"]
        ).grid(row=7, column=0, sticky="ew", padx=16, pady=10)

        for var in (self.nombre, self.grupo, self.enlace):
            var.trace_add("write", self.programar)
        self.area.bind("<KeyRelease>", self.programar)
        self.cargar()

    # ----- lista -----
    def campo_grupo(self):
        return {"metas": "programa", "resumenes": "dia",
                "prompts": "categoria"}[self.tipo]

    def cargar(self, elegir=None):
        try:
            todos = leer(self.ruta)
        except (OSError, ValueError) as error:
            messagebox.showerror("Error al leer", f"{self.ruta.name}:\n{error}")
            return
        campo = self.campo_grupo()
        grupos = {i.get(campo, "") for i in todos} - {""}
        if self.tipo == "metas":
            self.combo_grupo.config(values=sorted(grupos))
            opciones = [TODOS] + sorted(grupos)
        elif self.tipo == "resumenes":
            opciones = sorted(grupos | {self.hoy, self.grupo_filtro}, reverse=True)
        else:
            opciones = CATEGORIAS
        if self.grupo_filtro not in opciones:
            self.grupo_filtro = opciones[0]
        self.filtro.config(values=opciones)
        self.filtro.set(self.grupo_filtro)
        self.items = [i for i in todos if self.grupo_filtro == TODOS
                      or i.get(campo) == self.grupo_filtro]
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
        self.nombre.set(item["nombre"] if item else "")
        self.enlace.set(item.get("enlace", "") if item else "")
        self.grupo.set(item.get(self.campo_grupo(), "") if item else "")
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
        datos = {"nombre": self.nombre.get(),
                 "texto": self.area.get("1.0", "end-1c")}
        if self.tipo == "resumenes":
            datos["enlace"] = self.enlace.get()
        else:
            datos[self.campo_grupo()] = self.grupo.get()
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
    def nuevo(self, base=None):
        if not self.guardar():
            return
        item = {"nombre": "Nuevo", "texto": ""}
        if self.tipo == "resumenes":
            item["enlace"] = ""
        item[self.campo_grupo()] = (
            "" if self.grupo_filtro == TODOS else self.grupo_filtro)
        item.update(base or {})
        item["id"] = uuid.uuid4().hex
        if self.cambiar_lista(lambda todos: todos.append(item)):
            self.cargar(item["id"])

    def duplicar(self):
        if self.actual and self.guardar():
            self.nuevo(dict(self.actual, nombre=self.actual["nombre"] + " (copia)"))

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

    def mover(self, paso):
        if not self.actual or not self.guardar():
            return
        ids = [i["id"] for i in self.items]
        if self.actual["id"] not in ids:
            return
        n = ids.index(self.actual["id"])
        if not 0 <= n + paso < len(ids):
            return
        a, b = ids[n], ids[n + paso]

        def intercambiar(todos):
            pos = {i["id"]: k for k, i in enumerate(todos)}
            todos[pos[a]], todos[pos[b]] = todos[pos[b]], todos[pos[a]]

        if self.cambiar_lista(intercambiar):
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
        if self.tipo == "metas":
            texto = texto.replace("{fecha}", app["fecha_espanol"](date.today()))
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


# ---------- botones para cambiar de opción ----------
def agregar(principal_py):
    app.update(principal_py)
    ventana = app["ventana"]
    paneles = {"Transmisiones": app["principal"]}
    for titulo, tipo in (("Metas", "metas"), ("Resúmenes", "resumenes"),
                         ("Prompts", "prompts")):
        paneles[titulo] = Modulo(ventana, tipo)

    menu = tk.Frame(app["contenedor_header"], bg=app["C_AZUL"])
    menu.pack(fill="x")
    botones = {}
    visible = {"titulo": "Transmisiones"}

    def mostrar(titulo):
        anterior = paneles[visible["titulo"]]
        if isinstance(anterior, Modulo) and not anterior.guardar():
            return
        anterior.grid_remove()
        panel = paneles[titulo]
        if isinstance(panel, Modulo):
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
    mostrar("Transmisiones")

    def cerrar():
        if all(p.guardar() for p in paneles.values() if isinstance(p, Modulo)):
            ventana.destroy()

    def reloj():
        paneles["Resúmenes"].revisar_dia()
        ventana.after(60000, reloj)

    ventana.protocol("WM_DELETE_WINDOW", cerrar)
    reloj()
