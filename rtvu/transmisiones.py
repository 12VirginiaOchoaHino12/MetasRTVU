import tkinter as tk
from tkinter import ttk, messagebox
import json
import re
import unicodedata
import getpass
from pathlib import Path
from datetime import date

from rtvu.comun import (
    CARPETA,
    ARCHIVO_METAS,
    ARCHIVO_FONDO_ENCABEZADO,
    ARCHIVO_FONDO_COPIAR,
    ARCHIVO_LOGO,
    ARCHIVO_FACEBOOK,
    ARCHIVO_ICONO,
    CARPETA_ICONOS,
    ALTO_ENCABEZADO,
    ALTO_BOTON_COPIAR,
    MOSTRAR_LOGO_ENCABEZADO,
    C_AZUL,
    C_AZUL_OSC,
    C_AZUL_CLARO,
    C_ROJO,
    C_FONDO,
    C_PANEL,
    C_BORDE,
    C_TEXTO,
    C_SUAVE,
    C_HOVER,
    FUENTE,
    TEXTO_PIE,
    cargar_imagen,
    icono_programa,
    aplicar_estilos,
    crear_boton,
    crear_encabezado,
    crear_boton_imagen,
    barra_tricolor,
    estilo_entrada,
    estilo_texto,
)
from rtvu.almacen import AlmacenModulo, ConflictoRevision, ElementoNoEncontrado
from rtvu.textos import fecha_espanol, DIAS, MESES

USUARIO = getpass.getuser() or "usuario"
almacen = AlmacenModulo("transmisiones", CARPETA)

# --- Importar metas.json una sola vez al inicio (solo lectura, sin modificarlo) ---
if not almacen.listar(incluir_eliminados=True) and ARCHIVO_METAS.exists():
    try:
        with open(ARCHIVO_METAS, "r", encoding="utf-8") as archivo:
            datos_iniciales = json.load(archivo)
        if isinstance(datos_iniciales, list):
            for m in datos_iniciales:
                if (
                    isinstance(m, dict)
                    and isinstance(m.get("nombre"), str)
                    and isinstance(m.get("plantilla"), str)
                ):
                    almacen.agregar(
                        {"nombre": m["nombre"], "plantilla": m["plantilla"]},
                        "sistema",
                    )
    except Exception:
        pass


# ==========================================
# MENSAJES EN LA BARRA INFERIOR
# ==========================================

trabajo_mensaje = {"id": None}


def mensaje(texto):
    estado.config(text=texto)

    if trabajo_mensaje["id"] is not None:
        ventana.after_cancel(trabajo_mensaje["id"])

    trabajo_mensaje["id"] = ventana.after(
        5000, lambda: estado.config(text=TEXTO_PIE)
    )


# ==========================================
# LISTA DE METAS Y ARRASTRAR PARA ORDENAR
# ==========================================

mapa_iid = {}   # id de fila (id del elemento) -> elemento de almacen


def actualizar_lista(seleccion_id=None):
    tree.delete(*tree.get_children())
    mapa_iid.clear()

    elementos = almacen.listar()
    for elem in elementos:
        iid = elem["id"]
        mapa_iid[iid] = elem
        nombre = elem["datos"].get("nombre", "")
        tree.insert(
            "", "end", iid=iid,
            text="   " + nombre,
            image=icono_programa(nombre) or "",
            values=("›",)
        )

    if elementos:
        if seleccion_id and seleccion_id in mapa_iid:
            tree.selection_set(seleccion_id)
            tree.focus(seleccion_id)
            tree.see(seleccion_id)
        else:
            tree.selection_set(elementos[0]["id"])
            tree.focus(elementos[0]["id"])
            tree.see(elementos[0]["id"])


def indice_seleccionado():
    seleccion = tree.selection()
    if not seleccion:
        return None
    return seleccion[0]


def meta_seleccionada():
    seleccion = tree.selection()
    if not seleccion:
        return None
    return mapa_iid.get(seleccion[0])


arrastre = {"iid": None, "movido": False, "previo": None}


def arrastre_inicio(event):
    iid = tree.identify_row(event.y)
    arrastre["iid"] = iid or None
    arrastre["movido"] = False
    arrastre["previo"] = list(mapa_iid.keys())


def arrastre_mover(event):
    origen = arrastre["iid"]

    if not origen:
        return

    destino = tree.identify_row(event.y)

    if not destino:
        hijos = tree.get_children()
        if not hijos:
            return
        destino = hijos[0] if event.y < 0 else hijos[-1]

    if destino != origen:
        tree.move(origen, "", tree.index(destino))
        tree.see(origen)
        tree.config(cursor="hand2")
        arrastre["movido"] = True

    return "break"


def arrastre_fin(event):
    if arrastre["movido"]:
        ids_orden = tree.get_children()
        try:
            almacen.reordenar(ids_orden, USUARIO)
            mensaje("Orden actualizado.")
        except Exception as error:
            messagebox.showerror(
                "Error al guardar",
                f"No se pudo guardar el nuevo orden:\n{error}"
            )

    arrastre["iid"] = None
    arrastre["movido"] = False
    tree.config(cursor="")


# ==========================================
# CREAR Y EDITAR METAS
# ==========================================

def abrir_editor(elemento=None):
    """elemento: dict de almacen al editar, None al crear."""
    nueva = elemento is None

    if nueva:
        nombre_inicial = ""
        texto_inicial = ""
        revision_actual = 1
        id_actual = None
    else:
        nombre_inicial = elemento["datos"]["nombre"]
        texto_inicial = elemento["datos"]["plantilla"]
        revision_actual = elemento["revision"]
        id_actual = elemento["id"]

    editor = tk.Toplevel(ventana)
    editor.title("Nueva meta" if nueva else "Editar meta")
    ancho = min(700, ventana.winfo_screenwidth() - 60)
    alto = min(570, ventana.winfo_screenheight() - 120)
    x = (ventana.winfo_screenwidth() - ancho) // 2
    y = max(10, (ventana.winfo_screenheight() - alto) // 2 - 30)
    editor.geometry(f"{ancho}x{alto}+{x}+{y}")
    editor.minsize(420, 340)
    editor.configure(bg=C_FONDO)
    editor.transient(ventana)
    editor.grab_set()

    # Encabezado
    cab = tk.Frame(editor, bg=C_AZUL)
    cab.pack(side="top", fill="x")
    editor.logo_ref = cargar_imagen(ARCHIVO_LOGO, 34)
    if editor.logo_ref is not None:
        tk.Label(cab, image=editor.logo_ref,
                 bg=C_AZUL).pack(side="left", padx=(18, 10), pady=8)
    tk.Label(
        cab,
        text="Nueva meta" if nueva else "Editar meta",
        font=(FUENTE, 13, "bold"),
        bg=C_AZUL,
        fg="#FFFFFF"
    ).pack(side="left", padx=(0 if editor.logo_ref else 18, 0), pady=12)
    tk.Frame(editor, bg=C_ROJO, height=3).pack(side="top", fill="x")

    # Botones: se fijan abajo ANTES que el área de texto,
    # así nunca quedan fuera de la ventana.
    botones = tk.Frame(editor, bg=C_FONDO)
    botones.pack(side="bottom", fill="x", padx=18, pady=14)

    tk.Label(
        editor, text="Nombre del programa",
        font=(FUENTE, 10, "bold"), bg=C_FONDO, fg=C_AZUL
    ).pack(anchor="w", padx=18, pady=(16, 5))

    nombre_var = tk.StringVar(value=nombre_inicial)
    entrada_nombre = tk.Entry(editor, textvariable=nombre_var)
    estilo_entrada(entrada_nombre)
    entrada_nombre.pack(fill="x", padx=18, ipady=6)

    tk.Label(
        editor, text="Texto original de la publicación",
        font=(FUENTE, 10, "bold"), bg=C_FONDO, fg=C_AZUL
    ).pack(anchor="w", padx=18, pady=(14, 2))

    tk.Label(
        editor,
        text="Escribe {fecha} donde deba aparecer la fecha automática.",
        font=(FUENTE, 9), bg=C_FONDO, fg=C_SUAVE
    ).pack(anchor="w", padx=18, pady=(0, 5))

    area = tk.Text(
        editor,
        wrap="word",
        font=(FUENTE, 10),
        padx=10,
        pady=10,
        undo=True
    )
    estilo_texto(area)
    area.pack(fill="both", expand=True, padx=18, pady=5)
    area.insert("1.0", texto_inicial)

    def guardar_editor():
        nombre = nombre_var.get().strip()
        texto = area.get("1.0", "end-1c")

        if not nombre:
            messagebox.showwarning(
                "Falta el nombre",
                "Escribe el nombre del programa.",
                parent=editor
            )
            return

        if not texto.strip():
            messagebox.showwarning(
                "Falta el texto",
                "Escribe el contenido de la meta.",
                parent=editor
            )
            return

        nuevos_datos = {"nombre": nombre, "plantilla": texto}

        if nueva:
            try:
                almacen.agregar(nuevos_datos, USUARIO)
            except Exception as error:
                messagebox.showerror(
                    "Error al guardar",
                    f"No se pudo guardar la meta:\n{error}",
                    parent=editor
                )
                return
        else:
            try:
                almacen.modificar(id_actual, nuevos_datos, revision_actual, USUARIO)
            except ConflictoRevision:
                # Guardar como copia y avisar
                datos_copia = dict(nuevos_datos)
                datos_copia["nombre"] = nombre + " (copia)"
                try:
                    almacen.agregar(datos_copia, USUARIO)
                except Exception as error:
                    messagebox.showerror(
                        "Error al guardar",
                        f"No se pudo guardar la copia:\n{error}",
                        parent=editor
                    )
                    return
                messagebox.showwarning(
                    "Conflicto de versión",
                    "Otro usuario modificó esta meta. "
                    "Se guardó como una copia con el nombre «"
                    + nombre + " (copia)»."
                )
            except ElementoNoEncontrado as error:
                messagebox.showerror("Error", str(error), parent=editor)
                return
            except Exception as error:
                messagebox.showerror(
                    "Error al guardar",
                    f"No se pudo guardar la meta:\n{error}",
                    parent=editor
                )
                return

        actualizar_lista()
        actualizar_vista()
        mensaje("Meta guardada correctamente.")
        editor.destroy()

    crear_boton(
        botones, "GUARDAR", guardar_editor, "primario", padx=22, pady=9
    ).pack(side="right", padx=(8, 0))

    crear_boton(
        botones, "CANCELAR", editor.destroy, "secundario", padx=22, pady=9
    ).pack(side="right")

    entrada_nombre.focus_set()


def editar_meta():
    seleccion = tree.selection()
    if not seleccion:
        messagebox.showinfo(
            "Selecciona una meta",
            "Primero selecciona una meta de la lista."
        )
        return
    elem = mapa_iid.get(seleccion[0])
    if elem is None:
        return
    abrir_editor(elem)


def eliminar_meta(event=None):
    seleccion = tree.selection()
    if not seleccion:
        messagebox.showinfo(
            "Selecciona una meta",
            "Primero selecciona la meta que quieres eliminar."
        )
        return
    elem = mapa_iid.get(seleccion[0])
    if elem is None:
        return
    nombre = elem["datos"]["nombre"]

    if not messagebox.askyesno(
        "Eliminar meta",
        f"¿Seguro que quieres eliminar «{nombre}»?\n"
        "Se moverá a la papelera y se podrá restaurar.",
        icon="warning"
    ):
        return

    try:
        almacen.eliminar_a_papelera(elem["id"], USUARIO)
    except ElementoNoEncontrado as error:
        messagebox.showerror("Error", str(error))
        return
    except Exception as error:
        messagebox.showerror(
            "Error al guardar",
            f"No se pudo eliminar la meta:\n{error}"
        )
        return

    actualizar_lista()
    actualizar_vista()
    mensaje(f"Meta «{nombre}» enviada a la papelera.")


def duplicar_meta():
    seleccion = tree.selection()
    if not seleccion:
        messagebox.showinfo(
            "Selecciona una meta",
            "Primero selecciona la meta que quieres duplicar."
        )
        return
    elem = mapa_iid.get(seleccion[0])
    if elem is None:
        return
    datos = dict(elem["datos"])
    datos["nombre"] = datos["nombre"] + " (copia)"
    try:
        almacen.agregar(datos, USUARIO)
    except Exception as error:
        messagebox.showerror(
            "Error al duplicar",
            f"No se pudo duplicar la meta:\n{error}"
        )
        return
    actualizar_lista()
    mensaje("Meta duplicada.")


# ==========================================
# PAPELERA
# ==========================================

def ver_papelera():
    elementos = almacen.listar(incluir_eliminados=True)
    papelera = [e for e in elementos if e.get("eliminado")]

    win = tk.Toplevel(ventana)
    win.title("Papelera")
    ancho = min(700, ventana.winfo_screenwidth() - 60)
    alto = min(400, ventana.winfo_screenheight() - 120)
    x = (ventana.winfo_screenwidth() - ancho) // 2
    y = max(10, (ventana.winfo_screenheight() - alto) // 2 - 30)
    win.geometry(f"{ancho}x{alto}+{x}+{y}")
    win.configure(bg=C_FONDO)
    win.transient(ventana)
    win.grab_set()

    tk.Label(
        win, text="Papelera",
        font=(FUENTE, 13, "bold"), bg=C_FONDO, fg=C_AZUL
    ).pack(anchor="w", padx=18, pady=(16, 8))

    if not papelera:
        tk.Label(
            win, text="No hay elementos en la papelera.",
            font=(FUENTE, 10), bg=C_FONDO, fg=C_TEXTO
        ).pack(anchor="w", padx=18, pady=10)
        crear_boton(win, "CERRAR", win.destroy, "secundario", padx=22, pady=9).pack(anchor="e", padx=18, pady=14)
        return

    marco = tk.Frame(win, bg=C_PANEL, highlightthickness=1, highlightbackground=C_BORDE)
    marco.pack(fill="both", expand=True, padx=18, pady=(0, 10))

    tree_pap = ttk.Treeview(
        marco, style="Metas.Treeview", show="tree", selectmode="browse"
    )
    tree_pap.column("#0", stretch=True, minwidth=150)
    tree_pap.pack(side="left", fill="both", expand=True)

    barra = ttk.Scrollbar(marco, orient="vertical", command=tree_pap.yview)
    tree_pap.config(yscrollcommand=barra.set)
    barra.pack(side="right", fill="y")

    mapa_pap = {}
    for elem in papelera:
        iid = elem["id"]
        mapa_pap[iid] = elem
        nombre = elem["datos"].get("nombre", "")
        fecha_eli = elem.get("fecha_eliminado", "")
        tree_pap.insert(
            "", "end", iid=iid,
            text="   " + nombre,
            values=(fecha_eli,)
        )

    def restaurar_sel():
        sel = tree_pap.selection()
        if not sel:
            return
        elem = mapa_pap.get(sel[0])
        if elem is None:
            return
        try:
            almacen.restaurar(elem["id"], USUARIO)
        except ElementoNoEncontrado as error:
            messagebox.showerror("Error", str(error), parent=win)
            return
        actualizar_lista()
        actualizar_vista()
        win.destroy()
        mensaje(f"Meta «{elem['datos']['nombre']}» restaurada.")

    btn_frame = tk.Frame(win, bg=C_FONDO)
    btn_frame.pack(fill="x", padx=18, pady=(0, 14))
    btn_frame.columnconfigure(0, weight=1, uniform="botones")
    btn_frame.columnconfigure(1, weight=1, uniform="botones")

    crear_boton(
        btn_frame, "Restaurar", restaurar_sel, "primario", padx=22, pady=9
    ).grid(row=0, column=0, sticky="ew", padx=(0, 4))

    crear_boton(
        btn_frame, "CERRAR", win.destroy, "secundario", padx=22, pady=9
    ).grid(row=0, column=1, sticky="ew", padx=(4, 0))


# ==========================================
# FECHA AUTOMÁTICA Y VISTA PREVIA
# ==========================================

def obtener_fecha():
    if usar_fecha_manual.get():
        try:
            return date.fromisoformat(fecha_var.get().strip())
        except ValueError:
            return None
    return date.today()


def actualizar_vista(event=None):
    fecha = obtener_fecha()
    meta = meta_seleccionada()

    vista.config(state="normal")
    vista.delete("1.0", tk.END)

    if meta is None:
        vista.insert("1.0", "Crea o selecciona una meta.")
    elif fecha is None:
        vista.insert(
            "1.0",
            "Fecha no válida. Usa el formato AAAA-MM-DD."
        )
    else:
        texto = meta["datos"]["plantilla"].replace(
            "{fecha}",
            fecha_espanol(fecha)
        )
        vista.insert("1.0", texto)

        # Hashtags en azul
        for coincidencia in re.finditer(r"#\w+", texto):
            vista.tag_add(
                "hashtag",
                f"1.0+{coincidencia.start()}c",
                f"1.0+{coincidencia.end()}c"
            )

    vista.config(state="disabled")


def cambiar_modo_fecha():
    fecha_var.set(date.today().isoformat())

    if usar_fecha_manual.get():
        entrada_fecha.config(state="normal")
        mensaje("Puedes introducir otra fecha.")
    else:
        entrada_fecha.config(state="disabled")
        mensaje("Usando la fecha del reloj de Windows.")

    actualizar_vista()


def comprobar_reloj():
    if not usar_fecha_manual.get():
        fecha_var.set(date.today().isoformat())
        actualizar_vista()
    ventana.after(10000, comprobar_reloj)


# ==========================================
# COPIAR PARA FACEBOOK
# ==========================================

def copiar_meta():
    meta = meta_seleccionada()

    if meta is None:
        messagebox.showinfo(
            "Sin meta",
            "Primero crea o selecciona una meta."
        )
        return

    fecha = obtener_fecha()

    if fecha is None:
        messagebox.showwarning(
            "Fecha no válida",
            "Introduce una fecha válida, por ejemplo 2026-10-14."
        )
        return

    texto = meta["datos"]["plantilla"].replace(
        "{fecha}",
        fecha_espanol(fecha)
    )

    try:
        ventana.clipboard_clear()
        ventana.clipboard_append(texto)
        ventana.update()
        mensaje("Meta copiada. Ya puedes pegarla en Facebook.")
    except tk.TclError as error:
        messagebox.showerror(
            "Error al copiar",
            f"No se pudo acceder al portapapeles:\n{error}"
        )


# ==========================================
# INTERFAZ PRINCIPAL
# ==========================================

ventana = tk.Tk()
ventana.title("Metas — Facebook")
_ancho = min(1100, ventana.winfo_screenwidth() - 40)
_alto = min(760, ventana.winfo_screenheight() - 110)
ventana.geometry(
    f"{_ancho}x{_alto}+"
    f"{(ventana.winfo_screenwidth() - _ancho) // 2}+10"
)
ventana.minsize(760, 480)
ventana.configure(bg=C_FONDO)

aplicar_estilos()

icono_img = cargar_imagen(ARCHIVO_ICONO, 64)
if icono_img is not None:
    ventana.iconphoto(True, icono_img)

ventana.columnconfigure(0, weight=1)
ventana.rowconfigure(1, weight=1)

# ---- Encabezado: imagen de fondo + letras encima ----
contenedor_header = tk.Frame(ventana, bg=C_AZUL)
contenedor_header.grid(row=0, column=0, sticky="ew")

crear_encabezado(contenedor_header, titulo="METAS").pack(fill="x")
tk.Frame(contenedor_header, bg=C_ROJO, height=3).pack(fill="x")

# ---- Contenido principal ----
principal = tk.Frame(ventana, bg=C_FONDO)
principal.grid(row=1, column=0, sticky="nsew", padx=20, pady=(10, 6))
principal.columnconfigure(0, weight=1, minsize=300)
principal.columnconfigure(1, weight=3)
principal.rowconfigure(0, weight=1)

# ---- Panel izquierdo: lista de programas ----
panel_izquierdo = tk.Frame(principal, bg=C_FONDO)
panel_izquierdo.grid(row=0, column=0, sticky="nsew")
panel_izquierdo.rowconfigure(1, weight=1)
panel_izquierdo.columnconfigure(0, weight=1)

tk.Label(
    panel_izquierdo, text="PROGRAMAS",
    font=(FUENTE, 10, "bold"), bg=C_FONDO, fg=C_AZUL
).grid(row=0, column=0, sticky="w", pady=(0, 8))

marco_lista = tk.Frame(
    panel_izquierdo, bg=C_PANEL,
    highlightthickness=1, highlightbackground=C_BORDE
)
marco_lista.grid(row=1, column=0, sticky="nsew")

tree = ttk.Treeview(
    marco_lista,
    style="Metas.Treeview",
    show="tree",
    columns=("flecha",),
    selectmode="browse"
)
tree.column("#0", stretch=True, minwidth=150)
tree.column("flecha", width=36, stretch=False, anchor="e")

barra = ttk.Scrollbar(marco_lista, orient="vertical", command=tree.yview)
tree.config(yscrollcommand=barra.set)
barra.pack(side="right", fill="y")
tree.pack(side="left", fill="both", expand=True)

botones_izquierda = tk.Frame(panel_izquierdo, bg=C_FONDO)
botones_izquierda.grid(row=2, column=0, sticky="ew", pady=(10, 0))

for _columna in range(4):
    botones_izquierda.columnconfigure(_columna, weight=1, uniform="botones")

crear_boton(
    botones_izquierda, "＋ Nueva", lambda: abrir_editor(), "primario"
).grid(row=0, column=0, sticky="ew", padx=(0, 4))

crear_boton(
    botones_izquierda, "✎ Editar", editar_meta, "secundario"
).grid(row=0, column=1, sticky="ew", padx=2)

crear_boton(
    botones_izquierda, "📋 Duplicar", duplicar_meta, "secundario"
).grid(row=0, column=2, sticky="ew", padx=2)

crear_boton(
    botones_izquierda, "🗑 Papelera", ver_papelera, "peligro"
).grid(row=0, column=3, sticky="ew", padx=(4, 0))

# ---- Panel derecho: vista previa ----
panel_derecho = tk.Frame(
    principal, bg=C_PANEL,
    highlightthickness=1, highlightbackground=C_BORDE
)
panel_derecho.grid(row=0, column=1, sticky="nsew", padx=(18, 0))

contenido = tk.Frame(panel_derecho, bg=C_PANEL)
contenido.pack(fill="both", expand=True, padx=20, pady=10)
contenido.columnconfigure(0, weight=1)
contenido.rowconfigure(2, weight=1)

# Título "Vista previa" + ícono de Facebook
fila_titulo = tk.Frame(contenido, bg=C_PANEL)
fila_titulo.grid(row=0, column=0, sticky="ew")

tk.Label(
    fila_titulo, text="Vista previa",
    font=(FUENTE, 15, "bold"), bg=C_PANEL, fg=C_AZUL
).pack(side="left")

facebook_img = cargar_imagen(ARCHIVO_FACEBOOK, 36)
if facebook_img is not None:
    tk.Label(
        fila_titulo, image=facebook_img, bg=C_PANEL
    ).pack(side="left", padx=(14, 0))
else:
    tk.Label(
        fila_titulo, text="f", font=(FUENTE, 15, "bold"),
        bg=C_AZUL_CLARO, fg="#FFFFFF", width=2
    ).pack(side="left", padx=(14, 0))

# Fecha
fila_fecha = tk.Frame(contenido, bg=C_PANEL)
fila_fecha.grid(row=1, column=0, sticky="ew", pady=(6, 8))

usar_fecha_manual = tk.BooleanVar(value=False)
fecha_var = tk.StringVar(value=date.today().isoformat())

tk.Checkbutton(
    fila_fecha, text="Elegir otra fecha",
    variable=usar_fecha_manual, command=cambiar_modo_fecha,
    font=(FUENTE, 10), bg=C_PANEL, fg=C_TEXTO,
    activebackground=C_PANEL, activeforeground=C_TEXTO,
    selectcolor="#FFFFFF", cursor="hand2"
).pack(side="left")

entrada_fecha = tk.Entry(
    fila_fecha, textvariable=fecha_var, width=13, state="disabled",
    disabledbackground=C_HOVER, disabledforeground=C_SUAVE
)
estilo_entrada(entrada_fecha)
entrada_fecha.pack(side="left", padx=10, ipady=4)
entrada_fecha.bind("<KeyRelease>", actualizar_vista)

tk.Label(
    fila_fecha, text="AAAA-MM-DD",
    font=(FUENTE, 9), bg=C_PANEL, fg=C_SUAVE
).pack(side="left")

# Tarjeta de la publicación, enmarcada con líneas azul / blanco / rojo
tarjeta = tk.Frame(contenido, bg=C_PANEL)
tarjeta.grid(row=2, column=0, sticky="nsew")
tarjeta.columnconfigure(1, weight=1)
tarjeta.rowconfigure(1, weight=1)

barra_tricolor(tarjeta, True).grid(row=0, column=0, columnspan=4, sticky="ew")
barra_tricolor(tarjeta, False).grid(row=1, column=0, sticky="ns")
barra_tricolor(tarjeta, False).grid(row=1, column=3, sticky="ns")
barra_tricolor(tarjeta, True).grid(row=2, column=0, columnspan=4, sticky="ew")

vista = tk.Text(
    tarjeta,
    wrap="word",
    font=(FUENTE, 11),
    padx=16,
    pady=8,
    undo=False
)
estilo_texto(vista)
vista.config(highlightthickness=0)
vista.tag_configure(
    "hashtag", foreground=C_AZUL_CLARO, font=(FUENTE, 11, "bold")
)
vista.grid(row=1, column=1, sticky="nsew", padx=(6, 0), pady=6)

barra_vista = ttk.Scrollbar(
    tarjeta, orient="vertical", command=vista.yview
)
barra_vista.grid(row=1, column=2, sticky="ns", pady=6)
vista.config(yscrollcommand=barra_vista.set, state="disabled")

crear_boton_imagen(
    contenido, "⧉   Copiar meta", copiar_meta,
    ARCHIVO_FONDO_COPIAR, ALTO_BOTON_COPIAR
).grid(row=3, column=0, sticky="ew", pady=(8, 0))

# ---- Barra inferior ----
estado = tk.Label(
    ventana, text=TEXTO_PIE, font=(FUENTE, 9),
    bg=C_PANEL, fg=C_AZUL, anchor="w",
    padx=20, pady=8
)
estado.grid(row=2, column=0, sticky="ew")

# ---- Eventos ----
tree.bind("<<TreeviewSelect>>", actualizar_vista)
tree.bind("<ButtonPress-1>", arrastre_inicio, add="+")
tree.bind("<B1-Motion>", arrastre_mover)
tree.bind("<ButtonRelease-1>", arrastre_fin, add="+")
tree.bind("<Delete>", eliminar_meta)

actualizar_lista()
actualizar_vista()
comprobar_reloj()

ventana.mainloop()
