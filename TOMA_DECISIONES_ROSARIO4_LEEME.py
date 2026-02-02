import tkinter as tk
from tkinter import ttk, simpledialog, messagebox, filedialog
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt
import copy
import json
import pandas as pd
from PIL import Image, ImageTk

plt.rcParams.update({"font.size": 12})

DEFAULT_ALTERNATIVES = ["Alternativa A", "Alternativa B"]
DEFAULT_CRITERIA = [
    {"name": "Reducción de escurrimiento", "type": "Beneficio"},
    {"name": "Costo de inversión", "type": "Costo"},
    {"name": "Aceptación social", "type": "Beneficio"},
]

class DecisionApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Decisión Multicriterio Jerárquica para cuencas hidrológicas")
        self.root.geometry("1400x800")

        self.alternatives = copy.deepcopy(DEFAULT_ALTERNATIVES)
        self.criteria = copy.deepcopy(DEFAULT_CRITERIA)
        self.composites = []

        self.entries = {}
        self.type_vars = {}

        self.main_frame = ttk.Frame(root)
        self.main_frame.pack(fill="both", expand=True, padx=10, pady=10)

        self.matrix_frame = ttk.LabelFrame(self.main_frame, text="Matriz de evaluación (Subcriterios)")
        self.matrix_frame.grid(row=0, column=0, sticky="nw")

        self.comp_frame = ttk.LabelFrame(self.main_frame, text="Criterios compuestos (Jerarquía)")
        self.comp_frame.grid(row=0, column=1, sticky="nw", padx=10)

        self.result_frame = ttk.LabelFrame(self.main_frame, text="Resultados")
        self.result_frame.grid(row=0, column=2, sticky="nw")

        self.control_frame = ttk.Frame(self.main_frame)
        self.control_frame.grid(row=1, column=0, columnspan=3, pady=10)

        self.build_matrix()
        self.build_composites_panel()
        self.build_results()
        self.build_plot()
        self.build_controls()

    # ---------------- MATRIZ ----------------
    def build_matrix(self):
        for w in self.matrix_frame.winfo_children():
            w.destroy()

        self.entries.clear()
        self.type_vars.clear()

        self.matrix_status = ttk.Label(self.matrix_frame, text="")
        self.matrix_status.grid(row=0, column=0, columnspan=10, sticky="w", pady=5)

        ttk.Label(self.matrix_frame, text="Subcriterio").grid(row=1, column=0)
        ttk.Label(self.matrix_frame, text="Tipo").grid(row=1, column=1)
        for j, alt in enumerate(self.alternatives):
            lbl = ttk.Label(self.matrix_frame, text=alt, cursor="hand2")
            lbl.grid(row=1, column=j + 2)
            lbl.bind("<Double-Button-1>", lambda e, a=alt: self.rename_alternative(a))

        for i, c in enumerate(self.criteria):
            lbl = ttk.Label(self.matrix_frame, text=c["name"], cursor="hand2")
            lbl.grid(row=i + 2, column=0, sticky="w")
            lbl.bind("<Double-Button-1>", lambda e, crit=c: self.rename_criterion(crit))

            var = tk.StringVar(master=self.root, value=c["type"])
            self.type_vars[c["name"]] = var
            ttk.Combobox(self.matrix_frame, values=["Beneficio", "Costo"], textvariable=var, state="readonly", width=10).grid(row=i + 2, column=1)

            for j, alt in enumerate(self.alternatives):
                e = ttk.Entry(self.matrix_frame, width=5)
                e.insert(0, "3")
                e.grid(row=i + 2, column=j + 2)
                self.entries[(c["name"], alt)] = e
                e.bind("<FocusOut>", lambda e, c=c["name"], a=alt: self.update_matrix_status())

        self.update_matrix_status()

    def is_matrix_complete(self):
        for c in self.criteria:
            for a in self.alternatives:
                raw = self.entries[(c["name"], a)].get().strip()
                if raw == "":
                    return False
                raw = raw.replace(",", ".")
                try:
                    float(raw)
                except ValueError:
                    return False
        return True

    def update_matrix_status(self):
        if self.is_matrix_complete():
            self.matrix_status.config(text="Matriz completa ✔️", foreground="green")
        else:
            self.matrix_status.config(text="Matriz incompleta ❌", foreground="red")

    def rename_criterion(self, crit):
        new = simpledialog.askstring("Renombrar subcriterio", "Nuevo nombre:", initialvalue=crit["name"])
        if not new:
            return
        old = crit["name"]
        crit["name"] = new
        for comp in self.composites:
            comp["subs"] = [new if s == old else s for s in comp["subs"]]
        self.build_matrix()

    def rename_alternative(self, old):
        new = simpledialog.askstring("Renombrar alternativa", "Nuevo nombre:", initialvalue=old)
        if not new:
            return
        self.alternatives[self.alternatives.index(old)] = new
        self.build_matrix()

    # ---------------- COMPUESTOS ----------------
    def build_composites_panel(self):
        for w in self.comp_frame.winfo_children():
            w.destroy()

        self.lb_comp = tk.Listbox(self.comp_frame, height=20, width=30)
        self.lb_comp.pack(side="left")

        btns = ttk.Frame(self.comp_frame)
        btns.pack(side="right", padx=5)

        ttk.Button(btns, text="▲", command=lambda: self.move_comp(-1)).pack(pady=2)
        ttk.Button(btns, text="▼", command=lambda: self.move_comp(1)).pack(pady=2)
        ttk.Button(btns, text="Eliminar", command=self.delete_composite).pack(pady=10)

        self.refresh_composites()

    def refresh_composites(self):
        self.lb_comp.delete(0, tk.END)
        for c in self.composites:
            self.lb_comp.insert(tk.END, c["name"])

    def move_comp(self, d):
        sel = self.lb_comp.curselection()
        if not sel:
            return
        i = sel[0]
        j = i + d
        if 0 <= j < len(self.composites):
            self.composites[i], self.composites[j] = self.composites[j], self.composites[i]
            self.refresh_composites()
            self.lb_comp.selection_set(j)

    def add_composite(self):
        name = simpledialog.askstring("Nuevo criterio compuesto", "Nombre:")
        if name:
            self.composites.append({"name": name, "subs": []})
            self.refresh_composites()

    def delete_composite(self):
        sel = self.lb_comp.curselection()
        if sel:
            del self.composites[sel[0]]
            self.refresh_composites()

    def open_composite_editor(self):
        top = tk.Toplevel(self.root)
        top.title("Asignar subcriterios a criterios compuestos")
        top.geometry("800x350")

        lb_sub = tk.Listbox(top, width=25, exportselection=False)
        lb_asg = tk.Listbox(top, width=25, exportselection=False)
        lb_cmp = tk.Listbox(top, width=25, exportselection=False)

        lb_sub.grid(row=1, column=0, padx=5)
        lb_asg.grid(row=1, column=2, padx=5)
        lb_cmp.grid(row=1, column=4, padx=5)

        for c in self.composites:
            lb_cmp.insert(tk.END, c["name"])
        if self.composites:
            lb_cmp.selection_set(0)

        def refresh():
            if not lb_cmp.curselection():
                return
            comp = self.composites[lb_cmp.curselection()[0]]
            lb_sub.delete(0, tk.END)
            lb_asg.delete(0, tk.END)

            assigned_global = set()
            for cc in self.composites:
                assigned_global.update(cc["subs"])

            for c in self.criteria:
                if c["name"] not in assigned_global or c["name"] in comp["subs"]:
                    lb_sub.insert(tk.END, c["name"])

            for s in comp["subs"]:
                lb_asg.insert(tk.END, s)

        def assign():
            if lb_sub.curselection() and lb_cmp.curselection():
                comp = self.composites[lb_cmp.curselection()[0]]
                sub = lb_sub.get(lb_sub.curselection()[0])
                if sub not in comp["subs"]:
                    comp["subs"].append(sub)
                refresh()

        def unassign():
            if lb_asg.curselection() and lb_cmp.curselection():
                comp = self.composites[lb_cmp.curselection()[0]]
                sub = lb_asg.get(lb_asg.curselection()[0])
                if sub in comp["subs"]:
                    comp["subs"].remove(sub)
                refresh()

        lb_sub.bind("<Double-Button-1>", lambda e: assign())
        lb_cmp.bind("<<ListboxSelect>>", lambda e: refresh())
        refresh()

        ttk.Button(top, text="→ Asignar", command=assign).grid(row=1, column=1)
        ttk.Button(top, text="← Quitar", command=unassign).grid(row=2, column=1)
        # Botón de guardar
        ttk.Button(top, text="Guardar asignaciones", command=lambda: messagebox.showinfo("Guardado", "Asignaciones guardadas")).grid(row=3, column=2, pady=10)

    # ---------------- RESULTADOS ----------------
    def build_results(self):
        self.result_box = tk.Text(self.result_frame, width=35, height=12)
        self.result_box.pack()

    def build_plot(self):
        self.fig, self.ax = plt.subplots(figsize=(6, 4))
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.result_frame)
        self.canvas.get_tk_widget().pack()

    # ---------------- CALCULO ----------------
    def calculate(self):
        try:
            scores_sub = {}
            for c in self.criteria:
                scores_sub[c["name"]] = {}
                for a in self.alternatives:
                    raw = self.entries[(c["name"], a)].get().strip().replace(",", ".")
                    if raw == "":
                        messagebox.showerror("Error", f"Valor vacío en {c['name']} / {a}")
                        return
                    try:
                        v = float(raw)
                    except ValueError:
                        messagebox.showerror("Error", f"Valor inválido en {c['name']} / {a}")
                        return
                    if self.type_vars[c["name"]].get() == "Costo":
                        v = 6 - v
                    scores_sub[c["name"]][a] = v

            scores_comp = {}
            for comp in self.composites:
                if not comp["subs"]:
                    continue
                scores_comp[comp["name"]] = {a: sum(scores_sub[s][a] for s in comp["subs"]) / len(comp["subs"]) for a in self.alternatives}

            if not scores_comp:
                scores_comp = scores_sub

            n = len(scores_comp)
            weights = [(n - i) / (n * (n + 1) / 2) for i in range(n)]
            final_scores = {a: 0 for a in self.alternatives}
            for w, cname in zip(weights, scores_comp):
                for a in self.alternatives:
                    final_scores[a] += scores_comp[cname][a] * w

            self.last_final = final_scores

            result_win = tk.Toplevel(self.root)
            result_win.title("Resultados y Gráfica")
            result_win.geometry("800x600")

            txt = tk.Text(result_win, width=40, height=15, font=("Arial", 10))
            txt.pack(side="left", fill="y", padx=5, pady=5)
            txt.insert(tk.END, "=== Resultados por criterio compuesto ===\n")
            for cname, vals in scores_comp.items():
                txt.insert(tk.END, f"\n{cname}:\n")
                for a, v in vals.items():
                    txt.insert(tk.END, f"  {a}: {round(v, 3)}\n")

            txt.insert(tk.END, "\n=== Ranking Final ===\n")
            for i, (a, s) in enumerate(sorted(final_scores.items(), key=lambda x: x[1], reverse=True), 1):
                txt.insert(tk.END, f"{i}. {a}: {round(s, 3)}\n")
            txt.config(state="disabled")

            fig_frame = tk.Frame(result_win)
            fig_frame.pack(side="right", fill="both", expand=True, padx=5, pady=5)
            fig, ax = plt.subplots(figsize=(6, 5))
            canvas = FigureCanvasTkAgg(fig, master=fig_frame)
            canvas.get_tk_widget().pack(fill="both", expand=True)

            sorted_alts = sorted(final_scores.items(), key=lambda x: x[1])
            ax.barh([a for a, s in sorted_alts], [s for a, s in sorted_alts], color='skyblue')
            ax.set_title("Ranking final", fontsize=14)
            ax.set_xlabel("Puntaje", fontsize=12)
            ax.set_ylabel("Alternativas", fontsize=12)
            ax.tick_params(axis='y', labelsize=10)
            ax.tick_params(axis='x', labelsize=10)
            fig.tight_layout()
            canvas.draw()

        except Exception as e:
            messagebox.showerror("Error inesperado", str(e))

    # ---------------- CONTROLES ----------------
    def build_controls(self):
        ttk.Button(self.control_frame, text="+ Subcriterio", command=self.add_criterion).grid(row=0, column=0, padx=3)
        ttk.Button(self.control_frame, text="+ Alternativa", command=self.add_alternative).grid(row=0, column=1, padx=3)
        ttk.Button(self.control_frame, text="+ Criterio compuesto", command=self.add_composite).grid(row=0, column=2, padx=3)
        ttk.Button(self.control_frame, text="Editar compuestos", command=self.open_composite_editor).grid(row=0, column=3, padx=3)
        ttk.Button(self.control_frame, text="Calcular", command=self.calculate).grid(row=0, column=4, padx=3)
        ttk.Button(self.control_frame, text="Guardar", command=self.save_project).grid(row=0, column=5, padx=3)
        ttk.Button(self.control_frame, text="Abrir", command=self.load_project).grid(row=0, column=6, padx=3)
        ttk.Button(self.control_frame, text="Exportar Excel", command=self.export_excel).grid(row=0, column=7, padx=3)
        ttk.Button(self.control_frame, text="Nueva matriz", command=self.new_matrix).grid(row=0, column=8, padx=3)
        ttk.Button(self.control_frame, text="LEEME - Operar software", command=self.show_readme_operar).grid(row=1, column=0, columnspan=4, pady=5)
        ttk.Button(self.control_frame, text="LEEME - Cálculos y jerarquía", command=self.show_readme_calculos).grid(row=1, column=4, columnspan=5, pady=5)

    # ---------------- AGREGAR ELEMENTOS ----------------
    def add_criterion(self):
        name = simpledialog.askstring("Nuevo subcriterio", "Nombre:")
        if name:
            self.criteria.append({"name": name, "type": "Beneficio"})
            self.build_matrix()

    def add_alternative(self):
        name = simpledialog.askstring("Nueva alternativa", "Nombre:")
        if name:
            self.alternatives.append(name)
            self.build_matrix()

    def new_matrix(self):
        self.criteria = copy.deepcopy(DEFAULT_CRITERIA)
        self.alternatives = copy.deepcopy(DEFAULT_ALTERNATIVES)
        self.composites = []
        self.build_matrix()
        self.refresh_composites()
        self.result_box.delete(1.0, tk.END)

    # ---------------- ARCHIVOS ----------------
    def save_project(self):
        file = filedialog.asksaveasfilename(defaultextension=".json")
        if not file:
            return
        matrix_values = {c["name"]: {a: self.entries[(c["name"], a)].get() for a in self.alternatives} for c in self.criteria}
        data = {"criteria": self.criteria, "alternatives": self.alternatives, "composites": self.composites, "matrix": matrix_values}
        with open(file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)

    def load_project(self):
        file = filedialog.askopenfilename(filetypes=[("JSON", "*.json")])
        if not file:
            return
        with open(file, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.criteria = data["criteria"]
        self.alternatives = data["alternatives"]
        self.composites = data["composites"]
        self.build_matrix()
        if "matrix" in data:
            for c in self.criteria:
                for a in self.alternatives:
                    if c["name"] in data["matrix"] and a in data["matrix"][c["name"]]:
                        self.entries[(c["name"], a)].delete(0, tk.END)
                        self.entries[(c["name"], a)].insert(0, data["matrix"][c["name"]][a])
        self.refresh_composites()
        self.update_matrix_status()

    def export_excel(self):
        if not hasattr(self, "last_final") or not self.last_final:
            messagebox.showwarning("Aviso", "No hay resultados para exportar. Calcule primero.")
            return
        file = filedialog.asksaveasfilename(defaultextension=".xlsx")
        if not file:
            return
        pd.DataFrame(self.last_final, index=["Puntaje"]).T.to_excel(file)
        messagebox.showinfo("Exportar Excel", f"Resultados exportados a {file}")

    # ---------------- LEEME ----------------
    def show_readme_operar(self):
        msg = """Cómo operar el software:
1. Agrega subcriterios y alternativas.
2. Completa la matriz de evaluación.
3. Define criterios compuestos y asigna subcriterios.
4. Presiona 'Calcular' para obtener resultados y gráficas.
5. Guarda o exporta los resultados."""
        messagebox.showinfo("LEEME - Operar software", msg)

    def show_readme_calculos(self):
        msg = """Cálculos y jerarquización:
- Cada subcriterio se evalúa por alternativa.
- Tipo 'Beneficio': mayor es mejor, 'Costo': menor es mejor (invertido: 6-v).
- Criterios compuestos: promedio de subcriterios asignados.
- Ranking final: ponderación según orden jerárquico:
    w_i = (n-i)/(n*(n+1)/2)
- Puntaje final: suma ponderada de criterios compuestos.
- Esto asegura que el orden jerárquico impacta la relevancia de cada criterio compuesto."""
        messagebox.showinfo("LEEME - Cálculos y jerarquía", msg)


# ---------------- PANTALLA DE INICIO ----------------
def show_startup(root):
    startup = tk.Toplevel(root)
    startup.title("Bienvenida - Toma de Decisiones")
    startup.geometry("900x600")
    startup.grab_set()

    img = Image.open("Imagen1.png")
    img.thumbnail((850, 450), Image.LANCZOS)
    img_tk = ImageTk.PhotoImage(img)
    lbl_img = tk.Label(startup, image=img_tk)
    lbl_img.image = img_tk
    lbl_img.pack(pady=30)

    img2 = Image.open("Imagen2.png")
    img2.thumbnail((850, 450), Image.LANCZOS)
    img2_tk = ImageTk.PhotoImage(img2)
    lbl_img2 = tk.Label(startup, image=img2_tk)
    lbl_img2.image = img2_tk
    lbl_img2.pack(pady=50)

    def start_app():
        startup.destroy()
        root.deiconify()

    ttk.Button(startup, text="Iniciar aplicación", command=start_app).pack(pady=20)
    lbl_text = tk.Label(
        startup, 
        text="¡Bienvenido al software de toma de decisiones!\n\nSigue los pasos para iniciar.\n\
        El sistema utiliza un método jerarquico analítico. Para recursos naturales puedes abrir\n\
        el archivo titulado: CALE_DSS2.JSON. Ahi puedes editar los criterios y las alternativas",
        font=("Arial", 16),      # Tamaño y tipo de letra
        fg="darkblue",            # Color del texto
        justify="center"          # Centrado si tiene varias líneas
    )
    lbl_text.pack(pady=10)

# ---------------- MAIN ----------------
if __name__ == "__main__":
    root = tk.Tk()
    root.withdraw()  # Oculta raíz mientras se muestra inicio
    show_startup(root)
    app = DecisionApp(root)
    root.mainloop()
