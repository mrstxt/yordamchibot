import sqlite3
from datetime import datetime

class Database:
    def __init__(self, db_name="bot_data.db"):
        self.conn = sqlite3.connect(db_name, check_same_thread=False, timeout=30)
        self.create_tables()

    def create_tables(self):
        cursor = self.conn.cursor()
        # Sozlamalar: parol, karta, jamg'arma foizi
        cursor.execute('''CREATE TABLE IF NOT EXISTS settings (
            id INTEGER PRIMARY KEY DEFAULT 1,
            password TEXT DEFAULT 'admin',
            card_number TEXT DEFAULT '',
            savings_percent INTEGER DEFAULT 10
        )''')
        
        # Buyurtmalar: barcha statuslar va summalar
        cursor.execute('''CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id INTEGER,
            client_name TEXT,
            client_username TEXT,
            source_group TEXT,
            original_text TEXT,
            status TEXT, 
            amount REAL DEFAULT 0,
            savings_amount REAL DEFAULT 0,
            created_at TIMESTAMP
        )''')
        
        # Kalit so'zlar va Maqsadlar
        cursor.execute('''CREATE TABLE IF NOT EXISTS keywords (word TEXT PRIMARY KEY)''')
        cursor.execute('''CREATE TABLE IF NOT EXISTS goals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            target_amount REAL,
            current_amount REAL DEFAULT 0
        )''')
        
        cursor.execute("SELECT count(*) FROM settings")
        if cursor.fetchone()[0] == 0:
            cursor.execute("INSERT INTO settings (id) VALUES (1)")
        self.conn.commit()

    # --- Metodlar ---
    def add_order(self, cid, name, user, grp, txt):
        cursor = self.conn.cursor()
        cursor.execute("INSERT INTO orders (client_id, client_name, client_username, source_group, original_text, status, created_at) VALUES (?,?,?,?,?,'lid',?)", (cid, name, user, grp, txt, datetime.now()))
        self.conn.commit()
        return cursor.lastrowid

    def update_order_status(self, oid, status, amt=0, sav=0):
        cursor = self.conn.cursor()
        cursor.execute("UPDATE orders SET status=?, amount=?, savings_amount=? WHERE id=?", (status, amt, sav, oid))
        self.conn.commit()

    def get_order(self, oid):
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM orders WHERE id=?", (oid,))
        return cursor.fetchone()

    def has_confirmed_order(self, cid):
        cursor = self.conn.cursor()
        cursor.execute("SELECT id FROM orders WHERE client_id=? AND status='confirmed'", (cid,))
        return cursor.fetchone() is not None

    def get_keywords(self):
        cursor = self.conn.cursor()
        cursor.execute("SELECT word FROM keywords")
        return [r[0] for r in cursor.fetchall()]

    def add_keyword(self, w):
        cursor = self.conn.cursor().execute("INSERT OR IGNORE INTO keywords VALUES (?)", (w.lower(),))
        self.conn.commit()

    def del_keyword(self, w):
        cursor = self.conn.cursor().execute("DELETE FROM keywords WHERE word=?", (w.lower(),))
        self.conn.commit()

    def get_settings(self):
        return self.conn.cursor().execute("SELECT * FROM settings").fetchone()

    def update_settings(self, card=None, perc=None, pw=None):
        cursor = self.conn.cursor()
        if card is not None: 
            cursor.execute("UPDATE settings SET card_number=? WHERE id=1", (card,))
        if perc is not None: 
            cursor.execute("UPDATE settings SET savings_percent=? WHERE id=1", (perc,))
        if pw is not None: 
            cursor.execute("UPDATE settings SET password=? WHERE id=1", (pw,))
        self.conn.commit()

    def add_goal(self, n, t):
        self.conn.cursor().execute("INSERT INTO goals (name, target_amount) VALUES (?,?)", (n,t))
        self.conn.commit()

    def get_goals(self):
        return self.conn.cursor().execute("SELECT * FROM goals").fetchall()

    def update_goal_progress(self, amt):
        self.conn.cursor().execute("UPDATE goals SET current_amount = current_amount + ? WHERE current_amount < target_amount LIMIT 1", (amt,))
        self.conn.commit()

    def get_stats(self):
        return self.conn.cursor().execute("SELECT SUM(amount), SUM(savings_amount), COUNT(*) FROM orders WHERE status='completed'").fetchone()

    def get_active_orders(self, status):
        return self.conn.cursor().execute("SELECT * FROM orders WHERE status=?", (status,)).fetchall()
