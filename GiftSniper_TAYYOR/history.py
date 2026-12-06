import sqlite3
from config import DATA

class History:
    def __init__(self):
        self.db = sqlite3.connect(DATA / 'history.db')
        self.db.execute('CREATE TABLE IF NOT EXISTS purchases (id TEXT PRIMARY KEY, gift TEXT, price INTEGER, status TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP)')
        self.db.commit()
    def seen(self, gid):
        return self.db.execute('SELECT 1 FROM purchases WHERE id=?',(str(gid),)).fetchone() is not None
    def reserve(self,g):
        self.db.execute('INSERT INTO purchases(id,gift,price,status) VALUES(?,?,?,?)',(str(g.id),g.slug,g.price,'pending')); self.db.commit()
    def mark(self,g,status):
        self.db.execute('UPDATE purchases SET status=? WHERE id=?',(status,str(g.id))); self.db.commit()
    def uncertain(self):
        return self.db.execute("SELECT COUNT(*) FROM purchases WHERE status IN ('pending','unknown')").fetchone()[0]
    def recent(self):
        return self.db.execute('SELECT gift,price,status,created FROM purchases ORDER BY rowid DESC LIMIT 10').fetchall()
