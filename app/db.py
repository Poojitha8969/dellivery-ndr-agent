import sqlite3, json, threading, os
from datetime import datetime, timezone
DB_PATH=os.getenv("DB_PATH","dellivery.db")
_lock=threading.Lock()
def connect():
    c=sqlite3.connect(DB_PATH,check_same_thread=False); c.row_factory=sqlite3.Row
    return c
def init_db():
    with connect() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS conversations(id TEXT PRIMARY KEY, awb TEXT UNIQUE, ndr TEXT, brand TEXT, language TEXT, reason TEXT, status TEXT, outcome TEXT, customer TEXT, address TEXT, created TEXT, updated TEXT, opted_out INTEGER DEFAULT 0, takeover INTEGER DEFAULT 0, reminder_sent INTEGER DEFAULT 0, pending_action TEXT);
        CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY AUTOINCREMENT, conversation_id TEXT, sender TEXT, text TEXT, created TEXT);
        CREATE TABLE IF NOT EXISTS timeline(id INTEGER PRIMARY KEY AUTOINCREMENT, awb TEXT, event TEXT, detail TEXT, created TEXT);
        CREATE TABLE IF NOT EXISTS writes(idempotency_key TEXT PRIMARY KEY, awb TEXT, action TEXT, payload TEXT, status TEXT, response TEXT);
        """)
def now(): return datetime.now(timezone.utc).isoformat()
def timeline(awb,event,detail=""):
    with connect() as c: c.execute("INSERT INTO timeline(awb,event,detail,created) VALUES(?,?,?,?)",(awb,event,detail,now()))
def add_message(cid,sender,text):
    with connect() as c: c.execute("INSERT INTO messages(conversation_id,sender,text,created) VALUES(?,?,?,?)",(cid,sender,text,now()))
def get_messages(cid):
    with connect() as c: return [dict(x) for x in c.execute("SELECT * FROM messages WHERE conversation_id=? ORDER BY id",(cid,))]
