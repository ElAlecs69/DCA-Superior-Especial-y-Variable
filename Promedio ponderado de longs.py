import tkinter as tk
from tkinter import ttk
import math

MAKER_FEE = 0.0002      # 0.02%
DEFAULT_MM = 0.005     # 0.5% maintenance margin (Bybit approx)

class DcaApp:
    def __init__(self, root):
        self.root = root
        root.title("DCA Long / Short – Promedio y Liquidación")

        self.entries = []
        self.side = tk.StringVar(value="LONG")

        self.build_ui()

    # ---------------- UI ---------------- #

    def build_ui(self):
        top = ttk.Frame(self.root)
        top.pack(padx=10, pady=5)

        ttk.Label(top, text="Valor de la entrada").grid(row=0, column=0)
        ttk.Label(top, text="Precio de entrada").grid(row=0, column=1)
        ttk.Label(top, text="Apalancamiento").grid(row=0, column=2)

        self.capital = tk.DoubleVar()
        self.price = tk.DoubleVar()
        self.leverage = tk.IntVar(value=2)

        ttk.Entry(top, textvariable=self.capital, width=10).grid(row=1, column=0)
        ttk.Entry(top, textvariable=self.price, width=10).grid(row=1, column=1)
        ttk.Entry(top, textvariable=self.leverage, width=6).grid(row=1, column=2)

        ttk.Button(top, text="Agregar entrada", command=self.add_entry).grid(row=1, column=3, padx=5)
        ttk.Button(top, text="Distribuciones automáticas", command=self.open_distribution_window).grid(row=2, column=0, columnspan=4, pady=5)

        ttk.Radiobutton(top, text="LONG", variable=self.side, value="LONG", command=self.update).grid(row=1, column=4)
        ttk.Radiobutton(top, text="SHORT", variable=self.side, value="SHORT", command=self.update).grid(row=1, column=5)

        # ---- Tabla ---- #

        self.tree = ttk.Treeview(
            self.root,
            columns=("n", "cap", "price", "liq", "lev"),
            show="headings",
            height=8
        )

        self.tree.heading("n", text="#")
        self.tree.heading("cap", text="Valor de la entrada")
        self.tree.heading("price", text="Precio de la entrada")
        self.tree.heading("liq", text="Liquidación de la entrada")
        self.tree.heading("lev", text="Apalancamiento")

        self.tree.pack(padx=10, pady=5)

        # ---- Resultados ---- #

        self.lbl_total = ttk.Label(self.root)
        self.lbl_avg = ttk.Label(self.root)
        self.lbl_liq = ttk.Label(self.root)

        self.lbl_total.pack()
        self.lbl_avg.pack()
        self.lbl_liq.pack()

    # ---------------- Core Logic ---------------- #

    def add_entry(self):
        # añadir entrada manual usando el apalancamiento actual
        self.entries.append((self.capital.get(), self.price.get(), float(self.leverage.get())))
        self.update()

    def update(self):
        for i in self.tree.get_children():
            self.tree.delete(i)

        # Calcular y mostrar por fila la liquidación acumulada y el apalancamiento
        total_cap = 0.0
        total_size = 0.0
        fee_cost = 0.0
        total_notional = 0.0

        # acumulador de entradas para calcular liq por fila
        accum = []
        for i, entry in enumerate(self.entries, 1):
            if len(entry) == 2:
                cap, price = entry
                L_i = float(self.leverage.get())
            else:
                cap, price, L_i = entry

            accum.append((cap, price, L_i))

            # recalcular acumulados hasta esta fila
            total_cap_acc = sum(c for c, p, l in accum)
            total_size_acc = 0.0
            total_notional_acc = 0.0
            fee_cost_acc = 0.0
            for c, p, l in accum:
                total_size_acc += c * l / p if p != 0 else 0
                total_notional_acc += c * l
                fee_cost_acc += c * MAKER_FEE

            if total_size_acc == 0:
                liq_acc = price
            else:
                avg_price_acc = total_notional_acc / total_size_acc
                L_eff_acc = total_notional_acc / total_cap_acc if total_cap_acc != 0 else float(self.leverage.get())
                liq_acc = self.calc_liquidation(avg_price_acc, total_cap_acc, fee_cost_acc, L_eff_acc)

            # insertar fila con liq acumulada y leverage de la entrada
            self.tree.insert("", "end", values=(
                i,
                f"{cap:.5f}",
                f"{price:.5f}",
                f"{liq_acc:.5f}",
                f"{L_i:.2f}"
            ))

            # actualizar totales globales para mostrar al final
            total_cap += cap
            total_size += cap * L_i / price if price != 0 else 0
            total_notional += cap * L_i
            fee_cost += cap * MAKER_FEE

        if total_size == 0:
            return

        avg_price = total_notional / total_size if total_size != 0 else 0
        L_eff = total_notional / total_cap if total_cap != 0 else float(self.leverage.get())
        liq_price = self.calc_liquidation(avg_price, total_cap, fee_cost, L_eff)

        self.lbl_total.config(text=f"Capital total: {total_cap:.5f}")
        self.lbl_avg.config(text=f"Precio promedio: {avg_price:.5f}")
        self.lbl_liq.config(text=f"Liquidación: {liq_price:.5f}")

    def calc_liquidation(self, avg, capital, fees, L):
        mm = DEFAULT_MM

        if capital == 0:
            return avg

        if self.side.get() == "LONG":
            return avg * (1 - (1 / L) + mm) + fees / capital
        else:
            return avg * (1 + (1 / L) - mm) - fees / capital

    # ---------------- Distributions ---------------- #

    def open_distribution_window(self):
        win = tk.Toplevel(self.root)
        win.title("Distribución automática")

        ttk.Label(win, text="Capital total").grid(row=0, column=0)
        ttk.Label(win, text="Entrada inicial").grid(row=1, column=0)
        ttk.Label(win, text=f"Apalancamiento: {self.leverage.get()}").grid(row=2, column=1)
        ttk.Label(win, text="Distribución").grid(row=3, column=0)

        capital = tk.DoubleVar()
        price0 = tk.DoubleVar()
        disp_mode = tk.StringVar(value="Abajo-Arriba")

        ttk.Entry(win, textvariable=capital).grid(row=0, column=1)
        ttk.Entry(win, textvariable=price0).grid(row=1, column=1)

        # Mostrar nombres en español y mapear a modos internos
        display_options = ["Abajo-Arriba", "Arriba-Abajo", "Pirámide"]
        internal_map = {"Abajo-Arriba": "DOWN_UP", "Arriba-Abajo": "UP_DOWN", "Pirámide": "PIRAMIDE"}

        cb = ttk.Combobox(
            win,
            textvariable=disp_mode,
            values=display_options,
            state="readonly"
        )
        cb.grid(row=3, column=1)

        # checkbox para activar DCA superior especial (apalancamiento creciente)
        special_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(win, text="DCA superior especial", variable=special_var).grid(row=4, column=0, columnspan=2)

        # etiqueta que muestra cuántas entradas generará la distribución seleccionada
        entries_count_lbl = ttk.Label(win, text="Entradas: -")
        entries_count_lbl.grid(row=5, column=1)

        def update_count(event=None):
            m = internal_map.get(disp_mode.get(), "DOWN_UP")
            if m in ("DOWN_UP", "UP_DOWN"):
                entries_count_lbl.config(text="Entradas: 14")
            else:
                entries_count_lbl.config(text="Entradas: 19")

        cb.bind("<<ComboboxSelected>>", update_count)
        update_count()

        ttk.Button(win, text="Generar", command=lambda: self.apply_distribution(
            capital.get(), price0.get(), internal_map.get(disp_mode.get(), "DOWN_UP"), special_var.get(), win
        )).grid(row=6, column=0, columnspan=2, pady=10)

    def apply_distribution(self, capital, price0, mode, special, win):
        """
        Genera entradas según la distribución fija solicitada por el usuario.
        - DOWN_UP: [1,2,...,13,9] (14 entradas)
        - UP_DOWN: reverse of DOWN_UP
        - PIRAMIDE: [1,2,...,10,9,...,1] (19 entradas)

        Cada valor es un porcentaje del capital (suma 100%). Las entradas se
        colocan iterativamente: la primera en `price0`, las siguientes en la
        liquidación calculada de la posición acumulada.
        """
        self.entries.clear()

        # definir secuencias en porcentajes (suman 100)
        if mode == "DOWN_UP":
            pct = [1,2,3,4,5,6,7,8,9,9,10,11,12,13]
        elif mode == "UP_DOWN":
            pct = [9,13,12,11,10,9,8,7,6,5,4,3,2,1]
        else:  # PIRAMIDE
            pct = [1,2,3,4,5,6,7,8,9,10,9,8,7,6,5,4,3,2,1]

        weights = [x / 100.0 for x in pct]

        entries = []
        liq_price = None

        for i in range(len(weights)):
            cap_i = capital * weights[i]
            price_i = price0 if i == 0 else (liq_price if liq_price is not None else price0)

            # determinar leverage por entrada
            if special:
                L_i = float(i + 2)  # primera=2x, siguiente=3x, ...
            else:
                L_i = float(self.leverage.get())

            entries.append((cap_i, price_i, L_i))

            # recalcular liquidación acumulada usando leverage por entrada
            total_cap = sum(c for c, p, l in entries)
            total_size = 0
            total_notional = 0
            fee_cost = 0
            for c, p, l in entries:
                total_size += c * l / p if p != 0 else 0
                total_notional += c * l
                fee_cost += c * MAKER_FEE

            if total_size == 0:
                liq_price = price0
            else:
                avg_price = total_notional / total_size
                L_eff = total_notional / total_cap if total_cap != 0 else float(self.leverage.get())
                liq_price = self.calc_liquidation(avg_price, total_cap, fee_cost, L_eff)

        self.entries = entries
        self.update()
        win.destroy()

    def generate_weights(self, n, mode):
        # generador en forma de pirámide: 1,2,3,..,peak,..,3,2,1 (longitud n)
        mid = (n + 1) // 2
        w = list(range(1, mid + 1)) + list(range(mid - 1, 0, -1))
        w = w[:n]

        if mode == "UP_DOWN":
            # empezar por el tope y bajar
            w = w[::-1]
        elif mode == "MIDDLE":
            # ya es pirámide centrada
            pass
        else:  # DOWN_UP
            # empezar por abajo y subir (ya está así)
            pass

        s = sum(w)
        return [x / s for x in w]

# ---------------- Run ---------------- #

if __name__ == "__main__":
    root = tk.Tk()
    app = DcaApp(root)
    root.mainloop()
