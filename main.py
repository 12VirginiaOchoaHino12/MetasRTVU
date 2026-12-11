import tkinter as tk
from tkinter import ttk, messagebox, font as tkfont
import json
import re
import os
import sys
import unicodedata
from pathlib import Path
from datetime import date

# Pantalla nítida en Windows (evita texto borroso)
try:
    import ctypes
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass

# ==========================================
# CONFIGURACIÓN Y ARCHIVOS
# ==========================================

if getattr(sys, "frozen", False):
    CARPETA = Path(sys.executable).resolve().parent
else:
    CARPETA = Path(__file__).resolve().parent

class _RegistroErrores:
    """Sin ventana negra los errores no tienen dónde mostrarse:
    se guardan en errores_<PC>.log junto al programa."""

    def write(self, texto):
        try:
            nombre = f"errores_{os.environ.get('COMPUTERNAME', 'PC')}.log"
            with open(CARPETA / nombre, "a", encoding="utf-8") as archivo:
                archivo.write(texto)
        except OSError:
            pass
        return len(texto)

    def flush(self):
        pass

    def isatty(self):
        return False


if getattr(sys, "frozen", False):
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w")
    sys.stderr = _RegistroErrores()


ARCHIVO_METAS_ANTIGUO = CARPETA / "metas.json"
ARCHIVOS_TURNO = {
    "manana": CARPETA / "metas_manana.json",
    "tarde": CARPETA / "metas_tarde.json",
}
TITULOS_TURNO = {
    "manana": "METAS DE LA MAÑANA",
    "tarde": "METAS DE LA TARDE",
}
ARCHIVO_METAS = ARCHIVOS_TURNO["manana"]

# --- IMÁGENES (todas opcionales; ponlas en la misma carpeta del programa) ---
# Las letras siempre las dibuja el programa ENCIMA de estas imágenes.
ARCHIVO_FONDO_ENCABEZADO = CARPETA / "fondo_encabezado.png"  # fondo de arriba
ARCHIVO_FONDO_COPIAR = CARPETA / "fondo_copiar.png"          # fondo del botón Copiar meta
ARCHIVO_LOGO = CARPETA / "logo.png"               # logo a la izquierda del encabezado
ARCHIVO_FACEBOOK = CARPETA / "facebook.png"       # ícono junto a "Vista previa"
ARCHIVO_ICONO = CARPETA / "icono.png"             # ícono de la ventana
CARPETA_ICONOS = CARPETA / "iconos"               # íconos de cada programa
ALTO_ENCABEZADO = 92                              # alto de la franja de arriba
ALTO_BOTON_COPIAR = 46                            # alto del botón Copiar meta
MOSTRAR_LOGO_ENCABEZADO = True                    # False si el logo ya va en tu imagen

# Colores
C_AZUL = "#1132B4"
C_AZUL_OSC = "#000000"
C_AZUL_CLARO = "#0E09A3"
C_ROJO = "#E11D2E"
C_FONDO = "#EAF0F9"
C_PANEL = "#FFFFFF"
C_BORDE = "#D3DDEE"
C_TEXTO = "#000000"
C_SUAVE = "#120097"
C_HOVER = "#E8EEF9"

FUENTE = "Segoe UI"
TEXTO_PIE = "Radio y Televisión Universitaria - Universidad Técnica de Oruro"

DIAS = [
    "lunes", "martes", "miércoles", "jueves",
    "viernes", "sábado", "domingo"
]

MESES = [
    "enero", "febrero", "marzo", "abril",
    "mayo", "junio", "julio", "agosto",
    "septiembre", "octubre", "noviembre", "diciembre"
]


def fecha_espanol(fecha):
    dia = DIAS[fecha.weekday()].capitalize()
    mes = MESES[fecha.month - 1]
    return f"{dia}, {fecha.day} de {mes} de {fecha.year}"


def cargar_metas():
    if not ARCHIVO_METAS.exists():
        return []

    with open(ARCHIVO_METAS, "r", encoding="utf-8") as archivo:
        datos = json.load(archivo)

    if not isinstance(datos, list):
        raise ValueError("El archivo metas.json debe contener una lista.")

    for meta in datos:
        if not isinstance(meta, dict):
            raise ValueError("Hay una meta con formato incorrecto.")
        if not isinstance(meta.get("nombre"), str):
            raise ValueError("Una meta no tiene un nombre válido.")
        if not isinstance(meta.get("plantilla"), str):
            raise ValueError("Una meta no tiene un texto válido.")

    return datos


def guardar_metas():
    temporal = ARCHIVO_METAS.with_suffix(".tmp")

    with open(temporal, "w", encoding="utf-8") as archivo:
        json.dump(
            metas,
            archivo,
            ensure_ascii=False,
            indent=4
        )

    temporal.replace(ARCHIVO_METAS)


def preparar_archivos_turno():
    """Si falta metas_manana.json o metas_tarde.json, lo crea copiando
    metas.json (que no se toca). Si no existe metas.json, crea lista vacía."""
    for ruta in ARCHIVOS_TURNO.values():
        if ruta.exists():
            continue
        if ARCHIVO_METAS_ANTIGUO.exists():
            ruta.write_text(
                ARCHIVO_METAS_ANTIGUO.read_text(encoding="utf-8"),
                encoding="utf-8"
            )
        else:
            ruta.write_text("[]", encoding="utf-8")


# ==========================================
# IMÁGENES E ÍCONOS
# ==========================================

def cargar_imagen(ruta, alto_max):
    """Carga una imagen PNG ajustada a un alto máximo.
    Usa Pillow si está instalado; si no, tkinter básico."""
    if not ruta.exists():
        return None

    try:
        from PIL import Image, ImageTk
        img = Image.open(ruta)
        if img.height > alto_max:
            ancho = int(img.width * alto_max / img.height)
            img = img.resize((ancho, alto_max), Image.LANCZOS)
        return ImageTk.PhotoImage(img)
    except ImportError:
        try:
            img = tk.PhotoImage(file=str(ruta))
            if img.height() > alto_max:
                factor = -(-img.height() // alto_max)
                img = img.subsample(factor, factor)
            return img
        except tk.TclError:
            return None
    except Exception:
        return None


def nombre_archivo(texto):
    """'A Primera Hora' -> 'a_primera_hora' (nombre del PNG del programa)."""
    texto = unicodedata.normalize("NFKD", texto)
    texto = texto.encode("ascii", "ignore").decode("ascii").lower()
    return re.sub(r"[^a-z0-9]+", "_", texto).strip("_")


cache_iconos = {}


def icono_programa(nombre):
    clave = nombre_archivo(nombre)

    if clave not in cache_iconos:
        img = cargar_imagen(CARPETA_ICONOS / f"{clave}.png", 30)
        if img is None:
            img = cargar_imagen(CARPETA_ICONOS / "predeterminado.png", 30)
        cache_iconos[clave] = img

    return cache_iconos[clave]


# ---- emojis a color para las listas (el Treeview los pinta en blanco y negro) ----
cache_emoji = {}
PALETA_EMOJI = ["#E11D2E", "#1132B4", "#F57C00", "#2E7D32", "#8E24AA", "#00897B"]


def separar_emoji(nombre):
    """'🏫 Noticiero Central' -> ('🏫', 'Noticiero Central')"""
    texto = nombre.strip()
    i = 0
    while i < len(texto) and ord(texto[i]) > 0x2000 and not texto[i].isalnum():
        i += 1
    return texto[:i], texto[i:].strip()


def icono_color(emoji, nombre, tam=28):
    """Emoji a color como imagen; sin emoji, círculo de color con la inicial."""
    clave = (emoji, "" if emoji else nombre, tam)
    if clave in cache_emoji:
        return cache_emoji[clave]
    img = None
    try:
        from PIL import Image, ImageDraw, ImageFont, ImageTk
        base = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
        dibujo = ImageDraw.Draw(base)
        try:
            if not emoji:
                raise ValueError
            fuente = ImageFont.truetype("seguiemj.ttf", 96)
            dibujo.text((64, 64), emoji, font=fuente, anchor="mm", embedded_color=True)
        except Exception:
            color = PALETA_EMOJI[sum(map(ord, nombre or emoji)) % len(PALETA_EMOJI)]
            dibujo.ellipse((6, 6, 122, 122), fill=color)
            letra = (nombre or "?")[:1].upper()
            try:
                fuente = ImageFont.truetype("segoeuib.ttf", 72)
                dibujo.text((64, 66), letra, font=fuente, anchor="mm", fill="#FFFFFF")
            except Exception:
                pass
        img = ImageTk.PhotoImage(base.resize((tam, tam), Image.Resampling.LANCZOS))
    except Exception:
        img = None
    cache_emoji[clave] = img   # guardarlo evita que Tk lo borre
    return img


# ==========================================
# ESTILOS
# ==========================================

def aplicar_estilos():
    estilo = ttk.Style()
    try:
        estilo.theme_use("clam")
    except tk.TclError:
        pass

    estilo.configure(
        "Metas.Treeview",
        background=C_PANEL, fieldbackground=C_PANEL,
        foreground="#000000", rowheight=44, borderwidth=0,
        font=(FUENTE, 12, "bold")
    )
    estilo.map(
        "Metas.Treeview",
        background=[("selected", C_AZUL)],
        foreground=[("selected", "#FFFFFF")]
    )
    estilo.layout(
        "Metas.Treeview",
        [("Treeview.treearea", {"sticky": "nswe"})]
    )

    estilo.configure(
        "Vertical.TScrollbar", background=C_BORDE,
        troughcolor=C_PANEL, bordercolor=C_PANEL,
        arrowcolor=C_SUAVE
    )


def crear_boton(padre, texto, comando, tipo="secundario", **extra):
    if tipo == "primario":
        colores = dict(
            bg=C_AZUL, fg="#FFFFFF", activebackground=C_AZUL_OSC,
            activeforeground="#FFFFFF", highlightbackground=C_AZUL
        )
    elif tipo == "peligro":
        colores = dict(
            bg=C_PANEL, fg=C_ROJO, activebackground="#FDECEE",
            activeforeground=C_ROJO, highlightbackground=C_ROJO
        )
    else:
        colores = dict(
            bg=C_PANEL, fg=C_AZUL, activebackground=C_HOVER,
            activeforeground=C_AZUL, highlightbackground=C_AZUL
        )

    extra.setdefault("font", (FUENTE, 9, "bold"))
    extra.setdefault("pady", 5)

    return tk.Button(
        padre, text=texto, command=comando,
        relief="flat", bd=0,
        highlightthickness=1, cursor="hand2",
        **colores, **extra
    )


# ==========================================
# IMÁGENES DE FONDO (encabezado y botón Copiar)
# ==========================================

def abrir_fondo(ruta):
    """Abre una imagen de fondo con Pillow. Devuelve None si no existe
    o si Pillow no está instalado."""
    if not ruta.exists():
        return None

    try:
        from PIL import Image
        return Image.open(ruta).convert("RGBA")
    except Exception:
        return None


def ajustar_fondo(original, ancho, alto):
    """Escala la imagen para cubrir todo el espacio (recorta lo que sobre)."""
    from PIL import Image, ImageTk

    factor = max(ancho / original.width, alto / original.height)
    nuevo_ancho = max(1, round(original.width * factor))
    nuevo_alto = max(1, round(original.height * factor))
    img = original.resize((nuevo_ancho, nuevo_alto), Image.LANCZOS)

    izq = (nuevo_ancho - ancho) // 2
    arriba = (nuevo_alto - alto) // 2
    img = img.crop((izq, arriba, izq + ancho, arriba + alto))

    return ImageTk.PhotoImage(img)


def texto_con_sombra(lienzo, x, y, texto, fuente, color, **opciones):
    """Escribe texto con una sombra suave para que se lea sobre cualquier foto."""
    lienzo.create_text(x + 2, y + 2, text=texto, font=fuente,
                       fill="#050F33", **opciones)
    return lienzo.create_text(x, y, text=texto, font=fuente,
                              fill=color, **opciones)


def elegir_fuente(candidatas, por_defecto=FUENTE):
    """Devuelve la primera tipografía instalada en Windows de la lista."""
    try:
        instaladas = set(tkfont.families())
    except Exception:
        return por_defecto

    for nombre in candidatas:
        if nombre in instaladas:
            return nombre

    return por_defecto


def al_redimensionar(lienzo, funcion):
    """Ejecuta `funcion` cuando cambia el ancho, sin repetirla mil veces."""
    tarea = {"id": None}

    def ejecutar():
        tarea["id"] = None
        funcion()

    def programar(event=None):
        if tarea["id"] is not None:
            lienzo.after_cancel(tarea["id"])
        tarea["id"] = lienzo.after(40, ejecutar)

    lienzo.bind("<Configure>", programar)


def crear_encabezado(padre):
    lienzo = tk.Canvas(
        padre, height=ALTO_ENCABEZADO, bg=C_AZUL,
        highlightthickness=0, bd=0
    )
    original = abrir_fondo(ARCHIVO_FONDO_ENCABEZADO)
    logo = None

    if MOSTRAR_LOGO_ENCABEZADO:
        logo = cargar_imagen(ARCHIVO_LOGO, ALTO_ENCABEZADO - 40)

    cache = {"ancho": None, "foto": None}

    def dibujar():
        ancho = lienzo.winfo_width()

        if ancho < 2:
            return

        lienzo.delete("all")

        if original is not None:
            if cache["ancho"] != ancho:
                cache["foto"] = ajustar_fondo(original, ancho, ALTO_ENCABEZADO)
                cache["ancho"] = ancho
            lienzo.create_image(0, 0, image=cache["foto"], anchor="nw")

        x = 24
        centro = ALTO_ENCABEZADO // 2

        if logo is not None:
            lienzo.create_image(x, centro, image=logo, anchor="w")
            x += logo.width() + 18

        familia = elegir_fuente(
            ["Segoe UI Black", "Arial Black", "Bahnschrift", "Segoe UI"]
        )
        peso = "normal" if familia in ("Segoe UI Black", "Arial Black") \
            else "bold"
        fuente_titulo = (familia, 25, peso)
        y_titulo = centro - 12

        id_titulo = texto_con_sombra(
            lienzo, x, y_titulo, "CENTRO DE CONTENIDOS",
            fuente_titulo, "#FFFFFF", anchor="w"
        )
        derecha = lienzo.bbox(id_titulo)[2]

        # Separador rojo entre las dos partes del título
        lienzo.create_rectangle(
            derecha + 14, y_titulo - 16, derecha + 18, y_titulo + 16,
            fill=C_ROJO, outline=""
        )
        texto_con_sombra(
            lienzo, derecha + 32, y_titulo, "RTvU",
            fuente_titulo, "#6FB0FF", anchor="w"
        )
        texto_con_sombra(
            lienzo, x, centro + 26,
            "Universidad Técnica de Oruro",
            (FUENTE, 11), "#DCE6FF", anchor="w"
        )

    al_redimensionar(lienzo, dibujar)
    lienzo.logo_ref = logo
    return lienzo


def crear_boton_imagen(padre, texto, comando, ruta_fondo, alto):
    """Botón grande con imagen de fondo opcional y letras encima."""
    lienzo = tk.Canvas(
        padre, height=alto, bg=C_AZUL,
        highlightthickness=0, bd=0, cursor="hand2"
    )
    original = abrir_fondo(ruta_fondo)
    cache = {"ancho": None, "foto": None}
    estado_boton = {"encima": False}

    def dibujar():
        ancho = lienzo.winfo_width()

        if ancho < 2:
            return

        lienzo.delete("all")

        if original is not None:
            if cache["ancho"] != ancho:
                cache["foto"] = ajustar_fondo(original, ancho, alto)
                cache["ancho"] = ancho
            lienzo.create_image(0, 0, image=cache["foto"], anchor="nw")
            if estado_boton["encima"]:
                lienzo.create_rectangle(
                    0, 0, ancho, alto, fill="#FFFFFF",
                    outline="", stipple="gray25"
                )
        else:
            lienzo.create_rectangle(
                0, 0, ancho, alto, outline="",
                fill=C_AZUL_OSC if estado_boton["encima"] else C_AZUL
            )

        texto_con_sombra(
            lienzo, ancho // 2, alto // 2, texto,
            (FUENTE, 14, "bold"), "#FFFFFF", anchor="center"
        )

    def entrar(event=None):
        estado_boton["encima"] = True
        dibujar()

    def salir(event=None):
        estado_boton["encima"] = False
        dibujar()

    def pulsar(event=None):
        comando()

    al_redimensionar(lienzo, dibujar)
    lienzo.bind("<Enter>", entrar)
    lienzo.bind("<Leave>", salir)
    lienzo.bind("<Button-1>", pulsar)
    return lienzo


def barra_tricolor(padre, horizontal=True, grosor=3):
    """Línea doble de colores: azul, blanco y rojo."""
    marco = tk.Frame(
        padre, bg="#FFFFFF",
        highlightthickness=1, highlightbackground=C_BORDE
    )

    for color in (C_AZUL, "#FFFFFF", C_ROJO):
        franja = tk.Frame(marco, bg=color, height=grosor, width=grosor)
        if horizontal:
            franja.pack(side="top", fill="x")
        else:
            franja.pack(side="left", fill="y")

    return marco


def poner_divisor(padre, izq, der, ancho_izq=300, minimo_izq=180):
    """Divisor arrastrable (cursor ↔) entre la lista de la izquierda y el panel derecho."""
    divisor = tk.PanedWindow(
        padre, orient="horizontal", bg=C_FONDO, bd=0,
        sashwidth=12, sashrelief="ridge",
        sashcursor="sb_h_double_arrow", opaqueresize=True,
    )
    divisor.lower()                       # los paneles quedan por encima
    divisor.grid(row=0, column=0, sticky="nsew")
    divisor.add(izq, minsize=minimo_izq, width=ancho_izq, stretch="never")
    divisor.add(der, minsize=320, stretch="always")
    return divisor


def estilo_entrada(widget):
    widget.config(
        bg="#FFFFFF", fg=C_TEXTO, relief="flat", bd=0,
        highlightthickness=1, highlightbackground=C_BORDE,
        highlightcolor=C_AZUL_CLARO, insertbackground=C_TEXTO,
        font=(FUENTE, 10)
    )


def estilo_texto(widget):
    widget.config(
        bg="#FFFFFF", fg=C_TEXTO, relief="flat", bd=0,
        highlightthickness=1, highlightbackground=C_BORDE,
        highlightcolor=C_AZUL_CLARO, insertbackground=C_TEXTO,
        selectbackground=C_AZUL_CLARO, selectforeground="#FFFFFF"
    )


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
# CREAR Y EDITAR METAS
# ==========================================

def abrir_editor(indice=None):
    nueva = indice is None

    if nueva:
        nombre_inicial = ""
        texto_inicial = ""
    else:
        nombre_inicial = metas[indice]["nombre"]
        texto_inicial = metas[indice]["plantilla"]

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

        if nueva:
            metas.append({
                "nombre": nombre,
                "plantilla": texto
            })
            nuevo_indice = len(metas) - 1
        else:
            metas[indice]["nombre"] = nombre
            metas[indice]["plantilla"] = texto
            nuevo_indice = indice

        try:
            guardar_metas()
        except OSError as error:
            messagebox.showerror(
                "Error al guardar",
                f"No se pudieron guardar las metas:\n{error}",
                parent=editor
            )
            return

        actualizar_lista(nuevo_indice)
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
    indice = indice_seleccionado()

    if indice is None:
        messagebox.showinfo(
            "Selecciona una meta",
            "Primero selecciona una meta de la lista."
        )
        return

    abrir_editor(indice)


def eliminar_meta(event=None):
    indice = indice_seleccionado()

    if indice is None:
        messagebox.showinfo(
            "Selecciona una meta",
            "Primero selecciona la meta que quieres eliminar."
        )
        return

    nombre = metas[indice]["nombre"]

    if not messagebox.askyesno(
        "Eliminar meta",
        f"¿Seguro que quieres eliminar «{nombre}»?\n"
        "Esta acción no se puede deshacer.",
        icon="warning"
    ):
        return

    eliminada = metas.pop(indice)

    try:
        guardar_metas()
    except OSError as error:
        metas.insert(indice, eliminada)  # deshacer si no se pudo guardar
        messagebox.showerror(
            "Error al guardar",
            f"No se pudo eliminar la meta:\n{error}"
        )
        return

    actualizar_lista(indice)
    actualizar_vista()
    mensaje(f"Meta «{nombre}» eliminada.")


# ==========================================
# LISTA DE METAS Y ARRASTRAR PARA ORDENAR
# ==========================================

mapa_iid = {}   # id de fila -> meta


def actualizar_lista(seleccion=0):
    tree.delete(*tree.get_children())
    mapa_iid.clear()

    for i, meta in enumerate(metas):
        iid = str(i)
        mapa_iid[iid] = meta
        emoji, texto = separar_emoji(meta["nombre"])
        tree.insert(
            "", "end", iid=iid,
            text="   " + texto,
            image=icono_color(emoji, texto) or icono_programa(meta["nombre"]) or "",
            values=("›",)
        )

    if metas:
        seleccion = max(0, min(seleccion, len(metas) - 1))
        tree.selection_set(str(seleccion))
        tree.focus(str(seleccion))
        tree.see(str(seleccion))


def indice_seleccionado():
    seleccion = tree.selection()

    if not seleccion:
        return None

    return tree.index(seleccion[0])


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
    arrastre["previo"] = list(metas)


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
        metas[:] = [mapa_iid[i] for i in tree.get_children()]

        try:
            guardar_metas()
            mensaje("Orden actualizado.")
        except OSError as error:
            metas[:] = arrastre["previo"]
            actualizar_lista(0)
            messagebox.showerror(
                "Error al guardar",
                f"No se pudo guardar el nuevo orden:\n{error}"
            )

    arrastre["iid"] = None
    arrastre["movido"] = False
    tree.config(cursor="")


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
        texto = meta["plantilla"].replace(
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
    # Actualiza la fecha mientras la aplicación esté abierta.
    # Si se usa una fecha manual, no la sustituye.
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

    texto = meta["plantilla"].replace(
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
ventana.title("Centro de Contenidos RTvU")
_ancho = min(985, ventana.winfo_screenwidth() - 40)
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

try:
    preparar_archivos_turno()
    metas = cargar_metas()
except (OSError, json.JSONDecodeError, ValueError) as error:
    messagebox.showerror(
        "Error al leer las metas",
        f"No se pudo leer {ARCHIVO_METAS.name}:\n{error}",
        parent=ventana
    )
    ventana.destroy()
    raise SystemExit

ventana.columnconfigure(0, weight=1)
ventana.rowconfigure(1, weight=1)

# ---- Encabezado: imagen de fondo + letras encima ----
contenedor_header = tk.Frame(ventana, bg=C_AZUL)
contenedor_header.grid(row=0, column=0, sticky="ew")

crear_encabezado(contenedor_header).pack(fill="x")
tk.Frame(contenedor_header, bg=C_ROJO, height=3).pack(fill="x")

# ---- Contenido principal ----
principal = tk.Frame(ventana, bg=C_FONDO)
principal.grid(row=1, column=0, sticky="nsew", padx=20, pady=(10, 6))
principal.columnconfigure(0, weight=1)
principal.rowconfigure(0, weight=1)

# ---- Panel izquierdo: lista de programas ----
panel_izquierdo = tk.Frame(principal, bg=C_FONDO)
panel_izquierdo.grid(row=0, column=0, sticky="nsew")
panel_izquierdo.rowconfigure(1, weight=1)
panel_izquierdo.columnconfigure(0, weight=1)

titulo_programas = tk.Label(
    panel_izquierdo, text=TITULOS_TURNO["manana"],
    font=(FUENTE, 10, "bold"), bg=C_FONDO, fg=C_AZUL
)
titulo_programas.grid(row=0, column=0, sticky="w", pady=(0, 8))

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

for _columna in range(3):
    botones_izquierda.columnconfigure(_columna, weight=1, uniform="botones")

crear_boton(
    botones_izquierda, "＋ Nueva", lambda: abrir_editor(), "primario"
).grid(row=0, column=0, sticky="ew", padx=(0, 4))

crear_boton(
    botones_izquierda, "✎ Editar", editar_meta, "secundario"
).grid(row=0, column=1, sticky="ew", padx=2)

crear_boton(
    botones_izquierda, "🗑 Eliminar", eliminar_meta, "peligro"
).grid(row=0, column=2, sticky="ew", padx=(4, 0))

# ---- Panel derecho: vista previa ----
panel_derecho = tk.Frame(
    principal, bg=C_PANEL,
    highlightthickness=1, highlightbackground=C_BORDE
)
poner_divisor(principal, panel_izquierdo, panel_derecho, 300, 180)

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


def cambiar_turno(turno):
    """Cambia entre metas de la mañana y de la tarde (misma pantalla)."""
    global ARCHIVO_METAS
    ARCHIVO_METAS = ARCHIVOS_TURNO[turno]
    metas[:] = cargar_metas()
    titulo_programas.config(text=TITULOS_TURNO[turno])
    actualizar_lista()
    actualizar_vista()


import modulos
modulos.agregar(globals())

ventana.mainloop()
