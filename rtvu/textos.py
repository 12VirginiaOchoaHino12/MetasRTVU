from datetime import date

DIAS = [
    "lunes", "martes", "miércoles", "jueves",
    "viernes", "sábado", "domingo"
]

MESES = [
    "enero", "febrero", "marzo", "abril",
    "mayo", "junio", "julio", "agosto",
    "septiembre", "octubre", "noviembre", "diciembre"
]

EMOJIS_NUMEROS = [
    "0️⃣", "1️⃣", "2️⃣", "3️⃣", "4️⃣",
    "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟",
]


def fecha_espanol(fecha):
    dia = DIAS[fecha.weekday()].capitalize()
    mes = MESES[fecha.month - 1]
    return f"{dia}, {fecha.day} de {mes} de {fecha.year}"


def reemplazar_variables(texto, fecha=None, enlace=""):
    """Reemplaza solo {fecha} y {enlace} sin alterar el resto del texto."""
    if fecha is None:
        fecha = date.today()
    resultado = texto.replace("{fecha}", fecha_espanol(fecha))
    resultado = resultado.replace("{enlace}", str(enlace))
    return resultado
