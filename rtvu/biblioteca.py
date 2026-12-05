import tkinter as tk
from tkinter import ttk, messagebox
import getpass
import json

from rtvu.comun import (
    CARPETA,
    ARCHIVO_FONDO_COPIAR,
    C_FONDO, C_AZUL, C_ROJO, C_TEXTO, C_SUAVE, C_PANEL, C_BORDE, C_HOVER,
    FUENTE, TEXTO_PIE,
    cargar_imagen, icono_programa, aplicar_estilos, crear_encabezado,
    crear_boton, crear_boton_imagen, barra_tricolor, estilo_entrada, estilo_texto,
)
from rtvu.almacen import AlmacenModulo, ConflictoRevision, ElementoNoEncontrado
from rtvu.textos import fecha_espanol
from rtvu.dialogos import PapeleraDialog, VersionesDialog

USUARIO = getpass.getuser() or "usuario"


class BibliotecaBase(tk.Frame):
    """Clase base para bibliotecas de Metas, Resúmenes y Prompts.

    Panel izquierdo: lista de elementos.
    Panel derecho: editor de nombre y texto con vista previa.
    Operaciones: nuevo, duplicar, eliminar (papelera), restaurar, reordenar,
    copiar, versiones y guardado automático cada 3 segundos.
    """

    def __init__(self, padre, nombre_modulo, titulo="Biblioteca", usuario=None):
        super().__init__(padre, bg=C_FONDO)
        self.padre = padre
        self.nombre_modulo = nombre_modulo
        self.titulo = titulo
        self.usuario = usuario or USUARIO

        self.almacen = AlmacenModulo(nombre_modulo, CARPETA)
        self.elemento_actual = None
        self.texto_no_guardado = False
        self._guardando = False
        self.arrastre = {"iid": None, "movido": False}

        self._construir_ui()
        aplicar_estilos()
        self._importar_si_vacio()
        self._refrescar_periodico()

    # ------------------------------------------------------------------ UI
    def _construir_ui(self):
        self.pack(fill="both", expand=True)

        self.columnconfigure(0, weight=1, minsize=300)
        self.columnconfigure(1, weight=3)
        self.rowconfigure(0, weight=1)

        # Panel izquierdo: lista
        panel_izquierdo = tk.Frame(self, bg=C_FONDO)
        panel_izquierdo.grid(row=0, column=0, sticky="nsew")
        panel_izquierdo.rowconfigure(1, weight=1)
        panel_izquierdo.columnconfigure(0, weight=1)

        tk.Label(
            panel_izquierdo, text="ELEMENTOS",
            font=(FUENTE, 10, "bold"), bg=C_FONDO, fg=C_AZUL
        ).grid(row=0, column=0, sticky="w", pady=(0, 8))

        marco_lista = tk.Frame(
            panel_izquierdo, bg=C_PANEL,
            highlightthickness=1, highlightbackground=C_BORDE
        )
        marco_lista.grid(row=1, column=0, sticky="nsew")

        self.tree = ttk.Treeview(
            marco_lista, style="Metas.Treeview", show="tree",
            columns=("flecha",), selectmode="browse",
        )
        self.tree.column("#0", stretch=True, minwidth=150)
        self.tree.column("flecha", width=36, stretch=False, anchor="e")
        self.tree.pack(side="left", fill="both", expand=True)

        barra = ttk.Scrollbar(
            marco_lista, orient="vertical", command=self.tree.yview
        )
        self.tree.config(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y")

        botones = tk.Frame(panel_izquierdo, bg=C_FONDO)
        botones.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        for c in range(5):
            botones.columnconfigure(c, weight=1, uniform="botones")

        crear_boton(botones, "＋ Nuevo", self.nuevo, "primario").grid(
            row=0, column=0, sticky="ew", padx=(0, 2)
        )
        crear_boton(botones, "📋 Duplicar", self.duplicar, "secundario").grid(
            row=0, column=1, sticky="ew", padx=2
        )
        crear_boton(botones, "✎ Editar", self.editar, "secundario").grid(
            row=0, column=2, sticky="ew", padx=2
        )
        crear_boton(botones, "🗑 Papelera", self.ver_papelera, "peligro").grid(
            row=0, column=3, sticky="ew", padx=2
        )
        crear_boton(botones, "🕒 Versiones", self.ver_versiones, "secundario").grid(
            row=0, column=4, sticky="ew", padx=(2, 0)
        )

        # Panel derecho: editor y vista previa
        panel_derecho = tk.Frame(self, bg=C_PANEL,
                                 highlightthickness=1, highlightbackground=C_BORDE)
        panel_derecho.grid(row=0, column=1, sticky="nsew", padx=(18, 0))
        panel_derecho.columnconfigure(0, weight=1)
        panel_derecho.rowconfigure(2, weight=1)

        # Nombre
        fila_nombre = tk.Frame(panel_derecho, bg=C_PANEL)
        fila_nombre.grid(row=0, column=0, sticky="ew", padx=20, pady=(10, 6))
        tk.Label(
            fila_nombre, text="Nombre",
            font=(FUENTE, 10, "bold"), bg=C_PANEL, fg=C_AZUL
        ).pack(anchor="w")
        self.entrada_nombre = tk.Entry(fila_nombre)
        estilo_entrada(self.entrada_nombre)
        self.entrada_nombre.pack(fill="x", pady=(2, 0))
        self.entrada_nombre.bind("<KeyRelease>", self._marcar_modificado)

        # Editor de texto
        self.area = tk.Text(
            panel_derecho, wrap="word", font=(FUENTE, 10),
            padx=10, pady=10, undo=True
        )
        estilo_texto(self.area)
        self.area.grid(row=2, column=0, sticky="nsew", padx=20, pady=(6, 10))
        self.area.bind("<KeyRelease>", self._marcar_modificado)

        # Botón copiar
        crear_boton_imagen(
            panel_derecho, "⧉   Copiar texto", self.copiar_texto,
            ARCHIVO_FONDO_COPIAR, 46
        ).grid(row=3, column=0, sticky="ew", padx=20, pady=(0, 10))

        # Barra inferior
        self.estado = tk.Label(
            self, text=TEXTO_PIE, font=(FUENTE, 9),
            bg=C_PANEL, fg=C_AZUL, anchor="w", padx=20, pady=8
        )
        self.estado.grid(row=1, column=0, columnspan=2, sticky="ew")

        # Eventos lista
        self.tree.bind("<<TreeviewSelect>>", self._al_seleccionar)
        self.tree.bind("<ButtonPress-1>", self._arrastre_inicio, add="+")
        self.tree.bind("<B1-Motion>", self._arrastre_mover)
        self.tree.bind("<ButtonRelease-1>", self._arrastre_fin, add="+")
        self.tree.bind("<Delete>", self.eliminar)

    # ------------------------------------------------------------------ Datos
    def _importar_si_vacio(self):
        """Importa metas.json una sola vez si el almacen está vacío."""
        if self.almacen.listar(incluir_eliminados=True):
            return
        archivo = CARPETA / "metas.json"
        if not archivo.exists():
            return
        try:
            import json
            with open(archivo, "r", encoding="utf-8") as f:
                datos = json.load(f)
            if isinstance(datos, list):
                for m in datos:
                    if (
                        isinstance(m, dict)
                        and isinstance(m.get("nombre"), str)
                        and isinstance(m.get("plantilla"), str)
                    ):
                        self.almacen.agregar(
                            {"nombre": m["nombre"], "plantilla": m["plantilla"]},
                            "sistema",
                        )
        except Exception:
            pass

    def actualizar_lista(self, seleccion_id=None):
        self.tree.delete(*self.tree.get_children())
        self.mapa = {}
        for elem in self.almacen.listar():
            iid = elem["id"]
            self.mapa[iid] = elem
            nombre = elem["datos"].get("nombre", "")
            self.tree.insert(
                "", "end", iid=iid,
                text="   " + nombre,
                image=icono_programa(nombre) or "",
                values=("›",),
            )
        if self.mapa:
            if seleccion_id and seleccion_id in self.mapa:
                self.tree.selection_set(seleccion_id)
                self.tree.focus(seleccion_id)
                self.tree.see(seleccion_id)
            else:
                primero = next(iter(self.mapa))
                self.tree.selection_set(primero)
                self.tree.focus(primero)
                self.tree.see(primero)

    # ------------------------------------------------------------------ Eventos
    def _marcar_modificado(self, event=None):
        self.texto_no_guardado = True
        self.estado.config(text="Cambios sin guardar")

    def _desmarcar_modificado(self):
        self.texto_no_guardado = False
        self.estado.config(text=TEXTO_PIE)

    def _al_seleccionar(self, event=None):
        seleccion = self.tree.selection()
        if not seleccion:
            self.elemento_actual = None
            self.entrada_nombre.delete(0, tk.END)
            self.area.delete("1.0", tk.END)
            self._desmarcar_modificado()
            return
        iid = seleccion[0]
        self.elemento_actual = self.mapa.get(iid)
        if self.elemento_actual is None:
            return
        datos = self.elemento_actual["datos"]
        self.entrada_nombre.delete(0, tk.END)
        self.entrada_nombre.insert(0, datos.get("nombre", ""))
        self.area.delete("1.0", tk.END)
        self.area.insert("1.0", datos.get("plantilla", ""))
        self._desmarcar_modificado()

    # ------------------------------------------------------------------ Operaciones
    def nuevo(self):
        self.elemento_actual = None
        self.entrada_nombre.delete(0, tk.END)
        self.area.delete("1.0", tk.END)
        self.entrada_nombre.focus_set()
        self._marcar_modificado()

    def duplicar(self):
        if not self.elemento_actual:
            messagebox.showinfo(
                "Selecciona un elemento",
                "Selecciona primero el elemento que quieres duplicar."
            )
            return
        datos = dict(self.elemento_actual["datos"])
        datos["nombre"] = datos.get("nombre", "") + " (copia)"
        try:
            self.almacen.agregar(datos, self.usuario)
        except Exception as error:
            messagebox.showerror("Error al duplicar", str(error))
            return
        self.actualizar_lista()
        self.estado.config(text="Elemento duplicado")

    def editar(self):
        if not self.elemento_actual:
            messagebox.showinfo(
                "Selecciona un elemento",
                "Selecciona primero el elemento que quieres editar."
            )
            return
        self._guardar_actual()
        self._desmarcar_modificado()

    def eliminar(self, event=None):
        if not self.elemento_actual:
            messagebox.showinfo(
                "Selecciona un elemento",
                "Selecciona primero el elemento que quieres eliminar."
            )
            return
        nombre = self.elemento_actual["datos"].get("nombre", "")
        if not messagebox.askyesno(
            "Eliminar",
            f"¿Mover «{nombre}» a la papelera?",
            icon="warning",
        ):
            return
        try:
            self.almacen.eliminar_a_papelera(self.elemento_actual["id"], self.usuario)
        except ElementoNoEncontrado as error:
            messagebox.showerror("Error", str(error))
            return
        except Exception as error:
            messagebox.showerror("Error al guardar", str(error))
            return
        self.elemento_actual = None
        self.actualizar_lista()
        self.entrada_nombre.delete(0, tk.END)
        self.area.delete("1.0", tk.END)
        self._desmarcar_modificado()
        self.estado.config(text=f"«{nombre}» enviado a la papelera")

    def copiar_texto(self):
        texto = self.area.get("1.0", "end-1c")
        if not texto.strip():
            messagebox.showinfo("Sin texto", "No hay texto que copiar.")
            return
        try:
            ventana = self.winfo_toplevel()
            ventana.clipboard_clear()
            ventana.clipboard_append(texto)
            ventana.update()
            self.estado.config(text="Texto copiado al portapapeles")
        except tk.TclError as error:
            messagebox.showerror("Error al copiar", str(error))

    def ver_papelera(self):
        def on_restaurar():
            self.actualizar_lista()
        PapeleraDialog(self, self.almacen, self.usuario, on_restaurar=on_restaurar)

    def ver_versiones(self):
        if not self.elemento_actual:
            messagebox.showinfo(
                "Selecciona un elemento",
                "Selecciona primero un elemento para ver sus versiones."
            )
            return
        def on_restaurar():
            self.actualizar_lista()
            self._al_seleccionar()
        VersionesDialog(
            self, self.almacen, self.elemento_actual, self.usuario,
            on_restaurar=on_restaurar,
        )

    # ------------------------------------------------------------------ Guardado
    def _obtener_datos_editor(self):
        return {
            "nombre": self.entrada_nombre.get().strip(),
            "plantilla": self.area.get("1.0", "end-1c"),
        }

    def _guardar_actual(self):
        """Guarda el elemento actual. Retorna True si se guardó o no había nada."""
        if not self.elemento_actual:
            nombre = self.entrada_nombre.get().strip()
            texto = self.area.get("1.0", "end-1c")
            if not nombre or not texto.strip():
                return True
            try:
                self.almacen.agregar({"nombre": nombre, "plantilla": texto}, self.usuario)
            except Exception as error:
                messagebox.showerror("Error al guardar", str(error))
                return False
            self.elemento_actual = self.almacen.obtener(
                next(e["id"] for e in self.almacen.listar()
                     if e["datos"].get("nombre") == nombre)
            )
            self.actualizar_lista(seleccion_id=self.elemento_actual["id"])
            self._desmarcar_modificado()
            self.estado.config(text="Guardado automáticamente")
            return True

        datos = self._obtener_datos_editor()
        if not datos["nombre"] or not datos["plantilla"].strip():
            messagebox.showwarning(
                "Datos incompletos",
                "Nombre y texto son obligatorios."
            )
            return False
        try:
            self.almacen.modificar(
                self.elemento_actual["id"],
                datos,
                self.elemento_actual["revision"],
                self.usuario,
            )
            self.elemento_actual = self.almacen.obtener(self.elemento_actual["id"])
            self._desmarcar_modificado()
            self.estado.config(text="Guardado automáticamente")
            return True
        except ConflictoRevision:
            # Guardar como copia y avisar
            datos_copia = dict(datos)
            datos_copia["nombre"] = datos["nombre"] + " (copia)"
            try:
                self.almacen.agregar(datos_copia, self.usuario)
            except Exception as error:
                messagebox.showerror("Error al guardar copia", str(error))
                return False
            messagebox.showwarning(
                "Conflicto de versión",
                "Otro usuario modificó este elemento. Se guardó como copia."
            )
            self.actualizar_lista()
            self._desmarcar_modificado()
            return True
        except ElementoNoEncontrado as error:
            messagebox.showerror("Error", str(error))
            return False
        except Exception as error:
            messagebox.showerror("Error al guardar", str(error))
            return False

    def _refrescar_periodico(self):
        """Refresca la lista cada 3 segundos sin borrar lo que se está escribiendo."""
        try:
            if not self._guardando:
                seleccion_actual = self.tree.selection()
                id_sel = seleccion_actual[0] if seleccion_actual else None
                self.actualizar_lista(seleccion_id=id_sel)
                # Si hay cambios sin guardar y hay elemento seleccionado, intentar guardar
                if self.texto_no_guardado and self.elemento_actual:
                    self._guardar_actual()
        except Exception as error:
            # No borrar el texto del editor si falla el guardado
            self.estado.config(text=f"No se pudo guardar: {error}")
        finally:
            self.after(3000, self._refrescar_periodico)

    # ------------------------------------------------------------------ Arrastre para reordenar
    def _arrastre_inicio(self, event):
        iid = self.tree.identify_row(event.y)
        self.arrastre["iid"] = iid or None
        self.arrastre["movido"] = False

    def _arrastre_mover(self, event):
        origen = self.arrastre["iid"]
        if not origen:
            return
        destino = self.tree.identify_row(event.y)
        if not destino:
            hijos = self.tree.get_children()
            if not hijos:
                return
            destino = hijos[0] if event.y < 0 else hijos[-1]
        if destino != origen:
            self.tree.move(origen, "", self.tree.index(destino))
            self.tree.see(origen)
            self.tree.config(cursor="hand2")
            self.arrastre["movido"] = True
        return "break"

    def _arrastre_fin(self, event):
        if self.arrastre["movido"]:
            ids_orden = self.tree.get_children()
            try:
                self.almacen.reordenar(ids_orden, self.usuario)
                self.estado.config(text="Orden actualizado.")
            except Exception as error:
                messagebox.showerror(
                    "Error al guardar",
                    f"No se pudo guardar el nuevo orden:\n{error}"
                )
        self.arrastre["iid"] = None
        self.arrastre["movido"] = False
        self.tree.config(cursor="")
