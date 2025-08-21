"""
Expense Tracker (Tkinter) — Refactored, OOP, deploy-ready

Features
- OOP architecture with ExpenseTrackerApp class
- Robust validation and friendlier errors
- Search, month filter, sortable table, delete row, CSV export
- Responsive grid layout and ttk styling
- Safe CSV path (Documents folder by default)

Run from source:
    python main_oop.py

Build to executable (see README and build scripts in this folder):
    Windows: build_windows.bat
    macOS:   bash build_mac.sh
"""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional

import pandas as pd
import tkinter as tk
from tkinter import ttk, messagebox
from tkcalendar import DateEntry


# ----------------------------
# Data Model
# ----------------------------
@dataclass
class Expense:
    item: str
    quantity: float
    unit_cost: float
    date: datetime

    @property
    def total_amount(self) -> float:
        return round(self.quantity * self.unit_cost, 2)

    def to_row(self) -> List[str]:
        return [
            self.item,
            f"{self.quantity}",
            f"{self.unit_cost}",
            f"{self.total_amount}",
            self.date.strftime("%Y-%m-%d"),
        ]


# ----------------------------
# Application
# ----------------------------
class ExpenseTrackerApp:
    COLUMNS = ("Item", "Quantity", "Unit Cost", "Total", "Date")

    def __init__(self, master: tk.Tk, data_file: str) -> None:
        self.master = master
        self.master.title("Expense Tracker")
        self.master.geometry("1100x700")
        self.master.configure(bg="#232323")
        self.data_file = data_file

        # State
        self.expenses: List[Expense] = []

        # Tk variables
        self.item_var = tk.StringVar()
        self.qty_var = tk.StringVar()
        self.cost_var = tk.StringVar()
        self.search_var = tk.StringVar()
        self.month_var = tk.StringVar(value="All")

        self._build_styles()
        self._build_ui()
        self._load_data()
        self._refresh_table()

    # ---------- Styles ----------
    def _build_styles(self) -> None:
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TLabel", foreground="#ffffff", background="#232323", font=("Perpetua", 12))
        style.configure("Header.TLabel", font=("Perpetua", 26, "bold"))
        style.configure("TButton", font=("Perpetua", 12))
        style.configure("Treeview", rowheight=28, font=("Perpetua", 12))
        style.configure("Treeview.Heading", font=("Perpetua", 12, "bold"))

    # ---------- UI ----------
    def _build_ui(self) -> None:
        self.master.grid_columnconfigure(0, weight=1)
        self.master.grid_rowconfigure(3, weight=1)

        # Title
        title = ttk.Label(self.master, text="Expense Tracker", style="Header.TLabel")
        title.grid(row=0, column=0, pady=(20, 10))

        # Row: Inputs
        form = ttk.Frame(self.master)
        form.grid(row=1, column=0, pady=(10, 0), sticky="ew")
        for i in range(10):
            form.grid_columnconfigure(i, weight=1)

        ttk.Label(form, text="Date").grid(row=0, column=0, sticky="w")
        self.date_entry = DateEntry(
            form,
            date_pattern="yyyy-mm-dd",
            background="darkblue",
            foreground="white",
            borderwidth=2,
            font=("Perpetua", 12),
            width=14,
        )
        self.date_entry.grid(row=1, column=0, padx=(0, 12), sticky="w")

        ttk.Label(form, text="Item").grid(row=0, column=1, sticky="w")
        item_ent = ttk.Entry(form, textvariable=self.item_var, width=28)
        item_ent.grid(row=1, column=1, padx=(0, 12), sticky="ew")

        ttk.Label(form, text="Quantity").grid(row=0, column=2, sticky="w")
        qty_ent = ttk.Entry(form, textvariable=self.qty_var, width=14)
        qty_ent.grid(row=1, column=2, padx=(0, 12), sticky="w")

        ttk.Label(form, text="Unit Cost").grid(row=0, column=3, sticky="w")
        cost_ent = ttk.Entry(form, textvariable=self.cost_var, width=14)
        cost_ent.grid(row=1, column=3, padx=(0, 12), sticky="w")

        add_btn = ttk.Button(form, text="Add Item", command=self._on_add)
        add_btn.grid(row=1, column=4, padx=(0, 12))

        clear_btn = ttk.Button(form, text="Clear", command=self._on_clear_inputs)
        clear_btn.grid(row=1, column=5)

        # Row: Tools (Search / Month Filter / Analyse)
        tools = ttk.Frame(self.master)
        tools.grid(row=2, column=0, pady=(10, 0), sticky="ew")
        tools.grid_columnconfigure(0, weight=1)

        search_box = ttk.Entry(tools, textvariable=self.search_var)
        search_box.grid(row=0, column=0, padx=(0, 12), sticky="ew")
        search_box.insert(0, "Search items…")
        search_box.bind("<FocusIn>", lambda e: self._ensure_search_placeholder(clear_only=True))
        search_box.bind("<KeyRelease>", lambda e: self._refresh_table())

        months = ["All"] + [datetime(2000, m, 1).strftime("%B") for m in range(1, 13)]
        month_dd = ttk.Combobox(tools, textvariable=self.month_var, values=months, state="readonly", width=16)
        month_dd.grid(row=0, column=1, padx=(0, 12))
        month_dd.bind("<<ComboboxSelected>>", lambda e: self._refresh_table())

        analyse_all = ttk.Button(tools, text="Analyse (All)", command=lambda: self._analyse(None))
        analyse_all.grid(row=0, column=2, padx=(0, 12))

        analyse_month = ttk.Button(tools, text="Analyse (Month)", command=lambda: self._analyse(self.month_var.get()))
        analyse_month.grid(row=0, column=3)

        # Row: Table
        table_frame = ttk.Frame(self.master)
        table_frame.grid(row=3, column=0, pady=12, padx=12, sticky="nsew")
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)

        self.tree = ttk.Treeview(table_frame, columns=self.COLUMNS, show="headings", selectmode="browse")
        for col in self.COLUMNS:
            self.tree.heading(col, text=col, command=lambda c=col: self._sort_by(c, reverse=False))
            width = 160 if col in ("Item",) else 120
            self.tree.column(col, width=width, anchor=tk.W)
        self.tree.grid(row=0, column=0, sticky="nsew")

        vsb = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        vsb.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=vsb.set)

        # Row: Actions
        actions = ttk.Frame(self.master)
        actions.grid(row=4, column=0, pady=(0, 16))
        del_btn = ttk.Button(actions, text="Delete Selected", command=self._on_delete_selected)
        del_btn.grid(row=0, column=0, padx=6)
        export_btn = ttk.Button(actions, text="Export CSV", command=self._save_data)
        export_btn.grid(row=0, column=1, padx=6)

    # ---------- Helpers ----------
    def _ensure_search_placeholder(self, clear_only: bool = False) -> None:
        if clear_only:
            if self.search_var.get() == "Search items…":
                self.search_var.set("")
                return
        if not self.search_var.get():
            self.search_var.set("Search items…")

        # ensure we always keep placeholder if empty
        if self.search_var.get().strip() == "":
            self.search_var.set("Search items…")

    def _on_clear_inputs(self) -> None:
        self.item_var.set("")
        self.qty_var.set("")
        self.cost_var.set("")
        self.date_entry.set_date(datetime.today())

    # ---------- Data I/O ----------
    def _load_data(self) -> None:
        # Ensure parent directory exists
        os.makedirs(os.path.dirname(self.data_file), exist_ok=True) if os.path.dirname(self.data_file) else None

        if not os.path.exists(self.data_file):
            df = pd.DataFrame(columns=["Item", "Quantity", "Cost", "Total Amount", "Date"])
            df.to_csv(self.data_file, index=False)
            return
        try:
            df = pd.read_csv(self.data_file)
            if not df.empty:
                df["Item"] = df["Item"].astype(str)
                df["Quantity"] = pd.to_numeric(df["Quantity"], errors="coerce").fillna(0).astype(float)
                df["Cost"] = pd.to_numeric(df["Cost"], errors="coerce").fillna(0).astype(float)
                df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
                for _, row in df.iterrows():
                    if pd.isna(row["Date"]):
                        continue
                    self.expenses.append(
                        Expense(
                            item=row["Item"],
                            quantity=float(row["Quantity"]),
                            unit_cost=float(row["Cost"]),
                            date=row["Date"].to_pydatetime(),
                        )
                    )
        except Exception as e:
            messagebox.showerror("Load Error", f"Failed to load data: {e}")

    def _save_data(self) -> None:
        try:
            rows = [
                {
                    "Item": e.item,
                    "Quantity": e.quantity,
                    "Cost": e.unit_cost,
                    "Total Amount": e.total_amount,
                    "Date": e.date.strftime("%Y-%m-%d"),
                }
                for e in self.expenses
            ]
            pd.DataFrame(rows).to_csv(self.data_file, index=False)
            messagebox.showinfo("Saved", f"Data exported to {os.path.abspath(self.data_file)}")
        except Exception as e:
            messagebox.showerror("Save Error", f"Failed to save data: {e}")

    # ---------- UI Events ----------
    def _on_add(self) -> None:
        item = self.item_var.get().strip()
        if not item or item == "Search items…":
            messagebox.showwarning("Input Needed", "Please enter an item name.")
            return
        try:
            qty = float(self.qty_var.get())
            if qty <= 0:
                raise ValueError
        except Exception:
            messagebox.showwarning("Invalid Quantity", "Quantity must be a positive number.")
            return
        try:
            cost = float(self.cost_var.get())
            if cost < 0:
                raise ValueError
        except Exception:
            messagebox.showwarning("Invalid Cost", "Unit cost must be a non-negative number.")
            return
        try:
            dt = datetime.strptime(self.date_entry.get(), "%Y-%m-%d")
        except Exception:
            messagebox.showwarning("Invalid Date", "Please select a valid date.")
            return

        exp = Expense(item=item, quantity=qty, unit_cost=cost, date=dt)
        self.expenses.append(exp)
        self._refresh_table()
        self._save_data()
        self._on_clear_inputs()

    def _on_delete_selected(self) -> None:
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Nothing Selected", "Please select a row to delete.")
            return
        values = self.tree.item(sel[0], "values")
        target_tuple = tuple(values)

        snapshot = self._filtered_sorted_expenses()
        tuples = [tuple(e.to_row()) for e in snapshot]
        try:
            pos = tuples.index(target_tuple)
        except ValueError:
            messagebox.showerror("Delete Error", "Could not identify the selected row.")
            return

        exp_obj = snapshot[pos]
        try:
            self.expenses.remove(exp_obj)
        except ValueError:
            # fallback by value equality
            for i, e in enumerate(self.expenses):
                if e.to_row() == exp_obj.to_row():
                    self.expenses.pop(i)
                    break
        self._refresh_table()
        self._save_data()

    # ---------- Table Handling ----------
    def _refresh_table(self) -> None:
        for row in self.tree.get_children():
            self.tree.delete(row)
        for exp in self._filtered_sorted_expenses():
            self.tree.insert("", tk.END, values=exp.to_row())

    def _filtered_sorted_expenses(self) -> List[Expense]:
        data = self.expenses[:]
        month_filter = self.month_var.get()
        if month_filter and month_filter != "All":
            data = [e for e in data if e.date.strftime("%B") == month_filter]

        q = self.search_var.get().strip()
        if q and q != "Search items…":
            ql = q.lower()
            data = [e for e in data if ql in e.item.lower()]

        data.sort(key=lambda e: e.date)
        return data

    def _sort_by(self, col: str, reverse: bool) -> None:
        if col == "Date":
            self.expenses.sort(key=lambda e: e.date, reverse=reverse)
        elif col == "Item":
            self.expenses.sort(key=lambda e: e.item.lower(), reverse=reverse)
        elif col == "Quantity":
            self.expenses.sort(key=lambda e: e.quantity, reverse=reverse)
        elif col == "Unit Cost":
            self.expenses.sort(key=lambda e: e.unit_cost, reverse=reverse)
        elif col == "Total":
            self.expenses.sort(key=lambda e: e.total_amount, reverse=reverse)
        self._refresh_table()
        self.tree.heading(col, command=lambda c=col: self._sort_by(c, not reverse))

    # ---------- Analysis ----------
    def _analyse(self, month_filter: Optional[str]) -> None:
        if not self.expenses:
            messagebox.showinfo("No Data", "No items to analyze.")
            return

        df = pd.DataFrame(
            {
                "Item": [e.item for e in self.expenses],
                "Total Amount": [e.total_amount for e in self.expenses],
                "Date": [e.date for e in self.expenses],
            }
        )
        if month_filter and month_filter != "All":
            df = df[df["Date"].dt.strftime("%B") == month_filter]
            if df.empty:
                messagebox.showinfo("No Data", f"No expenses found for {month_filter}.")
                return
            grouped = df.groupby("Item")["Total Amount"].sum().sort_values(ascending=False)
            self._plot_bar(grouped.index.tolist(), grouped.values.tolist(), f"Expense Analysis - {month_filter}", "Item", "Total Cost")
        else:
            df["Month"] = df["Date"].dt.strftime("%B")
            grouped_month = df.groupby("Month")["Total Amount"].sum()
            month_order = [datetime(2000, m, 1).strftime("%B") for m in range(1, 13)]
            grouped_month = grouped_month.reindex(month_order).dropna()
            if grouped_month.empty:
                messagebox.showinfo("No Data", "No expenses to summarize.")
                return
            breakdown = "\n".join([f"{m}: ${v:.2f}" for m, v in grouped_month.items()])
            messagebox.showinfo("Monthly Spending Breakdown", breakdown)
            self._plot_bar(grouped_month.index.tolist(), grouped_month.values.tolist(), "Monthly Expense Summary", "Month", "Total Spending")

    def _plot_bar(self, labels: List[str], values: List[float], title: str, xlabel: str, ylabel: str) -> None:
        from matplotlib import pyplot as plt
        plt.figure(figsize=(14, 5))
        plt.bar(labels, values, width=0.5)
        plt.ylabel(ylabel)
        plt.xlabel(xlabel)
        plt.title(title)
        plt.xticks(rotation=45, ha="right")
        plt.tight_layout()
        plt.show()


# ----------------------------
# Entrypoint
# ----------------------------
def default_data_path() -> str:
    # Save in Documents by default so it's always writable
    docs = os.path.join(os.path.expanduser("~"), "Documents")
    return os.path.join(docs, "ExpenseTrackerData.csv")

def main() -> None:
    root = tk.Tk()
    app = ExpenseTrackerApp(root, data_file=default_data_path())
    root.mainloop()

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        # In case Tk is not initialized or other fatal errors
        try:
            messagebox.showerror("Fatal Error", f"An unexpected error occurred and the app will close.\n\n{exc}")
        except Exception:
            print(f"Fatal Error: {exc}", file=sys.stderr)
        sys.exit(1)
