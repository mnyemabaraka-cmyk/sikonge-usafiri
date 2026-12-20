import sqlite3
from fastapi import FastAPI, HTTPException, Header
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

app = FastAPI(title="Sikonge Usafiri")
PIN_ADMIN = "1234"
PIN_DEREVA = "0000"

def anza_db():
    conn = sqlite3.connect("sikonge.db")
    c = conn.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS maombi (id INTEGER PRIMARY KEY AUTOINCREMENT, abiria TEXT, simu TEXT, kutoka TEXT, kwenda TEXT, nauli INTEGER, hali TEXT, dereva TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS njia (id INTEGER PRIMARY KEY AUTOINCREMENT, kutoka TEXT, kwenda TEXT, km REAL, nauli INTEGER)")
    c.execute("SELECT COUNT(*) FROM njia")
    if c.fetchone()[0] == 0:
        c.executemany("INSERT INTO njia (kutoka, kwenda, km, nauli) VALUES (?, ?, ?, ?)", [
            ("Stendi Kuu Sikonge", "Sokoni Sikonge", 1.2, 1000),
            ("Stendi Kuu Sikonge", "Hospitali ya Wilaya", 2.5, 1500),
            ("Stendi Kuu Sikonge", "Halmashauri", 3.0, 2000),
            ("Stendi Kuu Sikonge", "Ipole", 18.0, 5000)
        ])
    conn.commit()
    conn.close()

anza_db()

class Ombi(BaseModel):
    abiria: str
    simu: str
    njia_id: int

class Njia(BaseModel):
    kutoka: str
    kwenda: str
    km: float
    nauli: int

@app.get("/", response_class=HTMLResponse)
def nyumbani():
    return open("home.html", encoding="utf-8").read()

@app.get("/dereva", response_class=HTMLResponse)
def dereva_page():
    return open("dereva.html", encoding="utf-8").read()

@app.get("/admin", response_class=HTMLResponse)
def admin_page():
    return open("admin.html", encoding="utf-8").read()

@app.get("/check-pin/")
def check_pin(role: str = "admin", x_pin: str = Header(default="")):
    if role == "admin" and x_pin != PIN_ADMIN:
        raise HTTPException(401, "PIN si sahihi")
    if role == "dereva" and x_pin != PIN_DEREVA:
        raise HTTPException(401, "PIN si sahihi")
    return {"ok": True}

@app.get("/njia/")
def get_njia():
    conn = sqlite3.connect("sikonge.db"); conn.row_factory = sqlite3.Row; c = conn.cursor()
    c.execute("SELECT * FROM njia ORDER BY id DESC")
    res = [dict(r) for r in c.fetchall()]; conn.close()
    return {"njia": res}

@app.post("/njia/")
def add_njia(n: Njia, x_pin: str = Header(default="")):
    if x_pin != PIN_ADMIN: raise HTTPException(401, "PIN si sahihi")
    conn = sqlite3.connect("sikonge.db"); c = conn.cursor()
    c.execute("INSERT INTO njia (kutoka, kwenda, km, nauli) VALUES (?, ?, ?, ?)", (n.kutoka, n.kwenda, n.km, n.nauli))
    conn.commit(); conn.close()
    return {"ok": True}

@app.delete("/njia/{nid}")
def del_njia(nid: int, x_pin: str = Header(default="")):
    if x_pin != PIN_ADMIN: raise HTTPException(401, "PIN si sahihi")
    conn = sqlite3.connect("sikonge.db"); c = conn.cursor()
    c.execute("DELETE FROM njia WHERE id = ?", (nid,))
    conn.commit(); conn.close()
    return {"ok": True}

@app.post("/request/")
def add_req(o: Ombi):
    conn = sqlite3.connect("sikonge.db"); conn.row_factory = sqlite3.Row; c = conn.cursor()
    c.execute("SELECT * FROM njia WHERE id = ?", (o.njia_id,))
    n = c.fetchone()
    if not n: conn.close(); raise HTTPException(404, "Njia haipo")
    c.execute("INSERT INTO maombi (abiria, simu, kutoka, kwenda, nauli, hali, dereva) VALUES (?, ?, ?, ?, ?, ?, ?)", (o.abiria, o.simu, n["kutoka"], n["kwenda"], n["nauli"], "Inasubiri Dereva", ""))
    oid = c.lastrowid
    conn.commit(); conn.close()
    return {"id": oid, "ujumbe": f"Sikonge Usafiri: Ombi limetumwa! Nauli ni Tsh {n['nauli']:,}"}

@app.get("/ombi/{oid}")
def get_one_req(oid: int):
    conn = sqlite3.connect("sikonge.db"); conn.row_factory = sqlite3.Row; c = conn.cursor()
    c.execute("SELECT * FROM maombi WHERE id = ?", (oid,))
    r = c.fetchone(); conn.close()
    if not r: raise HTTPException(404, "Halijapatikana")
    return dict(r)

@app.get("/maombi/")
def get_req():
    conn = sqlite3.connect("sikonge.db"); conn.row_factory = sqlite3.Row; c = conn.cursor()
    c.execute("SELECT * FROM maombi ORDER BY id DESC")
    res = [dict(r) for r in c.fetchall()]; conn.close()
    return {"maombi": res}

@app.put("/kubali/{oid}")
def acc_req(oid: int, dereva: str, x_pin: str = Header(default="")):
    if x_pin != PIN_DEREVA: raise HTTPException(401, "PIN ya Dereva si sahihi")
    conn = sqlite3.connect("sikonge.db"); c = conn.cursor()
    c.execute("UPDATE maombi SET hali = ?, dereva = ? WHERE id = ?", (f"Imekubaliwa na {dereva}", dereva, oid))
    conn.commit(); conn.close()
    return {"ujumbe": f"Safari imekubaliwa na {dereva}!"}
