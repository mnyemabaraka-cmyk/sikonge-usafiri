import os
import sqlite3
import random
import requests
from fastapi import FastAPI, HTTPException, Header
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

app = FastAPI(title="Sikonge Usafiri")
PIN_ADMIN = "1234"
SIMU_YA_ADMIN = os.getenv("SIMU_YA_ADMIN", "0712000000")

NEXTSMS_USER = os.getenv("NEXTSMS_USER", "")
NEXTSMS_PASS = os.getenv("NEXTSMS_PASS", "")
SENDER_ID = os.getenv("SENDER_ID", "NEXTSMS")

def tuma_sms(namba_ya_simu: str, ujumbe: str):
    simu = namba_ya_simu.strip()
    if simu.startswith("0"):
        simu = "255" + simu[1:]
    elif simu.startswith("+"):
        simu = simu[1:]

    if not NEXTSMS_USER or not NEXTSMS_PASS:
        return False, "Weka NEXTSMS_USER na NEXTSMS_PASS kwenye Render"

    url = "https://messaging-service.co.tz"
    payload = {"from": SENDER_ID, "to": simu, "text": ujumbe}
    try:
        r = requests.post(url, json=payload, auth=(NEXTSMS_USER, NEXTSMS_PASS), timeout=10)
        if r.status_code == 200 or r.status_code == 201:
            return True, "SMS imetumwa!"
        return False, f"Kosa ({r.status_code}): {r.text}"
    except Exception as e:
        return False, str(e)

def anza_db():
    conn = sqlite3.connect("sikonge.db")
    c = conn.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS maombi (id INTEGER PRIMARY KEY AUTOINCREMENT, abiria TEXT, simu TEXT, kutoka TEXT, kwenda TEXT, nauli INTEGER, hali TEXT, dereva TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS madereva (id INTEGER PRIMARY KEY AUTOINCREMENT, jina TEXT, simu TEXT UNIQUE, pikipiki TEXT, pin TEXT, otp TEXT, amethibitishwa INTEGER DEFAULT 1)")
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

class DerevaMpya(BaseModel):
    jina: str
    simu: str
    pikipiki: str
    pin: str

@app.get("/", response_class=HTMLResponse)
def nyumbani():
    return open("home.html", encoding="utf-8").read()

@app.get("/dereva", response_class=HTMLResponse)
def dereva_page():
    return open("dereva.html", encoding="utf-8").read()

@app.get("/admin", response_class=HTMLResponse)
def admin_page():
    return open("admin.html", encoding="utf-8").read()

@app.get("/check-admin/")
def check_admin(x_pin: str = Header(default="")):
    if x_pin != PIN_ADMIN:
        raise HTTPException(401, "PIN ya Admin si sahihi")
    return {"ok": True}

@app.post("/dereva-login/")
def dereva_login(simu: str, x_pin: str = Header(default="")):
    conn = sqlite3.connect("sikonge.db"); conn.row_factory = sqlite3.Row; c = conn.cursor()
    c.execute("SELECT * FROM madereva WHERE simu = ? AND pin = ?", (simu, x_pin))
    d = c.fetchone(); conn.close()
    if not d:
        raise HTTPException(401, "Namba ya simu au PIN si sahihi!")
    return dict(d)

@app.post("/madereva/")
def sajili_dereva(d: DerevaMpya, x_pin: str = Header(default="")):
    if x_pin != PIN_ADMIN:
        raise HTTPException(401, "Huna ruhusa")
    otp_code = str(random.randint(1000, 9999))
    conn = sqlite3.connect("sikonge.db"); c = conn.cursor()
    try:
        c.execute("INSERT INTO madereva (jina, simu, pikipiki, pin, otp, amethibitishwa) VALUES (?, ?, ?, ?, ?, 1)",
                  (d.jina, d.simu, d.pikipiki, d.pin, otp_code))
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        raise HTTPException(400, "Namba hii ya simu tayari imesajiliwa!")
    conn.close()

    ujumbe = f"Sikonge Usafiri: Karibu {d.jina} ({d.pikipiki})! Umesajiliwa kupokea safari za bodaboda. PIN yako ni {d.pin}."
    ok, msg = tuma_sms(d.simu, ujumbe)
    hali = "SMS imetumwa!" if ok else f"Amesajiliwa, ila SMS haijaenda: {msg}"
    return {"ujumbe": f"Dereva {d.jina} amesajiliwa! {hali}"}

@app.get("/madereva/")
def orodha_madereva(x_pin: str = Header(default="")):
    if x_pin != PIN_ADMIN:
        raise HTTPException(401, "Huna ruhusa")
    conn = sqlite3.connect("sikonge.db"); conn.row_factory = sqlite3.Row; c = conn.cursor()
    c.execute("SELECT * FROM madereva ORDER BY id DESC")
    res = [dict(r) for r in c.fetchall()]; conn.close()
    return {"madereva": res}

@app.delete("/madereva/{did}")
def futa_dereva(did: int, x_pin: str = Header(default="")):
    if x_pin != PIN_ADMIN:
        raise HTTPException(401, "Huna ruhusa")
    conn = sqlite3.connect("sikonge.db"); c = conn.cursor()
    c.execute("DELETE FROM madereva WHERE id = ?", (did,))
    conn.commit(); conn.close()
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
    if x_pin != PIN_ADMIN:
        raise HTTPException(401, "PIN ya Admin si sahihi")
    conn = sqlite3.connect("sikonge.db"); conn.row_factory = sqlite3.Row; c = conn.cursor()
    c.execute("UPDATE maombi SET nauli = ?, hali = ? WHERE id = ?", (b.nauli, "Bei Imetumwa (Inasubiri Abiria Akubali)", oid))
    c.execute("SELECT * FROM maombi WHERE id = ?", (oid,))
    m = c.fetchone()
    conn.commit(); conn.close()
    if m:
        tuma_sms(m["simu"], f"Sikonge Usafiri: Nauli ya {m['kutoka']} kwenda {m['kwenda']} ni Tsh {b.nauli:,}. Thibitisha kwenye simu yako.")
    return {"ujumbe": f"Bei ya Tsh {b.nauli:,} imetumwa kwa abiria!"}

@app.put("/abiria-kubali/{oid}")
def passenger_accept(oid: int):
    conn = sqlite3.connect("sikonge.db"); conn.row_factory = sqlite3.Row; c = conn.cursor()
    c.execute("UPDATE maombi SET hali = ? WHERE id = ?", ("Inasubiri Dereva", oid))
    c.execute("SELECT * FROM maombi WHERE id = ?", (oid,))
    m = c.fetchone()
    c.execute("SELECT * FROM madereva")
    madereva = c.fetchall()
    conn.commit(); conn.close()

    if m:
        ujumbe_drv = f"SAFARI #{oid}: {m['kutoka']} kwenda {m['kwenda']}. Nauli: Tsh {m['nauli']:,}. Abiria: {m['abiria']} ({m['simu']}). Piga {SIMU_YA_ADMIN} kuchukua!"
        for drv in madereva:
            tuma_sms(drv["simu"], ujumbe_drv)
    return {"ujumbe": "Umekubali nauli! Madereva wametumiwa SMS ya safari yako."}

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
    if not r:
        raise HTTPException(404, "Halijapatikana")
    return dict(r)

@app.get("/maombi/")
def get_req():
    conn = sqlite3.connect("sikonge.db"); conn.row_factory = sqlite3.Row; c = conn.cursor()
    c.execute("SELECT * FROM maombi ORDER BY id DESC")
    res = [dict(r) for r in c.fetchall()]; conn.close()
    return {"maombi": res}

@app.put("/kubali/{oid}")
def acc_req(oid: int, simu: str, x_pin: str = Header(default="")):
    conn = sqlite3.connect("sikonge.db"); conn.row_factory = sqlite3.Row; c = conn.cursor()
    if x_pin == PIN_ADMIN:
        c.execute("SELECT * FROM madereva WHERE simu = ?", (simu,))
    else:
        c.execute("SELECT * FROM madereva WHERE simu = ? AND pin = ?", (simu, x_pin))
    d = c.fetchone()
    c.execute("SELECT * FROM maombi WHERE id = ?", (oid,))
    m = c.fetchone()
    if not d or not m:
        conn.close()
        raise HTTPException(401, "Dereva au ombi halijapatikana!")
    taarifa_dereva = f"{d['jina']} ({d['pikipiki']} - {d['simu']})"
    c.execute("UPDATE maombi SET hali = ?, dereva = ? WHERE id = ?", (f"Imekubaliwa na {taarifa_dereva}", taarifa_dereva, oid))
    conn.commit(); conn.close()

    tuma_sms(m["simu"], f"Sikonge Usafiri: Dereva {d['jina']} ({d['pikipiki']}) amekubali safari yako! Piga: {d['simu']}")
    tuma_sms(d["simu"], f"Sikonge Usafiri: Umepewa safari #{oid}. Mfuate {m['abiria']} ({m['simu']}) pale {m['kutoka']} kwenda {m['kwenda']}. Nauli Tsh {m['nauli']:,}.")
    return {"ujumbe": f"Safari imekabidhiwa kwa {d['jina']} na SMS imetumwa kwao!"}
