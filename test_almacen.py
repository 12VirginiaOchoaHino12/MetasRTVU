import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from rtvu.almacen import (
    AlmacenModulo,
    ConflictoRevision,
    ElementoNoEncontrado,
    escribir_atomico,
    FileLock,
)


class TestAlmacenBasico(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.almacen = AlmacenModulo("testmod", self.tmp)

    def test_agregar_obtener(self):
        elem = self.almacen.agregar({"texto": "hola"}, "usuario1")
        self.assertEqual(elem["revision"], 1)
        self.assertIsNotNone(elem["id"])
        obtenido = self.almacen.obtener(elem["id"])
        self.assertEqual(obtenido["datos"]["texto"], "hola")
        self.assertFalse(obtenido["eliminado"])

    def test_modificar_exitoso(self):
        elem = self.almacen.agregar({"texto": "a"}, "u1")
        modificado = self.almacen.modificar(
            elem["id"], {"texto": "b"}, elem["revision"], "u1"
        )
        self.assertEqual(modificado["revision"], 2)
        self.assertEqual(modificado["datos"]["texto"], "b")

    def test_modificar_conflicto_revision(self):
        elem = self.almacen.agregar({"texto": "a"}, "u1")
        # otro proceso ya cambio la revision a 2
        self.almacen.modificar(elem["id"], {"texto": "x"}, elem["revision"], "u2")
        with self.assertRaises(ConflictoRevision):
            self.almacen.modificar(
                elem["id"], {"texto": "y"}, elem["revision"], "u1"
            )

    def test_eliminar_a_papelera(self):
        elem = self.almacen.agregar({"texto": "a"}, "u1")
        borrado = self.almacen.eliminar_a_papelera(elem["id"], "u1")
        self.assertTrue(borrado["eliminado"])
        self.assertIsNotNone(borrado["fecha_eliminado"])
        activos = self.almacen.listar()
        self.assertEqual(len(activos), 0)
        todos = self.almacen.listar(incluir_eliminados=True)
        self.assertEqual(len(todos), 1)

    def test_restaurar_de_papelera(self):
        elem = self.almacen.agregar({"texto": "a"}, "u1")
        self.almacen.eliminar_a_papelera(elem["id"], "u1")
        restaurado = self.almacen.restaurar(elem["id"], "u1")
        self.assertFalse(restaurado["eliminado"])
        self.assertIsNone(restaurado["fecha_eliminado"])

    def test_reordenar(self):
        e1 = self.almacen.agregar({"texto": "uno"}, "u1")
        e2 = self.almacen.agregar({"texto": "dos"}, "u1")
        e3 = self.almacen.agregar({"texto": "tres"}, "u1")
        self.almacen.reordenar([e3["id"], e1["id"], e2["id"]], "u1")
        lista = self.almacen.listar()
        self.assertEqual([e["id"] for e in lista], [e3["id"], e1["id"], e2["id"]])

    def test_versiones_anteriores(self):
        elem = self.almacen.agregar({"texto": "v1"}, "u1")
        self.almacen.modificar(elem["id"], {"texto": "v2"}, 1, "u1")
        self.almacen.modificar(elem["id"], {"texto": "v3"}, 2, "u1")
        versiones = self.almacen.obtener_versiones(elem["id"])
        self.assertEqual(len(versiones), 2)
        self.assertEqual(versiones[0]["datos"]["texto"], "v1")
        self.assertEqual(versiones[1]["datos"]["texto"], "v2")

    def test_quien_esta_editando(self):
        elem = self.almacen.agregar({"texto": "a"}, "u1")
        ok = self.almacen.iniciar_edicion(elem["id"], "usuario_a")
        self.assertTrue(ok)
        self.assertEqual(self.almacen.quien_esta_editando(elem["id"]), "usuario_a")
        ok2 = self.almacen.iniciar_edicion(elem["id"], "usuario_b")
        self.assertFalse(ok2)
        self.almacen.terminar_edicion(elem["id"], "usuario_a")
        self.assertIsNone(self.almacen.quien_esta_editando(elem["id"]))

    def test_respaldar_si_nuevo_dia(self):
        self.almacen.agregar({"texto": "respaldo"}, "u1")
        # forzar crear respaldo borrando marcador
        marcador = self.almacen.carpeta_respaldos / "ultimo_respaldo.txt"
        if marcador.exists():
            marcador.unlink()
        self.almacen.respaldar_si_nuevo_dia()
        respaldos = list(self.almacen.carpeta_respaldos.glob("testmod_*.json"))
        self.assertGreaterEqual(len(respaldos), 1)


class TestEscrituraAtomica(unittest.TestCase):
    def test_escribir_atomico_no_deja_tmp(self):
        tmpdir = Path(tempfile.mkdtemp())
        ruta = tmpdir / "datos.json"
        escribir_atomico(ruta, {"a": 1})
        self.assertTrue(ruta.exists())
        self.assertFalse(list(tmpdir.glob("*.tmp")))
        with open(ruta, "r", encoding="utf-8") as f:
            self.assertEqual(json.load(f), {"a": 1})


class TestDosProcesosGuardandoAlMismoTiempo(unittest.TestCase):
    """Dos procesos intentan modificar el mismo elemento con la misma revision.
    Uno debe tener éxito y el otro debe fallar con ConflictoRevision."""

    def _script_modificar(self, ruta_json, id_elem, revision, nuevo_texto, resultado_path):
        script = f"""
import sys
sys.path.insert(0, r"{self.repo_root}")
from rtvu.almacen import AlmacenModulo, ConflictoRevision
import json
al = AlmacenModulo("testmod", r"{ruta_json}")
try:
    al.modificar(r"{id_elem}", {{"texto": "{nuevo_texto}"}}, {revision}, "proceso")
    with open(r"{resultado_path}", "w") as f:
        f.write("OK")
except ConflictoRevision:
    with open(r"{resultado_path}", "w") as f:
        f.write("CONFLICTO")
except Exception as e:
    with open(r"{resultado_path}", "w") as f:
        f.write(f"ERROR:{{e}}")
"""
        script_path = Path(tempfile.mktemp(suffix=".py"))
        script_path.write_text(script, encoding="utf-8")
        return script_path

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.almacen = AlmacenModulo("testmod", self.tmp)
        self.elem = self.almacen.agregar({"texto": "inicial"}, "u1")
        self.repo_root = str(Path(__file__).resolve().parent)

    def test_dos_procesos_misma_revision(self):
        res1 = Path(tempfile.mktemp(suffix=".txt"))
        res2 = Path(tempfile.mktemp(suffix=".txt"))

        s1 = self._script_modificar(
            self.tmp, self.elem["id"], self.elem["revision"], "texto_proceso1", res1
        )
        s2 = self._script_modificar(
            self.tmp, self.elem["id"], self.elem["revision"], "texto_proceso2", res2
        )

        p1 = subprocess.Popen([sys.executable, str(s1)])
        p2 = subprocess.Popen([sys.executable, str(s2)])
        p1.wait(timeout=30)
        p2.wait(timeout=30)

        r1 = res1.read_text(encoding="utf-8") if res1.exists() else ""
        r2 = res2.read_text(encoding="utf-8") if res2.exists() else ""

        resultados = sorted([r1, r2])
        self.assertEqual(resultados, ["CONFLICTO", "OK"])

        # verificar que solo uno cambio el texto y la revision avanzo solo una vez
        final = self.almacen.obtener(self.elem["id"])
        self.assertEqual(final["revision"], 2)
        self.assertIn(final["datos"]["texto"], ("texto_proceso1", "texto_proceso2"))

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
