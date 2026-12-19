import sqlite3


class Database:
    def __init__(self, db_path: str = "pizza.db"):
        self.db_path = db_path

    def _get_conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def init_db(self):
        conn = self._get_conn()
        try:
            with conn:
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS clients (
                        user_id INTEGER PRIMARY KEY,
                        username TEXT,
                        full_name TEXT NOT NULL,
                        phone TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS menu (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        category TEXT NOT NULL,
                        name TEXT NOT NULL,
                        description TEXT NOT NULL,
                        price INTEGER NOT NULL,
                        is_available INTEGER DEFAULT 1
                    );
                """)
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS orders (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        client_id INTEGER NOT NULL REFERENCES clients(user_id),
                        customer_name TEXT NOT NULL,
                        phone TEXT NOT NULL,
                        address TEXT NOT NULL,
                        payment_method TEXT NOT NULL,
                        discount INTEGER DEFAULT 0,
                        total_price INTEGER NOT NULL,
                        status TEXT DEFAULT 'Новый',
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS order_items (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
                        menu_id INTEGER NOT NULL REFERENCES menu(id),
                        quantity INTEGER NOT NULL,
                        price_at_order INTEGER NOT NULL
                    );
                """)
        finally:
            conn.close()

        self.seed_menu()

    def seed_menu(self):
        conn = self._get_conn()
        try:
            count = conn.execute("SELECT COUNT(*) FROM menu;").fetchone()[0]
            if count > 0:
                return

            items = [
                ("Пиццы", "Фирменная Pollos Классик", "Нежное куриное филе в специях, моцарелла, сладкий перец, красный лук и соус барбекю", 69000),
                ("Пиццы", "Нью-Мексико Острая", "Курица на гриле, пепперони, перец халапеньо, томаты, моцарелла и острый соус", 74000),
                ("Пиццы", "Альбукерке Четыре сыра", "Моцарелла, чеддер, пармезан и сливочный сыр на тонком тесте", 76000),
                ("Пиццы", "Пепперони Классик", "Классическая пицца с томатным соусом, моцареллой и пепперони", 65000),
                ("Пиццы", "Ранчо с курицей и грибами", "Запечённое филе цыплёнка, свежие шампиньоны, соус ранч и моцарелла", 70000),
                ("Закуски", "Крылышки Pollos (6 шт.)", "Хрустящие куриные крылышки по оригинальному рецепту в золотистой панировке", 42000),
                ("Закуски", "Стрипсы по-юго-западному", "Куриное филе в хрустящей корочке с фирменным чесночным соусом", 38000),
                ("Закуски", "Картофель фри со специями", "Хрустящий картофель со смесью пряных специй", 22000),
                ("Напитки", "Холодный чай с лимоном 0.5 л", "Освежающий чёрный чай с лимоном и льдом", 16000),
                ("Напитки", "Мятный лимонад 0.5 л", "Домашний лимонад со свежей мятой и лаймом", 19000),
                ("Напитки", "Кола 1 л", "Охлаждённый газированный напиток", 15000),
            ]
            with conn:
                conn.executemany(
                    "INSERT INTO menu (category, name, description, price) VALUES (?, ?, ?, ?);",
                    items,
                )
        finally:
            conn.close()

    def save_client(self, user_id: int, username: str | None, full_name: str):
        conn = self._get_conn()
        try:
            with conn:
                conn.execute("""
                    INSERT INTO clients (user_id, username, full_name)
                    VALUES (?, ?, ?)
                    ON CONFLICT(user_id) DO UPDATE SET
                        username = excluded.username,
                        full_name = excluded.full_name;
                """, (user_id, username, full_name))
        finally:
            conn.close()

    def update_client_phone(self, user_id: int, phone: str):
        conn = self._get_conn()
        try:
            with conn:
                conn.execute("UPDATE clients SET phone = ? WHERE user_id = ?;", (phone, user_id))
        finally:
            conn.close()

    def get_categories(self) -> list[str]:
        conn = self._get_conn()
        try:
            rows = conn.execute("SELECT DISTINCT category FROM menu WHERE is_available = 1;").fetchall()
            return [r["category"] for r in rows]
        finally:
            conn.close()

    def get_menu_by_category(self, category: str) -> list[dict]:
        conn = self._get_conn()
        try:
            rows = conn.execute(
                "SELECT * FROM menu WHERE category = ? AND is_available = 1 ORDER BY id;",
                (category,),
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def get_all_menu(self) -> list[dict]:
        conn = self._get_conn()
        try:
            rows = conn.execute("SELECT * FROM menu ORDER BY category, id;").fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def get_item_by_id(self, item_id: int) -> dict | None:
        conn = self._get_conn()
        try:
            row = conn.execute("SELECT * FROM menu WHERE id = ?;", (item_id,)).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def add_menu_item(self, category: str, name: str, description: str, price: int) -> int:
        conn = self._get_conn()
        try:
            with conn:
                cur = conn.execute(
                    "INSERT INTO menu (category, name, description, price) VALUES (?, ?, ?, ?);",
                    (category, name, description, price),
                )
                return cur.lastrowid
        finally:
            conn.close()

    def toggle_item(self, item_id: int) -> bool | None:
        conn = self._get_conn()
        try:
            row = conn.execute("SELECT is_available FROM menu WHERE id = ?;", (item_id,)).fetchone()
            if not row:
                return None
            new_val = 0 if row["is_available"] else 1
            with conn:
                conn.execute("UPDATE menu SET is_available = ? WHERE id = ?;", (new_val, item_id))
            return bool(new_val)
        finally:
            conn.close()

    def create_order(
        self,
        client_id: int,
        customer_name: str,
        phone: str,
        address: str,
        payment_method: str,
        cart: dict[int, int],
        discount_percent: int = 0,
    ) -> tuple[int, int]:
        conn = self._get_conn()
        try:
            subtotal = 0
            items_to_save = []

            for menu_id, qty in cart.items():
                row = conn.execute("SELECT price FROM menu WHERE id = ?;", (menu_id,)).fetchone()
                if row and qty > 0:
                    price = row["price"]
                    subtotal += price * qty
                    items_to_save.append((menu_id, qty, price))

            if not items_to_save:
                raise ValueError("Корзина пуста")

            discount_amount = int(subtotal * discount_percent / 100)
            total_price = subtotal - discount_amount

            with conn:
                cur = conn.execute("""
                    INSERT INTO orders (client_id, customer_name, phone, address, payment_method, discount, total_price)
                    VALUES (?, ?, ?, ?, ?, ?, ?);
                """, (client_id, customer_name, phone, address, payment_method, discount_percent, total_price))
                order_id = cur.lastrowid

                conn.executemany("""
                    INSERT INTO order_items (order_id, menu_id, quantity, price_at_order)
                    VALUES (?, ?, ?, ?);
                """, [(order_id, m_id, qty, price) for m_id, qty, price in items_to_save])

            return order_id, total_price
        finally:
            conn.close()

    def get_client_orders(self, client_id: int, limit: int = 5) -> list[dict]:
        conn = self._get_conn()
        try:
            rows = conn.execute("""
                SELECT id, total_price, status, address, created_at
                FROM orders
                WHERE client_id = ?
                ORDER BY id DESC LIMIT ?;
            """, (client_id, limit)).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def get_recent_orders(self, limit: int = 10) -> list[dict]:
        conn = self._get_conn()
        try:
            rows = conn.execute("""
                SELECT * FROM orders ORDER BY id DESC LIMIT ?;
            """, (limit,)).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def get_order_by_id(self, order_id: int) -> dict | None:
        conn = self._get_conn()
        try:
            row = conn.execute("SELECT * FROM orders WHERE id = ?;", (order_id,)).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def get_order_items(self, order_id: int) -> list[dict]:
        conn = self._get_conn()
        try:
            rows = conn.execute("""
                SELECT m.name, oi.quantity, oi.price_at_order
                FROM order_items oi
                JOIN menu m ON m.id = oi.menu_id
                WHERE oi.order_id = ?;
            """, (order_id,)).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def update_order_status(self, order_id: int, new_status: str) -> int | None:
        conn = self._get_conn()
        try:
            row = conn.execute("SELECT client_id FROM orders WHERE id = ?;", (order_id,)).fetchone()
            if not row:
                return None
            with conn:
                conn.execute("UPDATE orders SET status = ? WHERE id = ?;", (new_status, order_id))
            return row["client_id"]
        finally:
            conn.close()

    def get_stats(self) -> dict:
        conn = self._get_conn()
        try:
            summary = conn.execute("""
                SELECT
                    COUNT(*) AS total_orders,
                    COALESCE(SUM(total_price), 0) AS total_revenue,
                    COALESCE(ROUND(AVG(total_price)), 0) AS avg_check
                FROM orders
                WHERE status != 'Отменён';
            """).fetchone()

            clients_count = conn.execute("SELECT COUNT(*) FROM clients;").fetchone()[0]

            top = conn.execute("""
                SELECT m.name, SUM(oi.quantity) AS sold
                FROM order_items oi
                JOIN menu m ON m.id = oi.menu_id
                JOIN orders o ON o.id = oi.order_id
                WHERE o.status != 'Отменён'
                GROUP BY m.id
                ORDER BY sold DESC LIMIT 1;
            """).fetchone()

            return {
                "clients_count": clients_count,
                "total_orders": summary["total_orders"],
                "total_revenue": int(summary["total_revenue"]),
                "avg_check": int(summary["avg_check"]),
                "top_item": f"{top['name']} ({top['sold']} шт.)" if top else "Пока нет продаж",
            }
        finally:
            conn.close()