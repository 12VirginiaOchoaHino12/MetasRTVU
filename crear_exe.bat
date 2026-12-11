@echo off
setlocal

:: 1) Crear el icono de la aplicación a partir de logo.png
echo Creando icono...
python crear_icono.py
if errorlevel 1 (
    echo ERROR: No se pudo crear el icono.
    goto fin
)

:: 2) Generar el programa SIN ventana negra (--noconsole) y con icono
echo Generando ejecutable con PyInstaller...
pyinstaller --noconfirm --noconsole --clean --icon icono.ico main.py --name MetasRTVU --distpath dist --workpath build

if errorlevel 1 (
    echo ERROR: Fallo la generacion del ejecutable.
    goto fin
)

:: 3) Copiar las imagenes junto al .exe
::    No se copian los .json: los datos compartidos no se tocan.
echo Copiando recursos junto al ejecutable...
copy "logo.png" "dist\MetasRTVU\"
copy "fondo_encabezado.png" "dist\MetasRTVU\"
copy "fondo_copiar.png" "dist\MetasRTVU\"

if errorlevel 1 (
    echo ERROR: Fallo la copia de recursos.
    goto fin
)

echo Listo. Programa nuevo en dist\MetasRTVU\

:fin
endlocal
