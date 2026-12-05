import tkinter as tk
from tkinter import ttk, font as tkfont
import re
import sys
import unicodedata
from pathlib import Path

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
    CARPETA = Path(__file__).resolve().parent.parent

ARCHIVO_METAS = CARPETA / "metas.json"

# --- IMÁGENES (todas opcionales; ponlas en la misma carpeta del programa) ---
ARCHIVO_FONDO_ENCABEZADO = CARPETA / "fondo_encabezado.png"
ARCHIVO_FONDO_COPIAR = CARPETA / "fondo_copiar.png"
ARCHIVO_LOGO = CARPETA / "logo.png"
ARCHIVO_FACEBOOK = CARPETA / "facebook.png"
ARCHIVO_ICONO = CARPETA / "icono.png"
CARPETA_ICONOS = CARPETA / "iconos"
ALTO_ENCABEZADO = 92
ALTO_BOTON_COPIAR = 46
MOSTRAR_LOGO_ENCABEZADO = True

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


def crear_encabezado(padre, titulo="METAS"):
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
            lienzo, x, y_titulo, titulo,
            fuente_titulo, "#FFFFFF", anchor="w"
        )
        derecha = lienzo.bbox(id_titulo)[2]

        # Separador rojo entre las dos partes del título
        lienzo.create_rectangle(
            derecha + 14, y_titulo - 16, derecha + 18, y_titulo + 16,
            fill=C_ROJO, outline=""
        )
        texto_con_sombra(
            lienzo, derecha + 32, y_titulo, "Facebook",
            fuente_titulo, "#6FB0FF", anchor="w"
        )
        texto_con_sombra(
            lienzo, x, centro + 26,
            "UTO",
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
