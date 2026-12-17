import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk

DB_FILE = "supermarket.db"


class SupermarketGUI:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Supermarket Management System — Desktop UI")
        self.root.geometry("980x620")
        self.root.minsize(820, 520)

        self.cart = []  # List of dicts: {product_id, name, unit_price, qty, subtotal}
        self.store_map = {}     # "1 - GR8ST Groceries (Bhopal)" -> 1
        self.customer_map = {}  # "Walk-in Customer" -> None, "3 - Aman (6261477466)" -> 3

        self._ensure_tables()
        self._build_ui()
        self.refresh_all()

    def _get_conn(self):
        conn = sqlite3.connect(DB_FILE)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _ensure_tables(self):
        with self._get_conn() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS stores (
                    store_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    branch_name TEXT NOT NULL,
                    location TEXT NOT NULL,
                    contact_number TEXT
                );

                CREATE TABLE IF NOT EXISTS suppliers (
                    supplier_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    company_name TEXT NOT NULL,
                    contact_person TEXT,
                    phone TEXT,
                    email TEXT
                );

                CREATE TABLE IF NOT EXISTS products (
                    product_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    product_name TEXT NOT NULL,
                    category TEXT NOT NULL,
                    cost_price REAL NOT NULL,
                    sell_price REAL NOT NULL,
                    stock_qty INTEGER DEFAULT 0,
                    reorder_level INTEGER DEFAULT 10,
                    supplier_id INTEGER,
                    FOREIGN KEY (supplier_id) REFERENCES suppliers(supplier_id) ON DELETE SET NULL
                );

                CREATE TABLE IF NOT EXISTS customers (
                    customer_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    phone TEXT UNIQUE NOT NULL,
                    loyalty_pts INTEGER DEFAULT 0
                );

                CREATE TABLE IF NOT EXISTS orders (
                    order_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    store_id INTEGER NOT NULL,
                    customer_id INTEGER,
                    order_date DATETIME DEFAULT CURRENT_TIMESTAMP,
                    total_amount REAL NOT NULL,
                    FOREIGN KEY (store_id) REFERENCES stores(store_id),
                    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
                );

                CREATE TABLE IF NOT EXISTS order_items (
                    item_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_id INTEGER NOT NULL,
                    product_id INTEGER NOT NULL,
                    quantity INTEGER NOT NULL,
                    unit_price REAL NOT NULL,
                    FOREIGN KEY (order_id) REFERENCES orders(order_id) ON DELETE CASCADE,
                    FOREIGN KEY (product_id) REFERENCES products(product_id)
                );
                """
            )
            conn.commit()

    def _build_ui(self):
        style = ttk.Style(self.root)
        if "clam" in style.theme_names():
            style.theme_use("clam")

        header = ttk.Frame(self.root, padding=(16, 10))
        header.pack(fill="x")

        ttk.Label(
            header,
            text="Supermarket Management System",
            font=("Segoe UI", 16, "bold"),
        ).pack(side="left")

        ttk.Label(
            header,
            text=f"Database: {DB_FILE}",
            font=("Segoe UI", 10),
        ).pack(side="right")

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=14, pady=(0, 14))

        self.pos_tab = ttk.Frame(self.notebook, padding=12)
        self.admin_tab = ttk.Frame(self.notebook, padding=12)
        self.stats_tab = ttk.Frame(self.notebook, padding=12)
        self.menu_tab = ttk.Frame(self.notebook, padding=12)

        self.notebook.add(self.pos_tab, text="Cashier POS")
        self.notebook.add(self.admin_tab, text="Back Office (Inventory)")
        self.notebook.add(self.stats_tab, text="Orders & Low Stock")
        self.notebook.add(self.menu_tab, text="Menu Actions")

        self._build_menu_tab()
        self._build_pos_tab()
        self._build_admin_tab()
        self._build_stats_tab()

    def refresh_lookups(self):
        with self._get_conn() as conn:
            stores = conn.execute(
                "SELECT store_id, branch_name, location FROM stores ORDER BY store_id"
            ).fetchall()
            customers = conn.execute(
                "SELECT customer_id, name, phone FROM customers ORDER BY customer_id"
            ).fetchall()

        self.store_map.clear()
        store_labels = []
        for s in stores:
            label = f"{s['store_id']} - {s['branch_name']} ({s['location']})"
            self.store_map[label] = s["store_id"]
            store_labels.append(label)

        self.store_combo["values"] = store_labels
        if store_labels and not self.store_var.get():
            self.store_var.set(store_labels[0])

        self.customer_map = {"Walk-in Customer": None}
        cust_labels = ["Walk-in Customer"]
        for c in customers:
            label = f"{c['customer_id']} - {c['name']} ({c['phone']})"
            self.customer_map[label] = c["customer_id"]
            cust_labels.append(label)

        self.customer_combo["values"] = cust_labels
        if not self.customer_var.get():
            self.customer_var.set("Walk-in Customer")

    def _build_pos_tab(self):
        top_bar = ttk.Frame(self.pos_tab, padding=(0, 0, 0, 8))
        top_bar.pack(fill="x")

        ttk.Label(top_bar, text="Store Branch:").pack(side="left")
        self.store_var = tk.StringVar()
        self.store_combo = ttk.Combobox(
            top_bar, textvariable=self.store_var, state="readonly", width=36
        )
        self.store_combo.pack(side="left", padx=(6, 18))

        ttk.Label(top_bar, text="Customer:").pack(side="left")
        self.customer_var = tk.StringVar()
        self.customer_combo = ttk.Combobox(
            top_bar, textvariable=self.customer_var, state="readonly", width=32
        )
        self.customer_combo.pack(side="left", padx=(6, 10))

        ttk.Button(top_bar, text="Refresh Lists", command=self.refresh_all).pack(side="right")

        split = ttk.Frame(self.pos_tab)
        split.pack(fill="both", expand=True)

        left = ttk.LabelFrame(split, text="Available Products", padding=10)
        left.pack(side="left", fill="both", expand=True, padx=(0, 8))

        cols = ("id", "name", "category", "price", "stock")
        self.pos_tree = ttk.Treeview(left, columns=cols, show="headings", height=14)
        for col, title, w in [
            ("id", "ID", 45),
            ("name", "Product Name", 180),
            ("category", "Category", 105),
            ("price", "Sell Price", 80),
            ("stock", "Stock Qty", 75),
        ]:
            self.pos_tree.heading(col, text=title)
            self.pos_tree.column(col, width=w, anchor="center" if col != "name" else "w")
        self.pos_tree.pack(fill="both", expand=True)

        add_bar = ttk.Frame(left, padding=(0, 8, 0, 0))
        add_bar.pack(fill="x")

        ttk.Label(add_bar, text="Qty:").pack(side="left")
        self.qty_var = tk.StringVar(value="1")
        ttk.Entry(add_bar, textvariable=self.qty_var, width=6).pack(side="left", padx=(4, 10))
        ttk.Button(add_bar, text="Add to Cart", command=self.add_to_cart).pack(side="left")

        right = ttk.LabelFrame(split, text="Current Bill / Cart", padding=10)
        right.pack(side="right", fill="both", expand=True, padx=(8, 0))

        cart_cols = ("name", "qty", "price", "subtotal")
        self.cart_tree = ttk.Treeview(right, columns=cart_cols, show="headings", height=14)
        for col, title, w in [
            ("name", "Item", 170),
            ("qty", "Qty", 50),
            ("price", "Unit Price", 80),
            ("subtotal", "Subtotal", 85),
        ]:
            self.cart_tree.heading(col, text=title)
            self.cart_tree.column(col, width=w, anchor="center" if col != "name" else "w")
        self.cart_tree.pack(fill="both", expand=True)

        self.total_var = tk.StringVar(value="Grand Total: 0.00")
        ttk.Label(
            right,
            textvariable=self.total_var,
            font=("Segoe UI", 12, "bold"),
        ).pack(anchor="e", pady=(8, 8))

        btn_row = ttk.Frame(right)
        btn_row.pack(fill="x")
        ttk.Button(btn_row, text="Clear Cart", command=self.clear_cart).pack(side="left")
        ttk.Button(btn_row, text="Complete Checkout", command=self.checkout).pack(side="right")

    def add_to_cart(self):
        selected = self.pos_tree.selection()
        if not selected:
            messagebox.showwarning("Select Product", "Please select a product from the left table.")
            return

        try:
            qty = int(self.qty_var.get().strip())
            if qty <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid Quantity", "Enter a positive whole number for quantity.")
            return

        row = self.pos_tree.item(selected[0], "values")
        prod_id = int(row[0])
        name = row[1]
        unit_price = float(row[3])
        stock = int(row[4])

        already_in_cart = sum(item["qty"] for item in self.cart if item["product_id"] == prod_id)
        if already_in_cart + qty > stock:
            messagebox.showwarning("Insufficient Stock", f"Only {stock - already_in_cart} unit(s) available.")
            return

        for item in self.cart:
            if item["product_id"] == prod_id:
                item["qty"] += qty
                item["subtotal"] = round(item["qty"] * item["unit_price"], 2)
                break
        else:
            self.cart.append(
                {
                    "product_id": prod_id,
                    "name": name,
                    "unit_price": unit_price,
                    "qty": qty,
                    "subtotal": round(unit_price * qty, 2),
                }
            )

        self._refresh_cart_view()

    def clear_cart(self):
        self.cart.clear()
        self._refresh_cart_view()

    def _refresh_cart_view(self):
        for item in self.cart_tree.get_children():
            self.cart_tree.delete(item)

        grand_total = 0.0
        for entry in self.cart:
            grand_total += entry["subtotal"]
            self.cart_tree.insert(
                "",
                "end",
                values=(
                    entry["name"],
                    entry["qty"],
                    f"{entry['unit_price']:.2f}",
                    f"{entry['subtotal']:.2f}",
                ),
            )
        self.total_var.set(f"Grand Total: {grand_total:.2f}")

    def checkout(self):
        if not self.cart:
            messagebox.showinfo("Empty Cart", "Add at least one item before checking out.")
            return

        store_id = self.store_map.get(self.store_var.get())
        if not store_id:
            messagebox.showerror("Missing Store", "Add a store branch first or select one.")
            return

        customer_id = self.customer_map.get(self.customer_var.get())
        total_amount = round(sum(item["subtotal"] for item in self.cart), 2)
        earned_points = int(total_amount // 100)

        try:
            with self._get_conn() as conn:
                cur = conn.cursor()

                for item in self.cart:
                    cur.execute(
                        "SELECT stock_qty FROM products WHERE product_id = ?",
                        (item["product_id"],),
                    )
                    prod = cur.fetchone()
                    if not prod or prod["stock_qty"] < item["qty"]:
                        raise ValueError(f"Not enough stock for {item['name']}.")

                cur.execute(
                    """
                    INSERT INTO orders (store_id, customer_id, total_amount)
                    VALUES (?, ?, ?)
                    """,
                    (store_id, customer_id, total_amount),
                )
                order_id = cur.lastrowid

                for item in self.cart:
                    cur.execute(
                        """
                        INSERT INTO order_items (order_id, product_id, quantity, unit_price)
                        VALUES (?, ?, ?, ?)
                        """,
                        (order_id, item["product_id"], item["qty"], item["unit_price"]),
                    )
                    cur.execute(
                        """
                        UPDATE products
                        SET stock_qty = stock_qty - ?
                        WHERE product_id = ?
                        """,
                        (item["qty"], item["product_id"]),
                    )

                if customer_id is not None and earned_points > 0:
                    cur.execute(
                        """
                        UPDATE customers
                        SET loyalty_pts = COALESCE(loyalty_pts, 0) + ?
                        WHERE customer_id = ?
                        """,
                        (earned_points, customer_id),
                    )

                conn.commit()
        except Exception as exc:
            messagebox.showerror("Checkout Failed", str(exc))
            return

        msg = f"Order #{order_id} saved!\nTotal Amount: {total_amount:.2f}"
        if customer_id is not None and earned_points > 0:
            msg += f"\nLoyalty Points Added: +{earned_points}"

        messagebox.showinfo("Checkout Complete", msg)
        self.clear_cart()
        self.refresh_products()
        self.refresh_overview()

    def _build_admin_tab(self):
        form = ttk.LabelFrame(self.admin_tab, text="Add or Restock Product", padding=12)
        form.pack(fill="x", pady=(0, 10))

        self.name_var = tk.StringVar()
        self.cat_var = tk.StringVar(value="Confectionery")
        self.cost_var = tk.StringVar()
        self.sell_var = tk.StringVar()
        self.stock_var = tk.StringVar()
        self.reorder_var = tk.StringVar(value="10")

        ttk.Label(form, text="Name:").grid(row=0, column=0, padx=4, pady=4, sticky="w")
        ttk.Entry(form, textvariable=self.name_var, width=20).grid(row=0, column=1, padx=4, pady=4)

        ttk.Label(form, text="Category:").grid(row=0, column=2, padx=4, pady=4, sticky="w")
        ttk.Entry(form, textvariable=self.cat_var, width=15).grid(row=0, column=3, padx=4, pady=4)

        ttk.Label(form, text="Cost:").grid(row=0, column=4, padx=4, pady=4, sticky="w")
        ttk.Entry(form, textvariable=self.cost_var, width=9).grid(row=0, column=5, padx=4, pady=4)

        ttk.Label(form, text="Sell Price:").grid(row=0, column=6, padx=4, pady=4, sticky="w")
        ttk.Entry(form, textvariable=self.sell_var, width=9).grid(row=0, column=7, padx=4, pady=4)

        ttk.Label(form, text="Stock Qty:").grid(row=1, column=0, padx=4, pady=4, sticky="w")
        ttk.Entry(form, textvariable=self.stock_var, width=9).grid(row=1, column=1, padx=4, pady=4, sticky="w")

        ttk.Label(form, text="Reorder Lvl:").grid(row=1, column=2, padx=4, pady=4, sticky="w")
        ttk.Entry(form, textvariable=self.reorder_var, width=9).grid(row=1, column=3, padx=4, pady=4, sticky="w")

        ttk.Button(form, text="Save / Restock Product", command=self.save_product).grid(
            row=1, column=6, columnspan=2, padx=4, pady=4, sticky="e"
        )

        table_box = ttk.LabelFrame(self.admin_tab, text="Inventory Catalog", padding=10)
        table_box.pack(fill="both", expand=True)

        cols = ("id", "name", "category", "cost", "sell", "stock", "reorder")
        self.admin_tree = ttk.Treeview(table_box, columns=cols, show="headings")
        for col, title, w in [
            ("id", "ID", 50),
            ("name", "Product Name", 200),
            ("category", "Category", 120),
            ("cost", "Cost Price", 90),
            ("sell", "Sell Price", 90),
            ("stock", "Stock Qty", 90),
            ("reorder", "Reorder Lvl", 90),
        ]:
            self.admin_tree.heading(col, text=title)
            self.admin_tree.column(col, width=w, anchor="center" if col not in ("name", "category") else "w")
        self.admin_tree.pack(fill="both", expand=True)

    def save_product(self):
        name = self.name_var.get().strip()
        category = self.cat_var.get().strip() or "General"
        try:
            cost_price = float(self.cost_var.get().strip())
            sell_price = float(self.sell_var.get().strip())
            stock_qty = int(self.stock_var.get().strip())
            reorder_level = int(self.reorder_var.get().strip())
            if not name or cost_price < 0 or sell_price < 0 or stock_qty < 0 or reorder_level < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror(
                "Invalid Input",
                "Enter a product name, non-negative prices, and non-negative integer quantities.",
            )
            return

        with self._get_conn() as conn:
            cur = conn.cursor()
            cur.execute(
                "SELECT product_id, stock_qty FROM products WHERE LOWER(product_name) = LOWER(?)",
                (name,),
            )
            existing = cur.fetchone()
            if existing:
                cur.execute(
                    """
                    UPDATE products
                    SET category = ?, cost_price = ?, sell_price = ?,
                        stock_qty = stock_qty + ?, reorder_level = ?
                    WHERE product_id = ?
                    """,
                    (category, cost_price, sell_price, stock_qty, reorder_level, existing["product_id"]),
                )
            else:
                cur.execute(
                    """
                    INSERT INTO products
                        (product_name, category, cost_price, sell_price, stock_qty, reorder_level)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (name, category, cost_price, sell_price, stock_qty, reorder_level),
                )
            conn.commit()

        self.name_var.set("")
        self.cost_var.set("")
        self.sell_var.set("")
        self.stock_var.set("")
        self.refresh_products()
        self.refresh_overview()
        messagebox.showinfo("Saved", f"'{name}' saved to supermarket.db.")

    def refresh_products(self):
        with self._get_conn() as conn:
            rows = conn.execute(
                """
                SELECT product_id, product_name, category, cost_price, sell_price, stock_qty, reorder_level
                FROM products
                ORDER BY product_id
                """
            ).fetchall()

        for item in self.pos_tree.get_children():
            self.pos_tree.delete(item)
        for r in rows:
            self.pos_tree.insert(
                "",
                "end",
                values=(r["product_id"], r["product_name"], r["category"], f"{r['sell_price']:.2f}", r["stock_qty"]),
            )

        for item in self.admin_tree.get_children():
            self.admin_tree.delete(item)
        for r in rows:
            self.admin_tree.insert(
                "",
                "end",
                values=(
                    r["product_id"],
                    r["product_name"],
                    r["category"],
                    f"{r['cost_price']:.2f}",
                    f"{r['sell_price']:.2f}",
                    r["stock_qty"],
                    r["reorder_level"],
                ),
            )

    def _build_menu_tab(self):
        top = ttk.Frame(self.menu_tab)
        top.pack(fill="x", pady=(0, 10))

        left_menu = ttk.LabelFrame(top, text="Back Office Menu (back_office.py)", padding=10)
        left_menu.pack(side="left", fill="both", expand=True, padx=(0, 6))
        ttk.Label(
            left_menu,
            text=(
                "1. Manage Store Branches (Add / View)\n"
                "2. Manage Suppliers & Inventory (Add / View)\n"
                "3. Process Bill Checkout\n"
                "4. Clear Choice / Reset Menu"
            ),
            justify="left",
        ).pack(anchor="w")

        right_menu = ttk.LabelFrame(top, text="Cashier POS Menu (cashier_terminal.py)", padding=10)
        right_menu.pack(side="right", fill="both", expand=True, padx=(6, 0))
        ttk.Label(
            right_menu,
            text=(
                "1. Process New Checkout\n"
                "2. Register New Customer\n"
                "3. View Recent Order History\n"
                "4. Switch Active Store/Branch\n"
                "5. Clear Cart / Reset POS"
            ),
            justify="left",
        ).pack(anchor="w")

        chooser = ttk.LabelFrame(self.menu_tab, text="Choose Option Loop", padding=10)
        chooser.pack(fill="x", pady=(0, 10))

        ttk.Label(chooser, text="Mode:").pack(side="left")
        self.mode_var = tk.StringVar(value="Back Office")
        mode_combo = ttk.Combobox(
            chooser,
            textvariable=self.mode_var,
            values=["Back Office", "Cashier POS"],
            state="readonly",
            width=16,
        )
        mode_combo.pack(side="left", padx=(6, 14))

        ttk.Label(chooser, text="Enter choice:").pack(side="left")
        self.choice_var = tk.StringVar(value="1")
        choice_entry = ttk.Entry(chooser, textvariable=self.choice_var, width=8)
        choice_entry.pack(side="left", padx=(6, 10))
        choice_entry.bind("<Return>", lambda _e: self.execute_menu_choice())

        ttk.Button(chooser, text="Run Option", command=self.execute_menu_choice).pack(side="left")
        ttk.Button(chooser, text="Clear Output", command=self.clear_output).pack(side="right")

        out_box = ttk.LabelFrame(self.menu_tab, text="Menu Output / Records", padding=10)
        out_box.pack(fill="both", expand=True)

        self.output_text = tk.Text(out_box, height=14, wrap="word", font=("Consolas", 10))
        self.output_text.pack(fill="both", expand=True)

    def log_output(self, text: str):
        self.output_text.insert("end", text + "\n")
        self.output_text.see("end")

    def clear_output(self):
        self.output_text.delete("1.0", "end")

    def _prompt_value(self, title: str, prompt: str) -> str | None:
        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.geometry("360x130")
        dialog.transient(self.root)
        dialog.grab_set()

        ttk.Label(dialog, text=prompt, padding=(12, 12, 12, 4)).pack(anchor="w")
        val_var = tk.StringVar()
        entry = ttk.Entry(dialog, textvariable=val_var, width=40)
        entry.pack(padx=12, fill="x")
        entry.focus_set()

        result : dict[str, str | None] = {'value':None}

        def on_ok(_event=None):
            result["value"] = val_var.get().strip()
            dialog.destroy()

        entry.bind("<Return>", on_ok)
        ttk.Button(dialog, text="Submit", command=on_ok).pack(pady=10)
        self.root.wait_window(dialog)
        return result["value"]

    def execute_menu_choice(self):
        raw = self.choice_var.get().strip()
        try:
            choice = int(raw)
        except ValueError:
            self.log_output("Invalid choice! Please enter a valid number.")
            messagebox.showwarning("Invalid Choice", "Please enter a valid option number.")
            return

        mode = self.mode_var.get()
        if mode == "Back Office":
            self._handle_back_office_choice(choice)
        else:
            self._handle_pos_choice(choice)

    def _handle_back_office_choice(self, choice: int):
        if choice == 1:
            action = self._prompt_value(
                "Store Branch Menu",
                "1 = Add Store Branch, 2 = View Store Branches:",
            )
            if action == "1":
                branch = self._prompt_value("Add Store Branch", "Enter branch name:")
                if not branch:
                    return
                location = self._prompt_value("Add Store Branch", "Enter location:") or ""
                contact = self._prompt_value("Add Store Branch", "Enter contact number:") or ""
                with self._get_conn() as conn:
                    conn.execute(
                        "INSERT INTO stores (branch_name, location, contact_number) VALUES (?, ?, ?)",
                        (branch, location, contact),
                    )
                    conn.commit()
                self.refresh_lookups()
                self.log_output(f"[Store Added] {branch} — {location}")
            elif action == "2":
                with self._get_conn() as conn:
                    rows = conn.execute("SELECT * FROM stores ORDER BY store_id").fetchall()
                self.log_output("--- Store Branches ---")
                for r in rows:
                    self.log_output(f"#{r['store_id']} | {r['branch_name']} | {r['location']} | {r['contact_number']}")
            else:
                self.log_output("Invalid choice. Please enter 1 or 2.")

        elif choice == 2:
            action = self._prompt_value(
                "Suppliers & Inventory Menu",
                "1 = Add Supplier, 2 = View Suppliers, 4 = View Inventory:",
            )
            if action == "1":
                company = self._prompt_value("Add Supplier", "Enter company name:")
                if not company:
                    return
                contact = self._prompt_value("Add Supplier", "Enter contact person:") or ""
                phone = self._prompt_value("Add Supplier", "Enter phone:") or ""
                email = self._prompt_value("Add Supplier", "Enter email:") or ""
                with self._get_conn() as conn:
                    conn.execute(
                        "INSERT INTO suppliers (company_name, contact_person, phone, email) VALUES (?, ?, ?, ?)",
                        (company, contact, phone, email),
                    )
                    conn.commit()
                self.log_output(f"[Supplier Added] {company} ({phone})")
            elif action == "2":
                with self._get_conn() as conn:
                    rows = conn.execute("SELECT * FROM suppliers ORDER BY supplier_id").fetchall()
                self.log_output("--- Suppliers ---")
                for r in rows:
                    self.log_output(f"#{r['supplier_id']} | {r['company_name']} | {r['contact_person']} | {r['phone']}")
            elif action == "4":
                with self._get_conn() as conn:
                    rows = conn.execute("SELECT * FROM products ORDER BY product_id").fetchall()
                self.log_output("--- Inventory ---")
                for r in rows:
                    self.log_output(
                        f"#{r['product_id']} | {r['product_name']} | Stock: {r['stock_qty']} | Sell: {r['sell_price']:.2f}"
                    )
            else:
                self.log_output("Use option 1, 2, or 4 (or use the Back Office tab to add/restock products).")

        elif choice == 3:
            self.notebook.select(self.pos_tab)
            self.log_output("[Billing] Switched to Cashier POS tab for checkout.")

        elif choice == 4:
            self.choice_var.set("1")
            self.log_output("[Menu] Choice reset to 1.")

        else:
            self.log_output("Invalid choice. Please enter a number between 1 and 4.")

    def _handle_pos_choice(self, choice: int):
        if choice == 1:
            self.notebook.select(self.pos_tab)
            self.log_output("[POS] Switched to Cashier POS tab.")

        elif choice == 2:
            name = self._prompt_value("Register New Customer", "Enter customer name:")
            if not name:
                return
            phone = self._prompt_value("Register New Customer", "Enter unique phone number:")
            if not phone:
                return
            try:
                with self._get_conn() as conn:
                    conn.execute(
                        "INSERT INTO customers (name, phone, loyalty_pts) VALUES (?, ?, 0)",
                        (name, phone),
                    )
                    conn.commit()
                self.refresh_lookups()
                self.log_output(f"[Customer Registered] {name} ({phone})")
            except sqlite3.IntegrityError:
                self.log_output(f"[Error] Phone '{phone}' already exists.")

        elif choice == 3:
            with self._get_conn() as conn:
                rows = conn.execute(
                    """
                    SELECT o.order_id, s.branch_name, COALESCE(c.name, 'Walk-in') AS customer_name,
                           o.order_date, o.total_amount
                    FROM orders o
                    JOIN stores s ON o.store_id = s.store_id
                    LEFT JOIN customers c ON o.customer_id = c.customer_id
                    ORDER BY o.order_id DESC
                    LIMIT 10
                    """
                ).fetchall()
            self.log_output("--- Recent Orders ---")
            for r in rows:
                self.log_output(
                    f"Order #{r['order_id']} | {r['branch_name']} | {r['customer_name']} | {r['order_date']} | {r['total_amount']:.2f}"
                )

        elif choice == 4:
            self.notebook.select(self.pos_tab)
            self.store_combo.focus_set()
            self.log_output("[POS] Select active store branch in the Cashier POS tab.")

        elif choice == 5:
            self.clear_cart()
            self.choice_var.set("1")
            self.log_output("[POS] Cart cleared and choice reset.")

        else:
            self.log_output("Invalid choice! Please enter a valid number between 1 and 5.")
    def _build_stats_tab(self):
        self.summary_var = tk.StringVar()
        ttk.Label(
            self.stats_tab,
            textvariable=self.summary_var,
            font=("Segoe UI", 11),
            justify="left",
        ).pack(anchor="nw", pady=(0, 10))

        low_box = ttk.LabelFrame(self.stats_tab, text="Low Stock Alerts (stock_qty <= reorder_level)", padding=10)
        low_box.pack(fill="both", expand=True, pady=(0, 10))

        self.low_tree = ttk.Treeview(
            low_box, columns=("name", "category", "stock", "reorder"), show="headings", height=6
        )
        for col, title in [
            ("name", "Product Name"),
            ("category", "Category"),
            ("stock", "Stock Qty"),
            ("reorder", "Reorder Level"),
        ]:
            self.low_tree.heading(col, text=title)
        self.low_tree.pack(fill="both", expand=True)

        orders_box = ttk.LabelFrame(self.stats_tab, text="Recent Orders", padding=10)
        orders_box.pack(fill="both", expand=True)

        self.orders_tree = ttk.Treeview(
            orders_box, columns=("order_id", "branch", "customer", "date", "total"), show="headings", height=6
        )
        for col, title, w in [
            ("order_id", "Order #", 70),
            ("branch", "Store Branch", 170),
            ("customer", "Customer", 150),
            ("date", "Order Date", 160),
            ("total", "Total Amount", 100),
        ]:
            self.orders_tree.heading(col, text=title)
            self.orders_tree.column(col, width=w, anchor="center" if col in ("order_id", "total") else "w")
        self.orders_tree.pack(fill="both", expand=True)

    def refresh_overview(self):
        with self._get_conn() as conn:
            total_revenue, total_orders = conn.execute(
                "SELECT COALESCE(SUM(total_amount), 0), COUNT(*) FROM orders"
            ).fetchone()

            low_rows = conn.execute(
                """
                SELECT product_name, category, stock_qty, reorder_level
                FROM products
                WHERE stock_qty <= reorder_level
                ORDER BY stock_qty ASC
                """
            ).fetchall()

            recent_orders = conn.execute(
                """
                SELECT o.order_id, s.branch_name, COALESCE(c.name, 'Walk-in') AS customer_name,
                       o.order_date, o.total_amount
                FROM orders o
                JOIN stores s ON o.store_id = s.store_id
                LEFT JOIN customers c ON o.customer_id = c.customer_id
                ORDER BY o.order_id DESC
                LIMIT 15
                """
            ).fetchall()

        self.summary_var.set(
            f"Total Orders: {total_orders}   |   Total Revenue: {total_revenue:.2f}   |   Low-Stock Items: {len(low_rows)}"
        )

        for item in self.low_tree.get_children():
            self.low_tree.delete(item)
        for r in low_rows:
            self.low_tree.insert("", "end", values=(r["product_name"], r["category"], r["stock_qty"], r["reorder_level"]))

        for item in self.orders_tree.get_children():
            self.orders_tree.delete(item)
        for r in recent_orders:
            self.orders_tree.insert(
                "",
                "end",
                values=(r["order_id"], r["branch_name"], r["customer_name"], r["order_date"], f"{r['total_amount']:.2f}"),
            )

    def refresh_all(self):
        self.refresh_lookups()
        self.refresh_products()
        self.refresh_overview()

    def open_register_customer_dialog(self):
        """GUI equivalent of customers.add_customer() from cashier_terminal.py."""
        dialog = tk.Toplevel(self.root)
        dialog.title("Register New Customer")
        dialog.geometry("380x220")
        dialog.transient(self.root)
        dialog.grab_set()

        form = ttk.Frame(dialog, padding=14)
        form.pack(fill="both", expand=True)

        name_var = tk.StringVar()
        phone_var = tk.StringVar()
        pts_var = tk.StringVar(value="0")

        ttk.Label(form, text="Customer Name:").grid(row=0, column=0, sticky="w", pady=6)
        name_entry = ttk.Entry(form, textvariable=name_var, width=28)
        name_entry.grid(row=0, column=1, sticky="ew", pady=6, padx=(8, 0))
        name_entry.focus_set()

        ttk.Label(form, text="Phone Number:").grid(row=1, column=0, sticky="w", pady=6)
        phone_entry = ttk.Entry(form, textvariable=phone_var, width=28)
        phone_entry.grid(row=1, column=1, sticky="ew", pady=6, padx=(8, 0))

        ttk.Label(form, text="Initial Loyalty Pts:").grid(row=2, column=0, sticky="w", pady=6)
        pts_entry = ttk.Entry(form, textvariable=pts_var, width=28)
        pts_entry.grid(row=2, column=1, sticky="ew", pady=6, padx=(8, 0))

        form.columnconfigure(1, weight=1)

        def submit_customer(_event=None):
            name = name_var.get().strip()
            phone = phone_var.get().strip()
            raw_pts = pts_var.get().strip() or "0"

            if not name:
                messagebox.showwarning("Missing Name", "Please enter the customer's name.", parent=dialog)
                return
            if not phone:
                messagebox.showwarning("Missing Phone", "Please enter a unique phone number.", parent=dialog)
                return

            try:
                loyalty_pts = int(raw_pts)
                if loyalty_pts < 0:
                    raise ValueError
            except ValueError:
                messagebox.showerror(
                    "Invalid Loyalty Points",
                    "Loyalty points must be a non-negative whole number.",
                    parent=dialog,
                )
                return

            try:
                with self._get_conn() as conn:
                    conn.execute(
                        """
                        INSERT INTO customers (name, phone, loyalty_pts)
                        VALUES (?, ?, ?)
                        """,
                        (name, phone, loyalty_pts),
                    )
                    conn.commit()
            except sqlite3.IntegrityError:
                messagebox.showerror(
                    "Duplicate Customer",
                    f"A customer with phone number '{phone}' already exists.",
                    parent=dialog,
                )
                return

            self.refresh_lookups()
            new_label = next(
                (lbl for lbl in self.customer_map if lbl.endswith(f"({phone})")),
                None,
            )
            if new_label:
                self.customer_var.set(new_label)

            msg = f"[Customer Registered] {name} | Phone: {phone} | Loyalty Pts: {loyalty_pts}"
            self.log_output(msg)
            messagebox.showinfo("Customer Added", f"Registered '{name}' ({phone}).", parent=dialog)
            dialog.destroy()

        btn_frame = ttk.Frame(form)
        btn_frame.grid(row=3, column=0, columnspan=2, sticky="e", pady=(14, 0))

        ttk.Button(btn_frame, text="Cancel", command=dialog.destroy).pack(side="right", padx=(8, 0))
        ttk.Button(btn_frame, text="Save Customer", command=submit_customer).pack(side="right")

        pts_entry.bind("<Return>", submit_customer)
        self.root.wait_window(dialog)


if __name__ == "__main__":
    root = tk.Tk()
    app = SupermarketGUI(root)
    root.mainloop()