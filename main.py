import os
import random
import psycopg2
from psycopg2.extras import RealDictCursor
import time
from fastapi import FastAPI, HTTPException, Header, Request

MAJARIBIO_PIN = {}

def kagua_lockout(ip: str):
    rekodi = MAJARIBIO_PIN.get(ip)
    if rekodi and rekodi["idadi"] >= 5:
        baki = int(300 - (time.time() - rekodi["muda"]))
        if baki > 0:
            raise HTTPException(429, f"Umekosea PIN mara nyingi! Subiri sekunde {baki} ujaribu tena.")
        else:
            MAJARIBIO_PIN.pop(ip, None)

def rekodi_kosa(ip: str):
    rekodi = MAJARIBIO_PIN.get(ip, {"idadi": 0, "muda": time.time()})
    rekodi["idadi"] += 1
    rekodi["muda"] = time.time()
    MAJARIBIO_PIN[ip] = rekodi

def safisha_kosa(ip: str):
    MAJARIBIO_PIN.pop(ip, None)

from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from pydantic import BaseModel

app = FastAPI(title="Sikonge Usafiri")
import requests

NEXTSMS_TOKEN = os.getenv("NEXTSMS_TOKEN", "").strip()
NEXTSMS_SENDER = os.getenv("NEXTSMS_SENDER", "NEXTSMS").strip()

def tuma_sms_nextsms(simu: str, ujumbe: str):
    if not NEXTSMS_TOKEN:
        return "Haijaunganishwa (Weka NEXTSMS_TOKEN kwenye Render)"
    namba = simu.strip().replace(" ", "").replace("+", "")
    if namba.startswith("0"):
        namba = "255" + namba[1:]
    kanal = os.getenv("NEXTSMS_CHANNEL", "sms").strip()
    url_v2 = "https://" + "messaging-service.co.tz" + f"/api/{kanal}/v2/text/single"
    try:
        r = requests.post(
            url_v2,
            headers={
                "Authorization": f"Bearer {NEXTSMS_TOKEN}",
                "Content-Type": "application/json",
                "Accept": "application/json"
            },
            json={
                "from": NEXTSMS_SENDER,
                "to": namba,
                "text": ujumbe
            },
            timeout=10
        )
        data = r.json()
        if r.status_code in (200, 201) and "messages" in data:
            st = data["messages"][0].get("status", {})
            gname = st.get("groupName", "")
            sname = st.get("name", "")
            sdesc = st.get("description", "")
            if gname == "REJECTED":
                return f"Imekataliwa na NextSMS: {sname} ({sdesc})"
            return f"SMS Imetumwa! ({sname})"
        return f"NextSMS ({r.status_code}): {r.text}"
    except Exception as e:
        return f"Kosa la Mtandao SMS: {str(e)}"

PIN_ADMIN = os.getenv("PIN_ADMIN", "1234")
PIN_REDIO = os.getenv("PIN_REDIO", "radio2026")
APP_VERSION = os.getenv("APP_VERSION", "1.1")

@app.exception_handler(Exception)
async def onyesha_kosa(request, exc):
    return JSONResponse(status_code=500, content={"detail": f"Kosa la Database: {str(exc)}"})

def pata_url():
    url = os.getenv("DATABASE_URL", "").strip()
    if url.startswith("psql "):
        url = url[5:].strip()
    url = url.strip("'\"")
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql://", 1)
    if url and "sslmode=" not in url:
        sep = "&" if "?" in url else "?"
        url += f"{sep}sslmode=require"
    return url

def pata_conn():
    url = pata_url()
    if not url:
        raise HTTPException(500, "DATABASE_URL haijawekwa kwenye Render!")
    conn = psycopg2.connect(url, cursor_factory=RealDictCursor)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS maombi (
            id SERIAL PRIMARY KEY,
            abiria TEXT,
            simu TEXT,
            kutoka TEXT,
            kwenda TEXT,
            nauli INTEGER,
            hali TEXT,
            dereva TEXT,
            malipo_info TEXT DEFAULT '',
            gps_kutoka TEXT DEFAULT ''
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS madereva (
            id SERIAL PRIMARY KEY,
            jina TEXT,
            simu TEXT UNIQUE,
            pikipiki TEXT,
            pin TEXT,
            otp TEXT DEFAULT '',
            amethibitishwa INTEGER DEFAULT 0
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS maoni (
            id SERIAL PRIMARY KEY,
            jina TEXT,
            ujumbe TEXT,
            aina_media TEXT DEFAULT '',
            data_media TEXT DEFAULT '',
            muda TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    c.execute("ALTER TABLE madereva ADD COLUMN IF NOT EXISTS otp TEXT DEFAULT ''")
    c.execute("ALTER TABLE madereva ADD COLUMN IF NOT EXISTS amethibitishwa INTEGER DEFAULT 0")
    c.execute("ALTER TABLE maombi ADD COLUMN IF NOT EXISTS malipo_info TEXT DEFAULT ''")
    c.execute("ALTER TABLE maombi ADD COLUMN IF NOT EXISTS gps_kutoka TEXT DEFAULT ''")
    c.execute("ALTER TABLE chat_madereva ADD COLUMN IF NOT EXISTS simu TEXT DEFAULT ''")
    c.execute("""
        CREATE TABLE IF NOT EXISTS chat_madereva (
            id SERIAL PRIMARY KEY,
            jina TEXT,
            simu TEXT DEFAULT '',
            pikipiki TEXT,
            ujumbe TEXT,
            muda TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    c.close()
    return conn

class Ombi(BaseModel):
    abiria: str
    simu: str
    kutoka: str
    kwenda: str
    gps_kutoka: str = ""

class BeiYaAdmin(BaseModel):
    nauli: int

class DerevaMpya(BaseModel):
    jina: str
    simu: str
    pikipiki: str
    pin: str

class MaoniMpya(BaseModel):
    jina: str
    ujumbe: str
    aina_media: str = ""
    data_media: str = ""

class MalipoAbiria(BaseModel):
    njia: str
    muamala: str
@app.get("/", response_class=HTMLResponse)
def nyumbani():
    return open("home.html", encoding="utf-8").read()

@app.get("/dereva", response_class=HTMLResponse)
def dereva_page():
    return open("dereva.html", encoding="utf-8").read()

@app.get("/redio", response_class=HTMLResponse)
def redio_page():
    return open("redio.html", encoding="utf-8").read()

@app.get("/check-redio/")
def check_redio(x_pin: str = Header(default="")):
    if x_pin != PIN_REDIO and x_pin != PIN_ADMIN:
        raise HTTPException(401, "PIN ya Sikonge Radio FM si sahihi!")
    return {"ok": True}

@app.get("/admin", response_class=HTMLResponse)
def admin_page():
    return open("admin.html", encoding="utf-8").read()

@app.get("/leaflet.css")
def get_lcss():
    return FileResponse("leaflet.css", media_type="text/css")

@app.get("/leaflet.js")
def get_ljs():
    return FileResponse("leaflet.js", media_type="application/javascript")

@app.get("/manifest.json")
def get_manifest():
    if os.path.exists("manifest.json"):
        return FileResponse("manifest.json", media_type="application/manifest+json")
    return {"name": "Sikonge Usafiri"}

@app.get("/sw.js")
def get_sw():
    if os.path.exists("sw.js"):
        return FileResponse("sw.js", media_type="application/javascript")
    return HTMLResponse("", media_type="application/javascript")

@app.get("/radio-logo.png")
def get_rlogo():
    if os.path.exists("radio-logo.png"):
        return FileResponse("radio-logo.png", media_type="image/png")
    raise HTTPException(404, "Logo haipo")

@app.get("/icon.png")
def get_icon():
    if os.path.exists("icon.png"):
        return FileResponse("icon.png", media_type="image/png")
    raise HTTPException(404, "Icon haipo")

class MesejiDereva(BaseModel):
    simu: str
    ujumbe: str

@app.get("/kijiwe-madereva/")
def pata_kijiwe(simu: str, x_pin: str = Header(default="")):
    conn = pata_conn(); c = conn.cursor()
    c.execute("SELECT * FROM madereva WHERE simu = %s AND pin = %s AND amethibitishwa = 1", (simu, x_pin))
    if not c.fetchone():
        c.close(); conn.close()
        raise HTTPException(401, "Huna ruhusa")
    c.execute("SELECT jina, simu, pikipiki FROM madereva WHERE amethibitishwa = 1 ORDER BY jina ASC")
    wenzake = [dict(r) for r in c.fetchall()]
    c.execute("SELECT * FROM chat_madereva ORDER BY id DESC LIMIT 40")
    meseji = [dict(r) for r in c.fetchall()]
    meseji.reverse()
    c.close(); conn.close()
    return {"madereva": wenzake, "meseji": meseji}

@app.post("/kijiwe-meseji/")
def tuma_kijiwe(m: MesejiDereva, x_pin: str = Header(default="")):
    if not m.ujumbe.strip():
        raise HTTPException(400, "Andika ujumbe kwanza!")
    conn = pata_conn(); c = conn.cursor()
    c.execute("SELECT * FROM madereva WHERE simu = %s AND pin = %s AND amethibitishwa = 1", (m.simu, x_pin))
    d = c.fetchone()
    if not d:
        c.close(); conn.close()
        raise HTTPException(401, "Huna ruhusa")
    c.execute("INSERT INTO chat_madereva (jina, simu, pikipiki, ujumbe) VALUES (%s, %s, %s, %s)",
              (d["jina"], d["simu"], d["pikipiki"], m.ujumbe.strip()))
    conn.commit(); c.close(); conn.close()
    return {"ok": True}

@app.get("/app-version/")
def get_version():
    return {"version": APP_VERSION}

@app.get("/check-admin/")
def check_admin(request: Request, x_pin: str = Header(default="")):
    ip = request.client.host if request.client else "unknown"
    kagua_lockout(ip)
    if x_pin != PIN_ADMIN:
        rekodi_kosa(ip)
        raise HTTPException(401, "PIN ya Admin si sahihi")
    safisha_kosa(ip)
    return {"ok": True}

@app.post("/maoni/")
def tuma_maoni(m: MaoniMpya):
    if len(m.data_media) > 6000000:
        raise HTTPException(400, "Faili ni kubwa mno! Weka faili chini ya 4MB.")
    conn = pata_conn(); c = conn.cursor()
    c.execute("INSERT INTO maoni (jina, ujumbe, aina_media, data_media) VALUES (%s, %s, %s, %s)",
              (m.jina.strip(), m.ujumbe.strip(), m.aina_media, m.data_media))
    conn.commit(); c.close(); conn.close()
    return {"ujumbe": "Asante! Maoni yako yamepokewa na kuchapishwa."}

@app.get("/maoni/")
def pata_maoni():
    conn = pata_conn(); c = conn.cursor()
    c.execute("SELECT * FROM maoni ORDER BY id DESC LIMIT 20")
    res = [dict(r) for r in c.fetchall()]; c.close(); conn.close()
    return {"maoni": res}

@app.delete("/maoni/{mid}")
def futa_maoni(mid: int, x_pin: str = Header(default="")):
    if x_pin != PIN_ADMIN:
        raise HTTPException(401, "Huna ruhusa")
    conn = pata_conn(); c = conn.cursor()
    c.execute("DELETE FROM maoni WHERE id = %s", (mid,))
    conn.commit(); c.close(); conn.close()
    return {"ok": True}

@app.post("/thibitisha-otp/")
def thibitisha_otp(simu: str, otp: str):
    conn = pata_conn(); c = conn.cursor()
    c.execute("SELECT * FROM madereva WHERE simu = %s AND otp = %s", (simu, otp))
    d = c.fetchone()
    if not d:
        c.close(); conn.close()
        raise HTTPException(400, "Namba ya simu au OTP si sahihi!")
    c.execute("UPDATE madereva SET amethibitishwa = 1 WHERE id = %s", (d["id"],))
    conn.commit(); c.close(); conn.close()
    return {"ujumbe": f"Hongera {d['jina']}! Namba yako imethibitishwa. Sasa ingia kwa Simu na PIN yako."}

@app.post("/dereva-login/")
def dereva_login(simu: str, x_pin: str = Header(default="")):
    conn = pata_conn(); c = conn.cursor()
    c.execute("SELECT * FROM madereva WHERE simu = %s AND pin = %s", (simu, x_pin))
    d = c.fetchone(); c.close(); conn.close()
    if not d:
        raise HTTPException(401, "Namba ya simu au PIN si sahihi!")
    if d.get("amethibitishwa", 0) == 0:
        raise HTTPException(403, "Namba yako haijathibitishwa! Bonyeza 'Thibitisha Namba kwa OTP' kwanza.")
    return dict(d)

@app.post("/madereva/")
def sajili_dereva(d: DerevaMpya, x_pin: str = Header(default="")):
    if x_pin != PIN_ADMIN:
        raise HTTPException(401, "Huna ruhusa")
    otp_code = str(random.randint(1000, 9999))
    conn = pata_conn(); c = conn.cursor()
    try:
        c.execute("INSERT INTO madereva (jina, simu, pikipiki, pin, otp, amethibitishwa) VALUES (%s, %s, %s, %s, %s, 0)",
                  (d.jina, d.simu, d.pikipiki, d.pin, otp_code))
        conn.commit()
    except psycopg2.IntegrityError:
        conn.rollback(); c.close(); conn.close()
        raise HTTPException(400, "Namba hii ya simu tayari imesajiliwa!")
    c.close(); conn.close()
    ujumbe_sms = f"Karibu Sikonge Usafiri {d.jina}! OTP yako ni {otp_code} na PIN yako ni {d.pin}. Ingia: https://onrender.com"
    hali_sms = tuma_sms_nextsms(d.simu, ujumbe_sms)
    return {"otp": otp_code, "ujumbe": f"Dereva {d.jina} amesajiliwa! OTP: {otp_code}, PIN: {d.pin} | Hali ya SMS: {hali_sms}"}

@app.get("/madereva/")
def orodha_madereva(x_pin: str = Header(default="")):
    if x_pin != PIN_ADMIN:
        raise HTTPException(401, "Huna ruhusa")
    conn = pata_conn(); c = conn.cursor()
    c.execute("SELECT * FROM madereva ORDER BY id DESC")
    res = [dict(r) for r in c.fetchall()]; c.close(); conn.close()
    return {"madereva": res}

@app.delete("/madereva/{did}")
def futa_dereva(did: int, x_pin: str = Header(default="")):
    if x_pin != PIN_ADMIN:
        raise HTTPException(401, "Huna ruhusa")
    conn = pata_conn(); c = conn.cursor()
    c.execute("DELETE FROM madereva WHERE id = %s", (did,))
    conn.commit(); c.close(); conn.close()
    return {"ok": True}

@app.post("/request/")
def add_req(o: Ombi):
    conn = pata_conn(); c = conn.cursor()
    c.execute("INSERT INTO maombi (abiria, simu, kutoka, kwenda, nauli, hali, dereva, malipo_info, gps_kutoka) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id",
              (o.abiria, o.simu, o.kutoka, o.kwenda, 0, "Inasubiri Bei ya Admin", "", "", o.gps_kutoka))
    oid = c.fetchone()["id"]
    conn.commit(); c.close(); conn.close()
    return {"id": oid, "ujumbe": "Ombi lako limetumwa! Subiri kidogo tunakutumia nauli..."}

@app.put("/weka-bei/{oid}")
def set_price(oid: int, b: BeiYaAdmin, x_pin: str = Header(default="")):
    if x_pin != PIN_ADMIN:
        raise HTTPException(401, "PIN ya Admin si sahihi")
    conn = pata_conn(); c = conn.cursor()
    c.execute("UPDATE maombi SET nauli = %s, hali = %s WHERE id = %s", (b.nauli, "Bei Imetumwa (Inasubiri Abiria Akubali)", oid))
    conn.commit(); c.close(); conn.close()
    return {"ujumbe": f"Bei ya Tsh {b.nauli:,} imetumwa kwa abiria!"}

@app.put("/abiria-kubali/{oid}")
def passenger_accept(oid: int, m: MalipoAbiria):
    if not m.muamala.strip():
        raise HTTPException(400, "Lazima ulipe kwanza na uweke namba ya muamala!")
    info = f"{m.njia} - Muamala: {m.muamala.strip()}"
    conn = pata_conn(); c = conn.cursor()
    c.execute("UPDATE maombi SET hali = %s, malipo_info = %s WHERE id = %s", ("Amelipa (Inasubiri Admin Ahakiki)", info, oid))
    conn.commit(); c.close(); conn.close()
    return {"ujumbe": "Taarifa za malipo zimetumwa! Admin anahakiki muamala wako ili akupe dereva."}

@app.put("/hakiki-malipo/{oid}")
def verify_payment(oid: int, x_pin: str = Header(default="")):
    if x_pin != PIN_ADMIN:
        raise HTTPException(401, "Huna ruhusa")
    conn = pata_conn(); c = conn.cursor()
    c.execute("UPDATE maombi SET hali = %s WHERE id = %s", ("Inasubiri Dereva", oid))
    conn.commit(); c.close(); conn.close()
    return {"ujumbe": "Malipo yamehakikiwa! Sasa mpe dereva safari hii."}

@app.put("/abiria-kataa/{oid}")
def passenger_reject(oid: int):
    conn = pata_conn(); c = conn.cursor()
    c.execute("UPDATE maombi SET hali = %s WHERE id = %s", ("Abiria Amekataa Bei", oid))
    conn.commit(); c.close(); conn.close()
    return {"ujumbe": "Ombi limeghairiwa."}

@app.get("/ombi/{oid}")
def get_one_req(oid: int):
    conn = pata_conn(); c = conn.cursor()
    c.execute("SELECT * FROM maombi WHERE id = %s", (oid,))
    r = c.fetchone(); c.close(); conn.close()
    if not r:
        raise HTTPException(404, "Halijapatikana")
    return dict(r)

@app.delete("/futa-maoni/{maoni_id}")
def futa_maoni(maoni_id: int, x_pin: str = Header(default="")):
    if x_pin != PIN_ADMIN:
        raise HTTPException(401, "PIN ya Admin si sahihi")
    conn = get_db()
    c = conn.cursor()
    c.execute("DELETE FROM maoni WHERE id=%s", (maoni_id,))
    conn.commit()
    conn.close()
    return {"ujumbe": "Ujumbe/Ushuhuda umefutwa!"}

@app.put("/reset-pin-dereva/{dereva_id}")
def reset_pin_dereva(dereva_id: int, pin_mpya: str, x_pin: str = Header(default="")):
    if x_pin != PIN_ADMIN:
        raise HTTPException(401, "PIN ya Admin si sahihi")
    if len(pin_mpya.strip()) < 4:
        raise HTTPException(400, "PIN lazima iwe na angalau tarakimu 4!")
    conn = get_db()
    c = conn.cursor()
    c.execute("UPDATE madereva SET pin=%s WHERE id=%s RETURNING jina, simu", (pin_mpya.strip(), dereva_id))
    row = c.fetchone()
    conn.commit()
    conn.close()
    if not row:
        raise HTTPException(404, "Dereva hajapatikana")
    jina, simu = row
    sms_res = ""
    if "tuma_sms_nextsms" in globals():
        sms_res = " | " + tuma_sms_nextsms(simu, f"Habari {jina}, PIN yako mpya ya Sikonge Usafiri ni {pin_mpya.strip()}.")
    return {"ujumbe": f"PIN ya {jina} imebadilishwa kuwa {pin_mpya.strip()}!{sms_res}"}

@app.get("/maombi/")
def get_req():
    conn = pata_conn(); c = conn.cursor()
    c.execute("SELECT * FROM maombi ORDER BY id DESC")
    res = [dict(r) for r in c.fetchall()]; c.close(); conn.close()
    return {"maombi": res}

@app.put("/kubali/{oid}")
def acc_req(oid: int, simu: str, x_pin: str = Header(default="")):
    conn = pata_conn(); c = conn.cursor()
    if x_pin == PIN_ADMIN:
        c.execute("SELECT * FROM madereva WHERE simu = %s", (simu,))
    else:
        c.execute("SELECT * FROM madereva WHERE simu = %s AND pin = %s AND amethibitishwa = 1", (simu, x_pin))
    d = c.fetchone()
    if not d:
        c.close(); conn.close()
        raise HTTPException(401, "Dereva hajapatikana au hajathibitisha OTP!")
    taarifa_dereva = f"{d['jina']} ({d['pikipiki']} - {d['simu']})"
    c.execute("UPDATE maombi SET hali = %s, dereva = %s WHERE id = %s", (f"Imekubaliwa na {taarifa_dereva}", taarifa_dereva, oid))
    conn.commit(); c.close(); conn.close()
    return {"ujumbe": f"Safari imekabidhiwa kwa {d['jina']}!"}

@app.get("/sitemap.xml")
def get_sitemap():
    return FileResponse("sitemap.xml", media_type="application/xml")

@app.get("/2027", response_class=HTMLResponse)
def kadi_2027():
    with open("2027.html", "r", encoding="utf-8") as f:
        return f.read()



@app.get("/picha")
def get_picha():
    return FileResponse("baraka.jpg")
