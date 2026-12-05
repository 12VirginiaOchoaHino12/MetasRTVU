import tkinter as tk
from tkinter import ttk, messagebox
import re
from datetime import date

from rtvu.comun import (
    CARPETA,
    ARCHIVO_FONDO_COPIAR,
    C_FONDO, C_AZUL, C_ROJO, C_TEXTO, C_SUAVE, C_PANEL, C_BORDE,
    FUENTE, TEXTO_PIE,
    cargar_imagen, icono_programa, aplicar_estilos, crear_encabezado,
    crear_boton, crear_boton_imagen, barra_tricolor, estilo_entrada, estilo_texto,
)
from rtvu.almacen import AlmacenModulo, ConflictoRevision, ElementoNoEncontrado
from rtvu.textos import fecha_espanol, reemplazar_variables
from rtvu.biblioteca import BibliotecaBase
from rtvu.dialogos import PapeleraDialog, VersionesDialog


class MetaBiblioteca(BibliotecaBase):
    def __init__(self, padre, nombre_modulo="metas", titulo="Metas", usuario=None):
        self.filtro_programa_var = tk.StringVar(value="Todos")
        super().__init__(padre, nombre_modulo, titulo, usuario)

    # ------------------------------------------------------------------ UI
    def _construir_ui(self):
        self.pack(fill="both", expand=True)
        self.columnconfigure(0, weight=1, minsize=300)
        self.columnconfigure(1, weight=3)
        self.rowconfigure(0, weight=1)

        # Panel izquierdo: lista + filtro + botones
        panel_izquierdo = tk.Frame(self, bg=C_FONDO)
        panel_izquierdo.grid(row=0, column=0, sticky="nsew")
        panel_izquierdo.rowconfigure(2, weight=1)
        panel_izquierdo.columnconfigure(0, weight=1)

        tk.Label(
            panel_izquierdo, text="ELEMENTOS",
            font=(FUENTE, 10, "bold"), bg=C_FONDO, fg=C_AZUL
        ).grid(row=0, column=0, sticky="w", pady=(0, 6))

        fila_filtro = tk.Frame(panel_izquierdo, bg=C_FONDO)
        fila_filtro.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        fila_filtro.columnconfigure(1, weight=1)
        tk.Label(
            fila_filtro, text="Programa:",
            font=(FUENTE, 9), bg=C_FONDO, fg=C_TEXTO
        ).grid(row=0, column=0, sticky="w")
        self.filtro_combo = ttk.Combobox(
            fila_filtro, textvariable=self.filtro_programa_var,
            values=["Todos"], state="readonly", font=(FUENTE, 9)
        )
        self.filtro_combo.grid(row=0, column=1, sticky="ew", padx=(6, 0))
        self.filtro_combo.bind("<<ComboboxSelected>>", lambda e: self.actualizar_lista())

        marco_lista = tk.Frame(
            panel_izquierdo, bg=C_PANEL,
            highlightthickness=1, highlightbackground=C_BORDE
        )
        marco_lista.grid(row=2, column=0, sticky="nsew")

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
        botones.grid(row=3, column=0, sticky="ew", pady=(10, 0))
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
        for r, w in ((0, 0), (1, 0), (2, 0), (3, 1), (4, 0), (5, 1), (6, 0)):
            panel_derecho.rowconfigure(r, weight=w)

        fila_nombre = tk.Frame(panel_derecho, bg=C_PANEL)
        fila_nombre.grid(row=0, column=0, sticky="ew", padx=20, pady=(10, 4))
        tk.Label(
            fila_nombre, text="Nombre",
            font=(FUENTE, 10, "bold"), bg=C_PANEL, fg=C_AZUL
        ).pack(anchor="w")
        self.entrada_nombre = tk.Entry(fila_nombre)
        estilo_entrada(self.entrada_nombre)
        self.entrada_nombre.pack(fill="x", pady=(2, 0))
        self.entrada_nombre.bind("<KeyRelease>", self._marcar_modificado)

        fila_programa = tk.Frame(panel_derecho, bg=C_PANEL)
        fila_programa.grid(row=1, column=0, sticky="ew", padx=20, pady=(6, 4))
        tk.Label(
            fila_programa, text="Programa",
            font=(FUENTE, 10, "bold"), bg=C_PANEL, fg=C_AZUL
        ).pack(anchor="w")
        self.entrada_programa = tk.Entry(fila_programa)
        estilo_entrada(self.entrada_programa)
        self.entrada_programa.pack(fill="x", pady=(2, 0))
        self.entrada_programa.bind("<KeyRelease>", self._marcar_modificado)

        fila_enlace = tk.Frame(panel_derecho, bg=C_PANEL)
        fila_enlace.grid(row=2, column=0, sticky="ew", padx=20, pady=(6, 4))
        tk.Label(
            fila_enlace, text="Enlace de Facebook",
            font=(FUENTE, 10, "bold"), bg=C_PANEL, fg=C_AZUL
        ).pack(anchor="w")
        self.entrada_enlace = tk.Entry(fila_enlace)
        estilo_entrada(self.entrada_enlace)
        self.entrada_enlace.pack(fill="x", pady=(2, 0))
        self.entrada_enlace.bind("<KeyRelease>", self._actualizar_vista_previa)

        self.area = tk.Text(
            panel_derecho, wrap="word", font=(FUENTE, 10),
            padx=10, pady=10, undo=True
        )
        estilo_texto(self.area)
        self.area.grid(row=3, column=0, sticky="nsew", padx=20, pady=(6, 4))
        self.area.bind("<KeyRelease>", self._marcar_modificado)
        self.area.bind("<KeyRelease>", self._actualizar_vista_previa, add="+")

        tk.Label(
            panel_derecho, text="Vista previa",
            font=(FUENTE, 10, "bold"), bg=C_PANEL, fg=C_SUAVE
        ).grid(row=4, column=0, sticky="w", padx=20, pady=(4, 0))
        self.vista_previa = tk.Text(
            panel_derecho, wrap="word", font=(FUENTE, 10),
            padx=10, pady=8, bg="#FFFFFF", fg=C_TEXTO, relief="flat",
            state="disabled"
        )
        estilo_texto(self.vista_previa)
        self.vista_previa.grid(row=5, column=0, sticky="nsew", padx=20, pady=(0, 4))

        crear_boton_imagen(
            panel_derecho, "⧉   Copiar texto", self.copiar_texto,
            ARCHIVO_FONDO_COPIAR, 46
        ).grid(row=6, column=0, sticky="ew", padx=20, pady=(0, 10))

        self.estado = tk.Label(
            self, text=TEXTO_PIE, font=(FUENTE, 9),
            bg=C_PANEL, fg=C_AZUL, anchor="w", padx=20, pady=8
        )
        self.estado.grid(row=1, column=0, columnspan=2, sticky="ew")

        self.tree.bind("<<TreeviewSelect>>", self._al_seleccionar)
        self.tree.bind("<ButtonPress-1>", self._arrastre_inicio, add="+")
        self.tree.bind("<B1-Motion>", self._arrastre_mover)
        self.tree.bind("<ButtonRelease-1>", self._arrastre_fin, add="+")
        self.tree.bind("<Delete>", self.eliminar)

    # ------------------------------------------------------------------ Datos
    def _obtener_datos(self):
        return {
            "programa": self.entrada_programa.get().strip(),
            "nombre": self.entrada_nombre.get().strip(),
            "enlace_facebook": self.entrada_enlace.get().strip(),
            "texto": self.area.get("1.0", "end-1c"),
        }

    def _texto_del_elemento(self, datos):
        return datos.get("texto") or datos.get("plantilla", "")

    def actualizar_lista(self, seleccion_id=None):
        self.tree.delete(*self.tree.get_children())
        self.mapa = {}
        filtro = self.filtro_programa_var.get() if hasattr(self, "filtro_programa_var") else "Todos"
        if filtro == "Todos":
            elementos = self.almacen.listar()
        else:
            elementos = [e for e in self.almacen.listar() if e["datos"].get("programa") == filtro]

        programas = sorted(
            {e["datos"].get("programa", "") for e in self.almacen.listar() if e["datos"].get("programa")}
        )
        valores = ["Todos"] + programas
        if tuple(self.filtro_combo["values"]) != tuple(valores):
            self.filtro_combo.config(values=valores)

        for elem in elementos:
            iid = elem["id"]
            self.mapa[iid] = elem
            nombre = elem["datos"].get("nombre", "")
            programa = elem["datos"].get("programa", "")
            label = "   " + nombre + (f" [{programa}]" if programa else "")
            self.tree.insert(
                "", "end", iid=iid,
                text=label,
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

    def _limpiar_editor(self):
        self.entrada_nombre.delete(0, tk.END)
        self.entrada_programa.delete(0, tk.END)
        self.entrada_enlace.delete(0, tk.END)
        self.area.delete("1.0", tk.END)
        self.vista_previa.config(state="normal")
        self.vista_previa.delete("1.0", tk.END)
        self.vista_previa.config(state="disabled")

    def _actualizar_vista_previa(self, event=None):
        if self.elemento_actual is None:
            self.vista_previa.config(state="normal")
            self.vista_previa.delete("1.0", tk.END)
            self.vista_previa.config(state="disabled")
            return
        datos = self._obtener_datos()
        vista = reemplazar_variables(
            datos["texto"], fecha=date.today(), enlace=datos["enlace_facebook"]
        )
        self.vista_previa.config(state="normal")
        self.vista_previa.delete("1.0", tk.END)
        self.vista_previa.insert("1.0", vista)
        self.vista_previa.tag_configure(
            "hashtag", foreground="#0E09A3", font=(FUENTE, 10, "bold")
        )
        for coincidencia in re.finditer(r"#\w+", vista):
            self.vista_previa.tag_add(
                "hashtag",
                f"1.0+{coincidencia.start()}c",
                f"1.0+{coincidencia.end()}c",
            )
        self.vista_previa.config(state="disabled")

    def _al_seleccionar(self, event=None):
        seleccion = self.tree.selection()
        if not seleccion:
            self.elemento_actual = None
            self._limpiar_editor()
            self._desmarcar_modificado()
            return
        iid = seleccion[0]
        self.elemento_actual = self.mapa.get(iid)
        if self.elemento_actual is None:
            return
        datos = self.elemento_actual["datos"]
        self.entrada_nombre.delete(0, tk.END)
        self.entrada_nombre.insert(0, datos.get("nombre", ""))
        self.entrada_programa.delete(0, tk.END)
        self.entrada_programa.insert(0, datos.get("programa", ""))
        self.entrada_enlace.delete(0, tk.END)
        self.entrada_enlace.insert(0, datos.get("enlace_facebook", ""))
        self.area.delete("1.0", tk.END)
        self.area.insert("1.0", self._texto_del_elemento(datos))
        self._desmarcar_modificado()
        self._actualizar_vista_previa()

    # ------------------------------------------------------------------ Operaciones
    def nuevo(self):
        self.elemento_actual = None
        self._limpiar_editor()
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
        self._limpiar_editor()
        self._desmarcar_modificado()
        self.estado.config(text=f"«{nombre}» enviado a la papelera")

    def copiar_texto(self):
        if not self.elemento_actual:
            messagebox.showinfo("Sin elemento", "Selecciona primero un elemento.")
            return
        datos = self._obtener_datos()
        texto = reemplazar_variables(
            datos["texto"], fecha=date.today(), enlace=datos["enlace_facebook"]
        )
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
            self._al_seleccionar()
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
    def _guardar_actual(self, silencioso=False):
        datos = self._obtener_datos()
        if not datos["nombre"] or not datos["texto"].strip():
            if not silencioso:
                messagebox.showwarning(
                    "Datos incompletos", "Nombre y texto son obligatorios."
                )
            return False

        if self.elemento_actual is None:
            try:
                self.almacen.agregar(datos, self.usuario)
            except Exception as error:
                if not silencioso:
                    messagebox.showerror("Error al guardar", str(error))
                return False
            creada = next(
                e for e in self.almacen.listar()
                if e["datos"].get("nombre") == datos["nombre"]
                and e["datos"].get("texto") == datos["texto"]
            )
            self.elemento_actual = creada
            self.actualizar_lista(seleccion_id=creada["id"])
            self._desmarcar_modificado()
            if not silencioso:
                self.estado.config(text="Guardado automáticamente")
            return True

        try:
            self.almacen.modificar(
                self.elemento_actual["id"],
                datos,
                self.elemento_actual["revision"],
                self.usuario,
            )
            self.elemento_actual = self.almacen.obtener(self.elemento_actual["id"])
            self._desmarcar_modificado()
            if not silencioso:
                self.estado.config(text="Guardado automáticamente")
            return True
        except ConflictoRevision:
            datos_copia = dict(datos)
            datos_copia["nombre"] = datos["nombre"] + " (copia)"
            try:
                self.almacen.agregar(datos_copia, self.usuario)
            except Exception as error:
                if not silencioso:
                    messagebox.showerror("Error al guardar copia", str(error))
                return False
            if not silencioso:
                messagebox.showwarning(
                    "Conflicto de versión",
                    "Otro usuario modificó este elemento. Se guardó como copia."
                )
            self.actualizar_lista()
            self._desmarcar_modificado()
            return True
        except ElementoNoEncontrado as error:
            if not silencioso:
                messagebox.showerror("Error", str(error))
            return False
        except Exception as error:
            if not silencioso:
                messagebox.showerror("Error al guardar", str(error))
            return False

    def _refrescar_periodico(self):
        try:
            if not self._guardando:
                seleccion_actual = self.tree.selection()
                id_sel = seleccion_actual[0] if seleccion_actual else None
                self.actualizar_lista(seleccion_id=id_sel)
                if self.texto_no_guardado and self.elemento_actual:
                    self._guardar_actual(silencioso=True)
        except Exception as error:
            self.estado.config(text=f"No se pudo guardar: {error}")
        finally:
            self.after(3000, self._refrescar_periodico)
