import tkinter as tk
from tkinter import ttk, messagebox

from rtvu.comun import (
    C_FONDO, C_AZUL, C_ROJO, C_TEXTO, C_SUAVE, C_PANEL,
    FUENTE, estilo_entrada, estilo_texto,
)
from rtvu.almacen import AlmacenModulo, ElementoNoEncontrado


class PapeleraDialog:
    def __init__(self, padre, almacen: AlmacenModulo, usuario: str, on_restaurar=None):
        self.almacen = almacen
        self.usuario = usuario
        self.on_restaurar = on_restaurar

        self.win = tk.Toplevel(padre)
        self.win.title("Papelera")
        ancho = min(700, padre.winfo_screenwidth() - 60)
        alto = min(420, padre.winfo_screenheight() - 120)
        x = (padre.winfo_screenwidth() - ancho) // 2
        y = max(10, (padre.winfo_screenheight() - alto) // 2 - 30)
        self.win.geometry(f"{ancho}x{alto}+{x}+{y}")
        self.win.configure(bg=C_FONDO)
        self.win.transient(padre)
        self.win.grab_set()

        self._construir_ui()
        self._cargar()

    def _construir_ui(self):
        tk.Label(
            self.win, text="Papelera",
            font=(FUENTE, 13, "bold"), bg=C_FONDO, fg=C_AZUL
        ).pack(anchor="w", padx=18, pady=(16, 8))

        self.marco_lista = tk.Frame(
            self.win, bg=C_PANEL,
            highlightthickness=1, highlightbackground=C_SUAVE
        )
        self.marco_lista.pack(fill="both", expand=True, padx=18, pady=(0, 10))

        self.tree = ttk.Treeview(
            self.marco_lista, show="tree", selectmode="browse",
            columns=("fecha", "revision"),
        )
        self.tree.column("#0", stretch=True, minwidth=200)
        self.tree.column("fecha", width=140, stretch=False, anchor="w")
        self.tree.column("revision", width=70, stretch=False, anchor="e")
        self.tree.heading("#0", text="Nombre")
        self.tree.heading("fecha", text="Eliminado el")
        self.tree.heading("revision", text="Revisión")
        self.tree.pack(side="left", fill="both", expand=True)

        barra = ttk.Scrollbar(
            self.marco_lista, orient="vertical", command=self.tree.yview
        )
        self.tree.config(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y")

        btn_frame = tk.Frame(self.win, bg=C_FONDO)
        btn_frame.pack(fill="x", padx=18, pady=(0, 14))
        btn_frame.columnconfigure(0, weight=1, uniform="botones")
        btn_frame.columnconfigure(1, weight=1, uniform="botones")

        tk.Button(
            btn_frame, text="Restaurar", command=self._restaurar,
            bg=C_AZUL, fg="#FFFFFF", activebackground=C_AZUL,
            activeforeground="#FFFFFF", relief="flat", bd=0,
            font=(FUENTE, 10, "bold"), cursor="hand2",
        ).grid(row=0, column=0, sticky="ew", padx=(0, 4))

        tk.Button(
            btn_frame, text="CERRAR", command=self.win.destroy,
            bg=C_PANEL, fg=C_AZUL, activebackground="#E8EEF9",
            activeforeground=C_AZUL, relief="flat", bd=0,
            font=(FUENTE, 10, "bold"), cursor="hand2",
        ).grid(row=0, column=1, sticky="ew", padx=(4, 0))

    def _cargar(self):
        self.tree.delete(*self.tree.get_children())
        self.mapa = {}
        elementos = self.almacen.listar(incluir_eliminados=True)
        for elem in elementos:
            if not elem.get("eliminado"):
                continue
            iid = elem["id"]
            self.mapa[iid] = elem
            nombre = elem["datos"].get("nombre", "")
            fecha = elem.get("fecha_eliminado", "")
            if fecha:
                try:
                    fecha = fecha[:16].replace("T", " ")
                except Exception:
                    pass
            self.tree.insert(
                "", "end", iid=iid,
                text="   " + nombre,
                values=(fecha, elem["revision"]),
            )

    def _restaurar(self):
        seleccion = self.tree.selection()
        if not seleccion:
            messagebox.showinfo(
                "Selecciona un elemento",
                "Selecciona primero la meta que quieres restaurar.",
                parent=self.win,
            )
            return
        iid = seleccion[0]
        elem = self.mapa.get(iid)
        if elem is None:
            return
        nombre = elem["datos"]["nombre"]
        try:
            self.almacen.restaurar(iid, self.usuario)
        except ElementoNoEncontrado as error:
            messagebox.showerror("Error", str(error), parent=self.win)
            return
        self._cargar()
        if self.on_restaurar:
            self.on_restaurar()
        messagebox.showinfo(
            "Restaurada",
            f"La meta «{nombre}» fue restaurada.",
            parent=self.win,
        )


class VersionesDialog:
    def __init__(self, padre, almacen: AlmacenModulo, elemento: dict, usuario: str, on_restaurar=None):
        self.almacen = almacen
        self.elemento = elemento
        self.usuario = usuario
        self.on_restaurar = on_restaurar
        self.id_elemento = elemento["id"]

        self.win = tk.Toplevel(padre)
        self.win.title("Versiones")
        ancho = min(900, padre.winfo_screenwidth() - 60)
        alto = min(650, padre.winfo_screenheight() - 120)
        x = (padre.winfo_screenwidth() - ancho) // 2
        y = max(10, (padre.winfo_screenheight() - alto) // 2 - 30)
        self.win.geometry(f"{ancho}x{alto}+{x}+{y}")
        self.win.configure(bg=C_FONDO)
        self.win.transient(padre)
        self.win.grab_set()

        self._construir_ui()
        self._cargar()

    def _construir_ui(self):
        nombre = self.elemento["datos"].get("nombre", "")
        tk.Label(
            self.win, text=f"Versiones — {nombre}",
            font=(FUENTE, 13, "bold"), bg=C_FONDO, fg=C_AZUL
        ).pack(anchor="w", padx=18, pady=(16, 8))

        # Lista de versiones anteriores
        tk.Label(
            self.win, text="Versiones anteriores:",
            font=(FUENTE, 10, "bold"), bg=C_FONDO, fg=C_TEXTO
        ).pack(anchor="w", padx=18, pady=(4, 2))

        self.lista_versiones = tk.Listbox(
            self.win, height=6, font=(FUENTE, 10),
            bg=C_PANEL, fg=C_TEXTO, selectbackground=C_AZUL,
            selectforeground="#FFFFFF", highlightthickness=0,
        )
        self.lista_versiones.pack(fill="x", padx=18, pady=(0, 8))
        self.lista_versiones.bind("<<ListboxSelect>>", self._al_seleccionar_version)

        # Áreas de comparación
        self.frame_comparar = tk.Frame(self.win, bg=C_FONDO)
        self.frame_comparar.pack(fill="both", expand=True, padx=18, pady=(0, 8))
        self.frame_comparar.columnconfigure(0, weight=1)
        self.frame_comparar.columnconfigure(1, weight=1)
        self.frame_comparar.rowconfigure(0, weight=1)

        # Izquierda: versión seleccionada
        panel_izq = tk.Frame(self.frame_comparar, bg=C_PANEL,
                             highlightthickness=1, highlightbackground=C_SUAVE)
        panel_izq.grid(row=0, column=0, sticky="nsew", padx=(0, 4))
        panel_izq.columnconfigure(0, weight=1)
        panel_izq.rowconfigure(1, weight=1)

        tk.Label(
            panel_izq, text="Versión anterior",
            font=(FUENTE, 10, "bold"), bg=C_PANEL, fg=C_SUAVE
        ).grid(row=0, column=0, sticky="w", padx=6, pady=(6, 2))

        self.texto_anterior = tk.Text(
            panel_izq, wrap="word", font=(FUENTE, 10),
            padx=8, pady=8, bg=C_PANEL, fg=C_TEXTO, relief="flat",
        )
        estilo_texto(self.texto_anterior)
        self.texto_anterior.grid(row=1, column=0, sticky="nsew", padx=6, pady=(0, 6))

        # Derecha: versión actual
        panel_der = tk.Frame(self.frame_comparar, bg=C_PANEL,
                             highlightthickness=1, highlightbackground=C_SUAVE)
        panel_der.grid(row=0, column=1, sticky="nsew", padx=(4, 0))
        panel_der.columnconfigure(0, weight=1)
        panel_der.rowconfigure(1, weight=1)

        tk.Label(
            panel_der, text="Versión actual",
            font=(FUENTE, 10, "bold"), bg=C_PANEL, fg=C_SUAVE
        ).grid(row=0, column=0, sticky="w", padx=6, pady=(6, 2))

        self.texto_actual = tk.Text(
            panel_der, wrap="word", font=(FUENTE, 10),
            padx=8, pady=8, bg=C_PANEL, fg=C_TEXTO, relief="flat",
        )
        estilo_texto(self.texto_actual)
        self.texto_actual.grid(row=1, column=0, sticky="nsew", padx=6, pady=(0, 6))

        # Botones
        btn_frame = tk.Frame(self.win, bg=C_FONDO)
        btn_frame.pack(fill="x", padx=18, pady=(0, 14))
        btn_frame.columnconfigure(0, weight=1, uniform="botones")
        btn_frame.columnconfigure(1, weight=1, uniform="botones")

        self.btn_restaurar = tk.Button(
            btn_frame, text="Restaurar esta versión", command=self._restaurar_version,
            bg=C_AZUL, fg="#FFFFFF", activebackground=C_AZUL,
            activeforeground="#FFFFFF", relief="flat", bd=0,
            font=(FUENTE, 10, "bold"), cursor="hand2", state="disabled",
        )
        self.btn_restaurar.grid(row=0, column=0, sticky="ew", padx=(0, 4))

        tk.Button(
            btn_frame, text="CERRAR", command=self.win.destroy,
            bg=C_PANEL, fg=C_AZUL, activebackground="#E8EEF9",
            activeforeground=C_AZUL, relief="flat", bd=0,
            font=(FUENTE, 10, "bold"), cursor="hand2",
        ).grid(row=0, column=1, sticky="ew", padx=(4, 0))

    def _cargar(self):
        self.lista_versiones.delete(0, tk.END)
        self.versiones = self.almacen.obtener_versiones(self.id_elemento)
        for v in self.versiones:
            rev = v["revision"]
            fecha = v.get("fecha_modificacion", "")[:16].replace("T", " ")
            nombre = v["datos"].get("nombre", "")
            self.lista_versiones.insert(
                tk.END, f"Rev. {rev} — {nombre} ({fecha})"
            )

        # Mostrar versión actual
        actual = self.elemento["datos"].get("texto", "") or self.elemento["datos"].get("plantilla", "")
        self.texto_actual.config(state="normal")
        self.texto_actual.delete("1.0", tk.END)
        self.texto_actual.insert("1.0", actual)
        self.texto_actual.config(state="disabled")

        # Seleccionar primera versión si existe
        if self.versiones:
            self.lista_versiones.selection_set(0)
            self._al_seleccionar_version(None)
            self.btn_restaurar.config(state="normal")

    def _al_seleccionar_version(self, event):
        seleccion = self.lista_versiones.curselection()
        if not seleccion:
            return
        indice = seleccion[0]
        v = self.versiones[indice]
        plantilla = v["datos"].get("texto", "") or v["datos"].get("plantilla", "")
        nombre = v["datos"].get("nombre", "")
        self.btn_restaurar.config(text=f"Restaurar Rev. {v['revision']} («{nombre}»)")
        self.texto_anterior.config(state="normal")
        self.texto_anterior.delete("1.0", tk.END)
        self.texto_anterior.insert("1.0", plantilla)
        self.texto_anterior.config(state="disabled")

    def _restaurar_version(self):
        seleccion = self.lista_versiones.curselection()
        if not seleccion:
            return
        indice = seleccion[0]
        v = self.versiones[indice]
        try:
            self.almacen.modificar(
                self.id_elemento,
                dict(v["datos"]),
                self.elemento["revision"],
                self.usuario,
            )
        except Exception as error:
            messagebox.showerror("Error", str(error), parent=self.win)
            return
        if self.on_restaurar:
            self.on_restaurar()
        messagebox.showinfo(
            "Restaurada",
            f"Se restauró la versión {v['revision']}.",
            parent=self.win,
        )
        self.win.destroy()
