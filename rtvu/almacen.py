"""Almacenamiento compartido en red para 4 computadoras.

Un JSON por módulo. Cada elemento lleva id y revision.
Guardar: bloquear, releer, cambiar solo ese elemento, escribir atomico.
Conflicto de revision: no sobrescribir.
Incluye: agregar, modificar, eliminar a papelera, restaurar, reordenar,
versiones anteriores, aviso de quien esta editando y respaldo diario 30 dias.
"""
import json
import os
import shutil
import sys
import threading
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

if sys.platform == "win32":
    import msvcrt  # type: ignore
else:
    import fcntl  # type: ignore


class ConflictoRevision(Exception):
    """Se lanza cuando la revision enviada no coincide con la actual."""


class ElementoNoEncontrado(Exception):
    """Se lanza cuando no existe el elemento solicitado."""


class EdicionBloqueada(Exception):
    """Se lanza cuando otro usuario ya esta editando el elemento."""


class FileLock:
    """Bloqueo exclusivo de archivo entre procesos."""

    def __init__(self, ruta):
        self.ruta = Path(ruta)
        self._fd = None

    def __enter__(self):
        self._fd = os.open(str(self.ruta), os.O_RDWR | os.O_CREAT, 0o644)
        if sys.platform == "win32":
            msvcrt.locking(self._fd, msvcrt.LK_LOCK, 1)
        else:
            fcntl.flock(self._fd, fcntl.LOCK_EX)
        return self

    def __exit__(self, *args):
        if self._fd is not None:
            try:
                if sys.platform == "win32":
                    msvcrt.locking(self._fd, msvcrt.LK_UNLCK, 1)
                else:
                    fcntl.flock(self._fd, fcntl.LOCK_UN)
            except Exception:
                pass
            os.close(self._fd)
            self._fd = None


def escribir_atomico(ruta: Path, datos: Any):
    """Escribe JSON de forma atomica (archivo temporal + os.replace)."""
    ruta = Path(ruta)
    tmp = ruta.with_suffix(ruta.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as archivo:
        json.dump(datos, archivo, ensure_ascii=False, indent=2)
    os.replace(tmp, ruta)


class AlmacenModulo:
    def __init__(self, nombre_modulo: str, carpeta_red: str | Path):
        self.nombre_modulo = nombre_modulo
        self.carpeta = Path(carpeta_red)
        self.carpeta.mkdir(parents=True, exist_ok=True)
        self.ruta_json = self.carpeta / f"{nombre_modulo}.json"
        self.ruta_lock = self.carpeta / f"{nombre_modulo}.lock"
        self.carpeta_versiones = self.carpeta / "versiones" / nombre_modulo
        self.carpeta_versiones.mkdir(parents=True, exist_ok=True)
        self.carpeta_respaldos = self.carpeta / "respaldos"
        self.carpeta_respaldos.mkdir(parents=True, exist_ok=True)
        self._lock_local = threading.Lock()

    # ------------------------------------------------------------------
    # Internos
    # ------------------------------------------------------------------
    def _leer(self) -> Dict[str, Any]:
        if not self.ruta_json.exists():
            return {
                "modulo": self.nombre_modulo,
                "elementos": [],
                "editando": {},
            }
        with open(self.ruta_json, "r", encoding="utf-8") as archivo:
            return json.load(archivo)

    def _escribir(self, datos: Dict[str, Any]):
        escribir_atomico(self.ruta_json, datos)

    def _guardar_version(self, elemento: Dict[str, Any]):
        ruta_v = self.carpeta_versiones / f"{elemento['id']}_{elemento['revision']}.json"
        escribir_atomico(ruta_v, elemento)

    def _ahora_iso(self) -> str:
        return datetime.now().isoformat()

    def respaldar_si_nuevo_dia(self):
        """Crea un respaldo si es un dia nuevo desde el ultimo, y conserva 30."""
        marcador = self.carpeta_respaldos / "ultimo_respaldo.txt"
        hoy = datetime.now().strftime("%Y-%m-%d")
        if marcador.exists():
            try:
                with open(marcador, "r", encoding="utf-8") as archivo:
                    ultima = archivo.read().strip()
                if ultima == hoy:
                    return
            except Exception:
                pass

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        destino = self.carpeta_respaldos / f"{self.nombre_modulo}_{timestamp}.json"
        if self.ruta_json.exists():
            shutil.copy2(self.ruta_json, destino)

        try:
            with open(marcador, "w", encoding="utf-8") as archivo:
                archivo.write(hoy)
        except Exception:
            pass

        self._limpiar_respaldos()

    def _limpiar_respaldos(self):
        ahora = datetime.now()
        for archivo in self.carpeta_respaldos.glob(f"{self.nombre_modulo}_*.json"):
            try:
                partes = archivo.stem.split("_")
                if len(partes) < 3:
                    continue
                fecha_str = partes[-2]
                fecha = datetime.strptime(fecha_str, "%Y%m%d")
                if (ahora - fecha).days > 30:
                    archivo.unlink()
            except Exception:
                pass

    # ------------------------------------------------------------------
    # API publica
    # ------------------------------------------------------------------
    def iniciar_edicion(self, id_elemento: str, usuario: str) -> bool:
        """Avisa que un usuario empieza a editar un elemento. Retorna True si
        pudo hacerlo; False si otro usuario ya lo esta editando."""
        with FileLock(self.ruta_lock):
            datos = self._leer()
            editando = datos.setdefault("editando", {})
            if id_elemento in editando:
                return False
            editando[id_elemento] = usuario
            self._escribir(datos)
            return True

    def terminar_edicion(self, id_elemento: str, usuario: str):
        """Libera el aviso de edicion del elemento."""
        with FileLock(self.ruta_lock):
            datos = self._leer()
            editando = datos.get("editando", {})
            if editando.get(id_elemento) == usuario:
                del editando[id_elemento]
                self._escribir(datos)

    def quien_esta_editando(self, id_elemento: str) -> Optional[str]:
        """Devuelve el nombre del usuario que esta editando el elemento, o None."""
        datos = self._leer()
        return datos.get("editando", {}).get(id_elemento)

    def agregar(self, datos_elemento: Dict[str, Any], usuario: str) -> Dict[str, Any]:
        """Agrega un elemento nuevo con revision 1."""
        with FileLock(self.ruta_lock):
            datos = self._leer()
            id_nuevo = str(uuid.uuid4())
            elemento = {
                "id": id_nuevo,
                "revision": 1,
                "datos": datos_elemento,
                "eliminado": False,
                "fecha_creacion": self._ahora_iso(),
                "fecha_modificacion": self._ahora_iso(),
                "orden": len(datos["elementos"]),
            }
            datos["elementos"].append(elemento)
            self._escribir(datos)
            self.respaldar_si_nuevo_dia()
            return elemento

    def modificar(
        self,
        id_elemento: str,
        nuevos_datos: Dict[str, Any],
        revision_esperada: int,
        usuario: str,
    ) -> Dict[str, Any]:
        """Modifica solo el elemento indicado si la revision coincide.
        Lanza ConflictoRevision si no coincide."""
        with FileLock(self.ruta_lock):
            datos = self._leer()
            for i, elem in enumerate(datos["elementos"]):
                if elem["id"] == id_elemento:
                    if elem.get("eliminado"):
                        raise ElementoNoEncontrado("El elemento esta en la papelera.")
                    if elem["revision"] != revision_esperada:
                        raise ConflictoRevision(
                            f"Revision actual {elem['revision']}, "
                            f"se esperaba {revision_esperada}."
                        )
                    self._guardar_version(elem)
                    elem["datos"] = nuevos_datos
                    elem["revision"] += 1
                    elem["fecha_modificacion"] = self._ahora_iso()
                    datos["elementos"][i] = elem
                    self._escribir(datos)
                    self.respaldar_si_nuevo_dia()
                    return elem
            raise ElementoNoEncontrado(f"No se encontro el elemento {id_elemento}.")

    def eliminar_a_papelera(
        self, id_elemento: str, usuario: str
    ) -> Dict[str, Any]:
        """Marca el elemento como eliminado (papelera) sin borrarlo."""
        with FileLock(self.ruta_lock):
            datos = self._leer()
            for i, elem in enumerate(datos["elementos"]):
                if elem["id"] == id_elemento:
                    if elem.get("eliminado"):
                        raise ElementoNoEncontrado("Ya esta en la papelera.")
                    self._guardar_version(elem)
                    elem["eliminado"] = True
                    elem["fecha_eliminado"] = self._ahora_iso()
                    elem["revision"] += 1
                    datos["elementos"][i] = elem
                    self._escribir(datos)
                    self.respaldar_si_nuevo_dia()
                    return elem
            raise ElementoNoEncontrado(f"No se encontro el elemento {id_elemento}.")

    def restaurar(self, id_elemento: str, usuario: str) -> Dict[str, Any]:
        """Restaura un elemento de la papelera."""
        with FileLock(self.ruta_lock):
            datos = self._leer()
            for i, elem in enumerate(datos["elementos"]):
                if elem["id"] == id_elemento:
                    if not elem.get("eliminado"):
                        raise ElementoNoEncontrado("No esta en la papelera.")
                    elem["eliminado"] = False
                    elem["fecha_eliminado"] = None
                    elem["revision"] += 1
                    datos["elementos"][i] = elem
                    self._escribir(datos)
                    self.respaldar_si_nuevo_dia()
                    return elem
            raise ElementoNoEncontrado(f"No se encontro el elemento {id_elemento}.")

    def reordenar(self, ids_orden: List[str], usuario: str):
        """Reordena los elementos segun la lista de ids."""
        with FileLock(self.ruta_lock):
            datos = self._leer()
            mapa = {elem["id"]: elem for elem in datos["elementos"]}
            nuevos = []
            for orden, id_elem in enumerate(ids_orden):
                if id_elem in mapa:
                    mapa[id_elem]["orden"] = orden
                    nuevos.append(mapa[id_elem])
            datos["elementos"] = nuevos
            self._escribir(datos)
            self.respaldar_si_nuevo_dia()

    def listar(self, incluir_eliminados: bool = False) -> List[Dict[str, Any]]:
        datos = self._leer()
        if incluir_eliminados:
            return list(datos["elementos"])
        return [e for e in datos["elementos"] if not e.get("eliminado")]

    def obtener(self, id_elemento: str) -> Optional[Dict[str, Any]]:
        for elem in self._leer()["elementos"]:
            if elem["id"] == id_elemento:
                return elem
        return None

    def obtener_versiones(self, id_elemento: str) -> List[Dict[str, Any]]:
        """Devuelve versiones anteriores guardadas del elemento."""
        versiones: List[Dict[str, Any]] = []
        patron = f"{id_elemento}_*.json"
        for archivo in sorted(self.carpeta_versiones.glob(patron)):
            try:
                with open(archivo, "r", encoding="utf-8") as f:
                    versiones.append(json.load(f))
            except Exception:
                pass
        return versiones
