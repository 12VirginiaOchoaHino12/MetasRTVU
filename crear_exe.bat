@echo off
setlocal

:: Generar el ejecutable con PyInstaller
echo Generando ejecutable con PyInstaller...
pyinstaller --noconfirm --clean main.py --name MetasRTVU --distpath dist --workpath build

if errorlevel 1 (
    echo ERROR: Falló la generación del ejecutable.
    goto fin
)

:: Copiar recursos junto al .exe
echo Copiando recursos junto al ejecutable...
copy "logo.png" "dist\MetasRTVU\"
copy "fondo_encabezado.png" "dist\MetasRTVU\"
copy "fondo_copiar.png" "dist\MetasRTVU\"
copy "metas.json" "dist\MetasRTVU\"
copy "metas_manana.json" "dist\MetasRTVU\"
copy "metas_tarde.json" "dist\MetasRTVU\"

if errorlevel 1 (
    echo ERROR: Falló la copia de recursos.
    goto fin
)

echo Listo. Ejecutables y recursos en dist\MetasRTVU\

:fin
endlocal
