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
    conn.commit()
    conn.close()

anza_db()

class Ombi(BaseModel):
    abiria: str
    simu: str
    kutoka: str
    kwenda: str

class BeiYaAdmin(BaseModel):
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
        raise HTTPException(401, "PIN ya Admin si sahihi")
    if role == "dereva" and x_pin != PIN_DEREVA:
        raise HTTPException(401, "PIN ya Dereva si sahihi")
    return {"ok": True}

@app.post("/request/")
def add_req(o: Ombi):
    conn = sqlite3.connect("sikonge.db"); c = conn.cursor()
    c.execute("INSERT INTO maombi (abiria, simu, kutoka, kwenda, nauli, hali, dereva) VALUES (?, ?, ?, ?, ?, ?, ?)",
              (o.abiria, o.simu, o.kutoka, o.kwenda, 0, "Inasubiri Bei ya Admin", ""))
    oid = c.lastrowid
    conn.commit(); conn.close()
    return {"id": oid, "ujumbe": "Ombi lako limetumwa! Subiri kidogo tunakutumia nauli..."}

@app.put("/weka-bei/{oid}")
def set_price(oid: int, b: BeiYaAdmin, x_pin: str = Header(default="")):
    if x_pin != PIN_ADMIN: raise HTTPException(401, "PIN ya Admin si sahihi")
    conn = sqlite3.connect("sikonge.db"); c = conn.cursor()
    c.execute("UPDATE maombi SET nauli = ?, hali = ? WHERE id = ?", (b.nauli, "Bei Imetumwa (Inasubiri Abiria Akubali)", oid))
    conn.commit(); conn.close()
    return {"ujumbe": f"Bei ya Tsh {b.nauli:,} imetumwa kwa abiria!"}

@app.put("/abiria-kubali/{oid}")
def passenger_accept(oid: int):
    conn = sqlite3.connect("sikonge.db"); c = conn.cursor()
    c.execute("UPDATE maombi SET hali = ? WHERE id = ?", ("Inasubiri Dereva", oid))
    conn.commit(); conn.close()
    return {"ujumbe": "Umekubali nauli! Tunatafuta dereva wa karibu..."}

@app.put("/abiria-kataa/{oid}")
def passenger_reject(oid: int):
    conn = sqlite3.connect("sikonge.db"); c = conn.cursor()
    c.execute("UPDATE maombi SET hali = ? WHERE id = ?", ("Abiria Amekataa Bei", oid))
    conn.commit(); conn.close()
    return {"ujumbe": "Ombi limeghairiwa."}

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
    c.execute("UPDATE maombi SET hali = ?, dereva = ? WHERE id = ?", (f"Imekubaliwa na Dereva {dereva}", dereva, oid))
    conn.commit(); conn.close()
    return {"ujumbe": f"Safari imekubaliwa na {dereva}!"}
