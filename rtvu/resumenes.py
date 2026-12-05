import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date

from rtvu.comun import (
    CARPETA,
    ARCHIVO_FONDO_COPIAR,
    C_FONDO, C_AZUL, C_AZUL_OSC, C_ROJO, C_TEXTO, C_SUAVE, C_PANEL, C_BORDE, C_HOVER,
    FUENTE, TEXTO_PIE,
    cargar_imagen, icono_programa, aplicar_estilos, crear_encabezado,
    crear_boton, crear_boton_imagen, barra_tricolor, estilo_entrada, estilo_texto,
)
from rtvu.almacen import AlmacenModulo, ConflictoRevision, ElementoNoEncontrado
from rtvu.textos import fecha_espanol, EMOJIS_NUMEROS
from rtvu.biblioteca import BibliotecaBase
from rtvu.dialogos import PapeleraDialog, VersionesDialog


class ResumenBiblioteca(BibliotecaBase):
    def __init__(self, padre, nombre_modulo="resumenes", titulo="Resúmenes", usuario=None):
        self.fecha_actual = date.today()
        self._respaldo_limpiar = None
        super().__init__(padre, nombre_modulo, titulo, usuario)

    # ------------------------------------------------------------------ UI
    def _importar_si_vacio(self):
        # Los resumenes no se importan de metas.json
        pass

    def _construir_ui(self):
        self.pack(fill="both", expand=True)
        self.columnconfigure(0, weight=1, minsize=300)
        self.columnconfigure(1, weight=3)
        self.rowconfigure(0, weight=1)

        # ---- Panel izquierdo: lista + fecha ----
        panel_izquierdo = tk.Frame(self, bg=C_FONDO)
        panel_izquierdo.grid(row=0, column=0, sticky="nsew")
        panel_izquierdo.rowconfigure(3, weight=1)
        panel_izquierdo.columnconfigure(0, weight=1)

        tk.Label(
            panel_izquierdo, text="RESÚMENES",
            font=(FUENTE, 10, "bold"), bg=C_FONDO, fg=C_AZUL
        ).grid(row=0, column=0, sticky="w", pady=(0, 6))

        fila_fecha = tk.Frame(panel_izquierdo, bg=C_FONDO)
        fila_fecha.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        fila_fecha.columnconfigure(1, weight=1)
        tk.Label(
            fila_fecha, text="Fecha:",
            font=(FUENTE, 9), bg=C_FONDO, fg=C_TEXTO
        ).grid(row=0, column=0, sticky="w")
        self.fecha_var = tk.StringVar(value=self.fecha_actual.isoformat())
        self.entrada_fecha = tk.Entry(fila_fecha, textvariable=self.fecha_var, width=12)
        estilo_entrada(self.entrada_fecha)
        self.entrada_fecha.grid(row=0, column=1, sticky="ew", padx=(6, 0))
        self.entrada_fecha.bind("<KeyRelease>", self._cambiar_fecha)

        tk.Button(
            fila_fecha, text="Hoy", command=self._ir_hoy,
            bg=C_AZUL, fg="#FFFFFF", activebackground=C_AZUL,
            activeforeground="#FFFFFF", relief="flat", bd=0,
            font=(FUENTE, 9, "bold"), cursor="hand2",
        ).grid(row=0, column=2, sticky="ew", padx=(6, 0))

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
        for c in range(6):
            botones.columnconfigure(c, weight=1, uniform="botones")

        crear_boton(botones, "＋ Nuevo", self.nuevo, "primario").grid(
            row=0, column=0, sticky="ew", padx=(0, 2)
        )
        crear_boton(botones, "📋 Duplicar", self.duplicar, "secundario").grid(
            row=0, column=1, sticky="ew", padx=2
        )
        crear_boton(botones, "🧹 Limpiar", self.limpiar, "peligro").grid(
            row=0, column=2, sticky="ew", padx=2
        )
        crear_boton(botones, "↩ Recuperar", self.recuperar_limpiar, "secundario").grid(
            row=0, column=3, sticky="ew", padx=2
        )
        crear_boton(botones, "📅 Días anteriores", self.ver_dias_anteriores, "secundario").grid(
            row=0, column=4, sticky="ew", padx=2
        )
        crear_boton(botones, "🗑 Papelera", self.ver_papelera, "peligro").grid(
            row=0, column=5, sticky="ew", padx=(2, 0)
        )

        # ---- Panel derecho: editor ----
        panel_derecho = tk.Frame(self, bg=C_PANEL,
                                 highlightthickness=1, highlightbackground=C_BORDE)
        panel_derecho.grid(row=0, column=1, sticky="nsew", padx=(18, 0))
        panel_derecho.columnconfigure(0, weight=1)
        for r, w in ((0, 0), (1, 0), (2, 0), (3, 1), (4, 0), (5, 0), (6, 0), (7, 1), (8, 0)):
            panel_derecho.rowconfigure(r, weight=w)

        # Título
        fila_titulo = tk.Frame(panel_derecho, bg=C_PANEL)
        fila_titulo.grid(row=0, column=0, sticky="ew", padx=20, pady=(10, 4))
        tk.Label(
            fila_titulo, text="Título",
            font=(FUENTE, 10, "bold"), bg=C_PANEL, fg=C_AZUL
        ).pack(anchor="w")
        self.entrada_titulo = tk.Entry(fila_titulo)
        estilo_entrada(self.entrada_titulo)
        self.entrada_titulo.pack(fill="x", pady=(2, 0))
        self.entrada_titulo.bind("<KeyRelease>", self._marcar_modificado)

        # Enlace TikTok
        fila_enlace = tk.Frame(panel_derecho, bg=C_PANEL)
        fila_enlace.grid(row=1, column=0, sticky="ew", padx=20, pady=(6, 4))
        tk.Label(
            fila_enlace, text="Enlace de TikTok",
            font=(FUENTE, 10, "bold"), bg=C_PANEL, fg=C_AZUL
        ).pack(anchor="w")
        self.entrada_enlace = tk.Entry(fila_enlace)
        estilo_entrada(self.entrada_enlace)
        self.entrada_enlace.pack(fill="x", pady=(2, 0))
        self.entrada_enlace.bind("<KeyRelease>", self._marcar_modificado)

        # Botones de numeración con emojis
        fila_emojis = tk.Frame(panel_derecho, bg=C_PANEL)
        fila_emojis.grid(row=2, column=0, sticky="ew", padx=20, pady=(6, 4))
        tk.Label(
            fila_emojis, text="Numeración:",
            font=(FUENTE, 9, "bold"), bg=C_PANEL, fg=C_SUAVE
        ).pack(side="left")
        for emoji in EMOJIS_NUMEROS:
            btn = tk.Button(
                fila_emojis, text=emoji, command=lambda e=emoji: self.insertar_emoji(e),
                bg=C_PANEL, fg=C_TEXTO, activebackground=C_HOVER,
                activeforeground=C_AZUL, relief="flat", bd=0,
                font=(FUENTE, 11), cursor="hand2", width=2
            )
            btn.pack(side="left", padx=1)

        # Área de texto
        self.area = tk.Text(
            panel_derecho, wrap="word", font=(FUENTE, 10),
            padx=10, pady=10, undo=True
        )
        estilo_texto(self.area)
        self.area.grid(row=3, column=0, sticky="nsew", padx=20, pady=(6, 4))
        self.area.bind("<KeyRelease>", self._marcar_modificado)

        # Botón Limpiar con recuperación
        btn_limpiar = tk.Button(
            panel_derecho, text="🧹 Limpiar todo", command=self.limpiar,
            bg=C_ROJO, fg="#FFFFFF", activebackground="#B91C1C",
            activeforeground="#FFFFFF", relief="flat", bd=0,
            font=(FUENTE, 11, "bold"), cursor="hand2",
        )
        btn_limpiar.grid(row=4, column=0, sticky="ew", padx=20, pady=(4, 2))

        btn_recuperar = tk.Button(
            panel_derecho, text="↩ Recuperar limpieza", command=self.recuperar_limpiar,
            bg=C_AZUL, fg="#FFFFFF", activebackground=C_AZUL_OSC,
            activeforeground="#FFFFFF", relief="flat", bd=0,
            font=(FUENTE, 9, "bold"), cursor="hand2",
        )
        btn_recuperar.grid(row=5, column=0, sticky="ew", padx=20, pady=(0, 4))

        # Copiar
        crear_boton_imagen(
            panel_derecho, "⧉   Copiar resumen", self.copiar_texto,
            ARCHIVO_FONDO_COPIAR, 46
        ).grid(row=6, column=0, sticky="ew", padx=20, pady=(4, 10))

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
            "fecha": self.fecha_actual.isoformat(),
            "titulo": self.entrada_titulo.get().strip(),
            "enlace_tiktok": self.entrada_enlace.get().strip(),
            "texto": self.area.get("1.0", "end-1c"),
        }

    def actualizar_lista(self, seleccion_id=None):
        self.tree.delete(*self.tree.get_children())
        self.mapa = {}
        fecha_str = self.fecha_actual.isoformat()
        elementos = [
            e for e in self.almacen.listar()
            if e["datos"].get("fecha") == fecha_str
        ]
        for elem in elementos:
            iid = elem["id"]
            self.mapa[iid] = elem
            nombre = elem["datos"].get("titulo", "")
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

    def _limpiar_editor(self):
        self.entrada_titulo.delete(0, tk.END)
        self.entrada_enlace.delete(0, tk.END)
        self.area.delete("1.0", tk.END)

    def _cambiar_fecha(self, event=None):
        texto = self.fecha_var.get().strip()
        try:
            nueva_fecha = date.fromisoformat(texto)
        except ValueError:
            return
        if nueva_fecha != self.fecha_actual:
            self.fecha_actual = nueva_fecha
            self.elemento_actual = None
            self._limpiar_editor()
            self._desmarcar_modificado()
            self.actualizar_lista()

    def _ir_hoy(self):
        self.fecha_actual = date.today()
        self.fecha_var.set(self.fecha_actual.isoformat())
        self.elemento_actual = None
        self._limpiar_editor()
        self._desmarcar_modificado()
        self.actualizar_lista()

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
        self.entrada_titulo.delete(0, tk.END)
        self.entrada_titulo.insert(0, datos.get("titulo", ""))
        self.entrada_enlace.delete(0, tk.END)
        self.entrada_enlace.insert(0, datos.get("enlace_tiktok", ""))
        self.area.delete("1.0", tk.END)
        self.area.insert("1.0", datos.get("texto", ""))
        self._desmarcar_modificado()

    # ------------------------------------------------------------------ Operaciones
    def insertar_emoji(self, emoji):
        index = self.area.index(tk.INSERT)
        self.area.insert(index, emoji)
        self.area.mark_set(tk.INSERT, f"{index}+{len(emoji)}c")
        self.area.focus_set()
        self._marcar_modificado()

    def limpiar(self):
        datos = self._obtener_datos()
        if not any(datos.values()):
            return
        if not messagebox.askyesno(
            "Limpiar resumen",
            "¿Borrar título, enlace y texto del resumen de hoy?",
            icon="warning",
        ):
            return
        self._respaldo_limpiar = datos
        self._limpiar_editor()
        self._marcar_modificado()
        self.estado.config(text="Resumen limpiado. Puede recuperar si se arrepiente.")

    def recuperar_limpiar(self):
        if self._respaldo_limpiar is None:
            messagebox.showinfo("Sin recuperación", "No hay nada que recuperar.")
            return
        datos = self._respaldo_limpiar
        self.entrada_titulo.delete(0, tk.END)
        self.entrada_titulo.insert(0, datos.get("titulo", ""))
        self.entrada_enlace.delete(0, tk.END)
        self.entrada_enlace.insert(0, datos.get("enlace_tiktok", ""))
        self.area.delete("1.0", tk.END)
        self.area.insert("1.0", datos.get("texto", ""))
        self._respaldo_limpiar = None
        self._marcar_modificado()
        self.estado.config(text="Limpieza recuperada.")

    def nuevo(self):
        self.elemento_actual = None
        self._limpiar_editor()
        self.entrada_titulo.focus_set()
        self._marcar_modificado()

    def duplicar(self):
        if not self.elemento_actual:
            messagebox.showinfo(
                "Selecciona un elemento",
                "Selecciona primero el resumen que quieres duplicar."
            )
            return
        datos = dict(self.elemento_actual["datos"])
        datos["titulo"] = datos.get("titulo", "") + " (copia)"
        try:
            self.almacen.agregar(datos, self.usuario)
        except Exception as error:
            messagebox.showerror("Error al duplicar", str(error))
            return
        self.actualizar_lista()
        self.estado.config(text="Resumen duplicado.")

    def editar(self):
        if not self.elemento_actual:
            messagebox.showinfo(
                "Selecciona un elemento",
                "Selecciona primero el resumen que quieres editar."
            )
            return
        self._guardar_actual()
        self._desmarcar_modificado()

    def eliminar(self, event=None):
        if not self.elemento_actual:
            messagebox.showinfo(
                "Selecciona un elemento",
                "Selecciona primero el resumen que quieres eliminar."
            )
            return
        nombre = self.elemento_actual["datos"].get("titulo", "")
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
        datos = self._obtener_datos()
        texto = datos["texto"]
        if not texto.strip():
            messagebox.showinfo("Sin texto", "No hay texto que copiar.")
            return
        try:
            ventana = self.winfo_toplevel()
            ventana.clipboard_clear()
            ventana.clipboard_append(texto)
            ventana.update()
            self.estado.config(text="Resumen copiado al portapapeles")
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
                "Selecciona primero un resumen para ver sus versiones."
            )
            return
        def on_restaurar():
            self.actualizar_lista()
            self._al_seleccionar()
        VersionesDialog(
            self, self.almacen, self.elemento_actual, self.usuario,
            on_restaurar=on_restaurar,
        )

    def ver_dias_anteriores(self):
        fechas_con_resumen = set()
        for e in self.almacen.listar():
            f = e["datos"].get("fecha")
            if f and f != self.fecha_actual.isoformat():
                fechas_con_resumen.add(f)
        if not fechas_con_resumen:
            messagebox.showinfo(
                "Sin días anteriores",
                "No hay resúmenes de días anteriores."
            )
            return

        win = tk.Toplevel(self)
        win.title("Días anteriores")
        ancho = min(500, self.winfo_screenwidth() - 60)
        alto = min(420, self.winfo_screenheight() - 120)
        x = (self.winfo_screenwidth() - ancho) // 2
        y = max(10, (self.winfo_screenheight() - alto) // 2 - 30)
        win.geometry(f"{ancho}x{alto}+{x}+{y}")
        win.configure(bg=C_FONDO)
        win.transient(self)
        win.grab_set()

        tk.Label(
            win, text="Seleccione un día anterior:",
            font=(FUENTE, 11, "bold"), bg=C_FONDO, fg=C_AZUL
        ).pack(anchor="w", padx=18, pady=(16, 8))

        listbox = tk.Listbox(
            win, font=(FUENTE, 10), bg=C_PANEL, fg=C_TEXTO,
            selectbackground=C_AZUL, selectforeground="#FFFFFF",
            highlightthickness=0
        )
        listbox.pack(fill="both", expand=True, padx=18, pady=(0, 8))
        for f in sorted(fechas_con_resumen, reverse=True):
            listbox.insert(tk.END, f)

        texto_previa = tk.Text(
            win, wrap="word", font=(FUENTE, 10),
            bg=C_PANEL, fg=C_TEXTO, state="disabled", height=8
        )
        texto_previa.pack(fill="both", expand=True, padx=18, pady=(0, 8))

        def mostrar_previa(event=None):
            sel = listbox.curselection()
            if not sel:
                return
            fecha_sel = listbox.get(sel[0])
            elems = [
                e for e in self.almacen.listar()
                if e["datos"].get("fecha") == fecha_sel
            ]
            if not elems:
                return
            datos = elems[0]["datos"]
            texto_previa.config(state="normal")
            texto_previa.delete("1.0", tk.END)
            texto_previa.insert("1.0", f"Título: {datos.get('titulo', '')}\n")
            texto_previa.insert("end", f"TikTok: {datos.get('enlace_tiktok', '')}\n\n")
            texto_previa.insert("end", datos.get("texto", ""))
            texto_previa.config(state="disabled")

        listbox.bind("<<ListboxSelect>>", mostrar_previa)

        btn_frame = tk.Frame(win, bg=C_FONDO)
        btn_frame.pack(fill="x", padx=18, pady=(0, 14))
        btn_frame.columnconfigure(0, weight=1, uniform="botones")
        btn_frame.columnconfigure(1, weight=1, uniform="botones")

        def copiar_a_hoy():
            sel = listbox.curselection()
            if not sel:
                return
            fecha_sel = listbox.get(sel[0])
            elems = [
                e for e in self.almacen.listar()
                if e["datos"].get("fecha") == fecha_sel
            ]
            if not elems:
                return
            datos = dict(elems[0]["datos"])
            datos["fecha"] = self.fecha_actual.isoformat()
            try:
                self.almacen.agregar(datos, self.usuario)
            except Exception as error:
                messagebox.showerror("Error", str(error), parent=win)
                return
            self.actualizar_lista()
            win.destroy()
            self.estado.config(text="Resumen copiado a hoy.")

        crear_boton(btn_frame, "Copiar a hoy", copiar_a_hoy, "primario").grid(
            row=0, column=0, sticky="ew", padx=(0, 4)
        )
        crear_boton(btn_frame, "CERRAR", win.destroy, "secundario").grid(
            row=0, column=1, sticky="ew", padx=(4, 0)
        )

    # ------------------------------------------------------------------ Guardado
    def _guardar_actual(self, silencioso=False):
        datos = self._obtener_datos()
        if not datos["titulo"] and not datos["texto"].strip():
            return True

        if self.elemento_actual is None:
            try:
                self.almacen.agregar(datos, self.usuario)
            except Exception as error:
                if not silencioso:
                    messagebox.showerror("Error al guardar", str(error))
                return False
            creada = next(
                e for e in self.almacen.listar()
                if e["datos"].get("fecha") == datos["fecha"]
                and e["datos"].get("titulo") == datos["titulo"]
                and e["datos"].get("texto") == datos["texto"]
            )
            self.elemento_actual = creada
            self.actualizar_lista(seleccion_id=creada["id"])
        else:
            try:
                self.almacen.modificar(
                    self.elemento_actual["id"],
                    datos,
                    self.elemento_actual["revision"],
                    self.usuario,
                )
                self.elemento_actual = self.almacen.obtener(self.elemento_actual["id"])
            except ConflictoRevision:
                datos_copia = dict(datos)
                datos_copia["titulo"] = datos["titulo"] + " (copia)"
                try:
                    self.almacen.agregar(datos_copia, self.usuario)
                except Exception as error:
                    if not silencioso:
                        messagebox.showerror("Error al guardar copia", str(error))
                    return False
                if not silencioso:
                    messagebox.showwarning(
                        "Conflicto de versión",
                        "Otro usuario modificó este resumen. Se guardó como copia."
                    )
                self.actualizar_lista()
            except ElementoNoEncontrado as error:
                if not silencioso:
                    messagebox.showerror("Error", str(error))
                return False
            except Exception as error:
                if not silencioso:
                    messagebox.showerror("Error al guardar", str(error))
                return False
        self._desmarcar_modificado()
        if not silencioso:
            self.estado.config(text="Guardado automáticamente")
        return True
