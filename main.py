 import sqlite3
from fastapi import FastAPI, HTTPException, Header
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

app = FastAPI(title="Sikonge Usafiri")

# --- NAMBA ZAKO ZA SIRI (PIN) ---
PIN_YA_ADMIN = "1234"
PIN_YA_DEREVA = "0000"

def anza_database():
    conn = sqlite3.connect("sikonge.db")
    c = conn.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS maombi (id INTEGER PRIMARY KEY AUTOINCREMENT, jina_la_abiria TEXT, namba_ya_simu TEXT, mahali_alipo TEXT, anapokwenda TEXT, nauli_tsh INTEGER, hali TEXT, dereva TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS njia_na_nauli (id INTEGER PRIMARY KEY AUTOINCREMENT, kutoka TEXT, kwenda TEXT, umbali_km REAL, nauli_tsh INTEGER)")
    try:
        c.execute("ALTER TABLE njia_na_nauli ADD COLUMN umbali_km REAL DEFAULT 0")
    except:
        pass
    c.execute("SELECT COUNT(*) FROM njia_na_nauli")
    if c.fetchone()[0] == 0:
        njia = [
            ("Stendi Kuu Sikonge", "Sokoni Sikonge", 1.2, 1000),
            ("Stendi Kuu Sikonge", "Hospitali ya Wilaya", 2.5, 1500),
            ("Stendi Kuu Sikonge", "Ofisi za Halmashauri", 3.0, 2000),
            ("Stendi Kuu Sikonge", "Ipole", 18.0, 5000)
        ]
        c.executemany("INSERT INTO njia_na_nauli (kutoka, kwenda, umbali_km, nauli_tsh) VALUES (?, ?, ?, ?)", njia)
    conn.commit()
    conn.close()

anza_database()

class OmbiLaAbiria(BaseModel):
    jina_la_abiria: str
    namba_ya_simu: str
    njia_id: int

class NjiaMpya(BaseModel):
    kutoka: str
    kwenda: str
    umbali_km: float
    nauli_tsh: int

@app.get("/", response_class=HTMLResponse)
def ukurasa_mkuu():
    return """
    <!DOCTYPE html>
    <html lang="sw">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Sikonge Usafiri</title>
        <style>
            body { font-family: Arial, sans-serif; background: #f4f6f8; margin: 0; padding: 20px; }
            .container { max-width: 520px; margin: auto; background: white; padding: 20px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
            h1 { color: #1b5e20; text-align: center; }
            .nav { text-align: center; margin-bottom: 15px; }
            .nav a { color: #0277bd; font-weight: bold; text-decoration: none; }
            .stats { background: #fff3e0; border-left: 5px solid #ef6c00; padding: 10px; border-radius: 6px; margin-bottom: 15px; font-weight: bold; color: #e65100; }
            input, select, button { width: 100%; padding: 12px; margin: 8px 0; border-radius: 6px; border: 1px solid #ccc; box-sizing: border-box; font-size: 16px; }
            .nauli-box { background: #e8f5e9; border: 2px dashed #2e7d32; padding: 12px; text-align: center; font-size: 18px; font-weight: bold; color: #1b5e20; border-radius: 6px; }
            button { background: #2e7d32; color: white; border: none; font-weight: bold; cursor: pointer; }
            .card { background: #f1f8e9; padding: 12px; border-radius: 6px; margin-top: 10px; border-left: 5px solid #2e7d32; }
            .card-done { background: #e3f2fd; border-left: 5px solid #0277bd; }
            .btn-kubali { background: #0277bd; margin-top: 5px; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🏍️ Sikonge Usafiri</h1>
            <div class="nav"><a href="/admin">🔒 Sehemu ya Admin (Pima Umbali & Panga Bei)</a></div>
            <div class="stats" id="jumla_mapato">Jumla ya Nauli: Tsh 0</div>
            <h2>1. Sehemu ya Abiria</h2>
            <input type="text" id="jina" placeholder="Jina lako">
            <input type="text" id="simu" placeholder="Namba ya simu">
            <label><strong>Chagua Njia:</strong></label>
            <select id="chagua_njia" onchange="onyeshaNauli()"></select>
            <div class="nauli-box" id="bei_ya_safari">Nauli: Tsh 0</div>
            <button onclick="tumaRequest()">Tuma Request ya Pikipiki</button>
            <h2>2. Sehemu ya Dereva</h2>
            <button onclick="pakiaMaombi()" style="background:#555">Sasisha Orodha</button>
            <div id="orodha_maombi"></div>
        </div>
        <script>
            let njiaZote = [];
            async function pakiaNjia() {
                const r = await fetch("/njia/");
                const d = await r.json();
                njiaZote = d.njia;
                const s = document.getElementById("chagua_njia");
                s.innerHTML = "";
                njiaZote.forEach(n => {
                    const kmTxt = n.umbali_km > 0 ? ` (${n.umbali_km} km)` : "";
                    s.innerHTML += `<option value="${n.id}">${n.kutoka} ➔ ${n.kwenda}${kmTxt}</option>`;
                });
                onyeshaNauli();
            }
            function onyeshaNauli() {
                const id = parseInt(document.getElementById("chagua_njia").value);
                const n = njiaZote.find(x => x.id === id);
                if (n) {
                    const kmTxt = n.umbali_km > 0 ? ` | Umbali: ${n.umbali_km} km` : "";
                    document.getElementById("bei_ya_safari").innerText = `Nauli: Tsh ${n.nauli_tsh.toLocaleString()}${kmTxt}`;
                }
            }
            async function tumaRequest() {
                const data = {
                    jina_la_abiria: document.getElementById("jina").value,
                    namba_ya_simu: document.getElementById("simu").value,
                    njia_id: parseInt(document.getElementById("chagua_njia").value)
                };
                if (!data.jina_la_abiria || !data.namba_ya_simu) { alert("Jaza jina na simu!"); return; }
                const r = await fetch("/tuma-request/", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) });
                const j = await r.json();
                alert(j.ujumbe);
                document.getElementById("jina").value = "";
                document.getElementById("simu").value = "";
                pakiaMaombi();
            }
            async function pakiaMaombi() {
                const r = await fetch("/maombi-mapya/");
                const d = await r.json();
                const div = document.getElementById("orodha_maombi");
                div.innerHTML = "";
                let jumla = 0;
                d.maombi.forEach(m => {
                    const ok = m.hali !== "Inasubiri Dereva";
                    if (ok) jumla += m.nauli_tsh;
                    div.innerHTML += `<div class="card ${ok ? 'card-done' : ''}"><strong>#${m.id} ${m.jina_la_abiria}</strong> (${m.namba_ya_simu})<br>${m.mahali_alipo} ➔ ${m.anapokwenda}<br><strong>Nauli:</strong> Tsh ${m.nauli_tsh.toLocaleString()}<br><strong>Hali:</strong> ${m.hali}${!ok ? `<button class="btn-kubali" onclick="kubali(${m.id})">🔒 Kubali Safari (Dereva)</button>` : ""}</div>`;
                });
                document.getElementById("jumla_mapato").innerText = "Jumla ya Nauli Zilizokubaliwa: Tsh " + jumla.toLocaleString();
            }
            async function kubali(id) {
                const pin = prompt("Ingiza PIN ya Dereva:");
                if (!pin) return;
                const d = prompt("Andika jina lako (Dereva):");
                if (!d) return;
                const r = await fetch(`/kubali-request/${id}?jina_la_dereva=${encodeURIComponent(d)}`, {
                    method: "PUT",
                    headers: { "x-pin": pin }
                });
                const j = await r.json();
                if (!r.ok) { alert("❌ " + j.detail); return; }
                alert(j.ujumbe);
                pakiaMaombi();
            }
            pakiaNjia();
            pakiaMaombi();
        </script>
    </body>
    </html>
    """ @app.get("/admin", response_class=HTMLResponse)
def ukurasa_admin():
    return """
    <!DOCTYPE html>
    <html lang="sw">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Admin - Sikonge Usafiri</title>
        <link rel="stylesheet" href="https://cloudflare.com" />
        <script src="https://cloudflare.com"></script>
        <style>
            body { font-family: Arial, sans-serif; background: #f4f6f8; margin: 0; padding: 20px; }
            .container { max-width: 600px; margin: auto; background: white; padding: 20px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
            h1 { color: #e65100; text-align: center; margin-bottom: 5px; }
            #ramani { height: 350px; width: 100%; border-radius: 8px; border: 2px solid #ccc; margin: 10px 0; background: #e0e0e0; }
            .umbali-box { background: #e3f2fd; border: 2px solid #0277bd; padding: 12px; text-align: center; font-size: 18px; font-weight: bold; color: #01579b; border-radius: 6px; margin-bottom: 10px; }
            input, button { width: 100%; padding: 12px; margin: 6px 0; border-radius: 6px; border: 1px solid #ccc; box-sizing: border-box; font-size: 16px; }
            button { background: #e65100; color: white; border: none; font-weight: bold; cursor: pointer; }
            .btn-reset { background: #555; margin-bottom: 10px; }
            .item { display: flex; justify-content: space-between; align-items: center; background: #fff3e0; padding: 10px; margin-top: 8px; border-radius: 6px; }
            .btn-futa { width: auto; background: #c62828; padding: 6px 12px; margin: 0; }
            #kufuli { text-align: center; padding: 20px; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🔒 Admin - Sikonge Usafiri</h1>
            <p style="text-align:center"><a href="/">⬅️ Rudi Ukurasa Mkuu</a></p>

            <div id="kufuli">
                <p><strong>Ingiza PIN ya Admin kuendelea:</strong></p>
                <input type="password" id="admin_pin_input" placeholder="Andika PIN (mf. 1234)" style="text-align:center; font-size:20px;">
                <button onclick="funguaAdmin()">Fungua Sehemu ya Admin</button>
            </div>

            <div id="ndani_ya_admin" style="display:none;">
                <p style="font-size:14px; color:#444;"><strong>Maelekezo:</strong> Bofya sehemu ya <b>Kuanzia</b> kwenye ramani ya Sikonge, kisha bofya sehemu ya <b>Kwenda</b> ili uone umbali (km).</p>
                <div id="ramani"></div>
                <button class="btn-reset" onclick="futaAlama()">🔄 Safisha Alama Kwenye Ramani</button>
                <div class="umbali-box" id="umbali_display">Umbali Uliopimwa: 0.0 km</div>

                <input type="text" id="kutoka" placeholder="Jina la Kuanzia (mf. Stendi Kuu)">
                <input type="text" id="kwenda" placeholder="Jina la Kwenda (mf. Tutuo)">
                <input type="number" step="0.1" id="umbali_km" placeholder="Umbali (km) - utajijaza ukibofya ramani">
                <input type="number" id="bei" placeholder="Sasa weka Nauli yako (Tsh)">
                <button onclick="ongezaNjia()">Hifadhi Njia na Nauli</button>

                <h3>Orodha ya Njia Zako</h3>
                <div id="orodha_admin"></div>
            </div>
        </div>

        <script>
            let pinIliyohifadhiwa = "";
            let map = null;
            let alama = [];
            let mstari = null;

            async function funguaAdmin() {
                const pin = document.getElementById("admin_pin_input").value;
                const r = await fetch("/hakiki-admin/", { headers: { "x-pin": pin } });
                if (!r.ok) {
                    alert("❌ PIN si sahihi!");
                    return;
                }
                pinIliyohifadhiwa = pin;
                document.getElementById("kufuli").style.display = "none";
                document.getElementById("ndani_ya_admin").style.display = "block";
                anzaRamani();
                pakiaAdmin();
            }

            function anzaRamani() {
                if (typeof L === 'undefined') {
                    document.getElementById("ramani").innerHTML = "<p style='padding:20px;color:red;text-align:center;'>⚠️ Ramani imeshindwa kupakia. Hakikisha kompyuta ina intaneti.</p>";
                    return;
                }
                map = L.map('ramani').setView([-5.6333, 32.7667], 14);
                L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
                    maxZoom: 19,
                    attribution: '© OpenStreetMap'
                }).addTo(map);
                setTimeout(() => { map.invalidateSize(); }, 200);

                function hesabuKm(lat1, lon1, lat2, lon2) {
                    const R = 6371;
                    const dLat = (lat2 - lat1) * Math.PI / 180;
                    const dLon = (lon2 - lon1) * Math.PI / 180;
                    const a = Math.sin(dLat/2) * Math.sin(dLat/2) +
                              Math.cos(lat1 * Math.PI / 180) * Math.cos(lat2 * Math.PI / 180) *
                              Math.sin(dLon/2) * Math.sin(dLon/2);
                    const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1-a));
                    return (R * c * 1.25).toFixed(1);
                }

                map.on('click', function(e) {
                    if (alama.length >= 2) futaAlama();
                    const lebo = alama.length === 0 ? "Kuanzia" : "Kwenda";
                    const marker = L.marker(e.latlng).addTo(map).bindPopup(lebo).openPopup();
                    alama.push(marker);

                    if (alama.length === 2) {
                        const p1 = alama[0].getLatLng();
                        const p2 = alama[1].getLatLng();
                        mstari = L.polyline([p1, p2], {color: 'red', weight: 4}).addTo(map);
                        const km = hesabuKm(p1.lat, p1.lng, p2.lat, p2.lng);
                        document.getElementById("umbali_km").value = km;
                        document.getElementById("umbali_display").innerText = `Umbali wa Barabara (Kadirio): ${km} km`;
                    }
                });
            }

            function futaAlama() {
                if (!map) return;
                alama.forEach(m => map.removeLayer(m));
                alama = [];
                if (mstari) map.removeLayer(mstari);
                document.getElementById("umbali_km").value = "";
                document.getElementById("umbali_display").innerText = "Umbali Uliopimwa: 0.0 km";
            }

            async function pakiaAdmin() {
                const r = await fetch("/njia/");
                const d = await r.json();
                const div = document.getElementById("orodha_admin");
                div.innerHTML = "";
                d.njia.forEach(n => {
                    div.innerHTML += `<div class="item"><div><strong>${n.kutoka} ➔ ${n.kwenda}</strong> (${n.umbali_km} km)<br>Nauli: Tsh ${n.nauli_tsh.toLocaleString()}</div><button class="btn-futa" onclick="futaNjia(${n.id})">Futa</button></div>`;
                });
            }

            async function ongezaNjia() {
                const data = {
                    kutoka: document.getElementById("kutoka").value,
                    kwenda: document.getElementById("kwenda").value,
                    umbali_km: parseFloat(document.getElementById("umbali_km").value || 0),
                    nauli_tsh: parseInt(document.getElementById("bei").value || 0)
                };
                if (!data.kutoka || !data.kwenda || !data.nauli_tsh) { alert("Jaza majina ya vituo na nauli!"); return; }
                const r = await fetch("/njia/", {
                    method: "POST",
                    headers: { "Content-Type": "application/json", "x-pin": pinIliyohifadhiwa },
                    body: JSON.stringify(data)
                });
                if (!r.ok) { alert("❌ Huna ruhusa!"); return; }
                document.getElementById("kutoka").value = "";
                document.getElementById("kwenda").value = "";
                document.getElementById("bei").value = "";
                futaAlama();
                pakiaAdmin();
            }

            async function futaNjia(id) {
                if (!confirm("Futa njia hii?")) return;
                const r = await fetch(`/njia/${id}`, {
                    method: "DELETE",
                    headers: { "x-pin": pinIliyohifadhiwa }
                });
                if (!r.ok) { alert("❌ Huna ruhusa!"); return; }
                pakiaAdmin();
            }
        </script>
    </body>
    </html>
    """

@app.get("/hakiki-admin/")
def hakiki_admin(x_pin: str = Header(default="")):
    if x_pin != PIN_YA_ADMIN:
        raise HTTPException(status_code=401, detail="PIN ya Admin si sahihi")
    return {"hali": "Sawa"}

@app.get("/njia/")
def pata_njia():
    conn = sqlite3.connect("sikonge.db")
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM njia_na_nauli ORDER BY id DESC")
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return {"njia": rows}

@app.post("/njia/")
def ongeza_njia(njia: NjiaMpya, x_pin: str = Header(default="")):
    if x_pin != PIN_YA_ADMIN:
        raise HTTPException(status_code=401, detail="PIN ya Admin si sahihi")
    conn = sqlite3.connect("sikonge.db")
    c = conn.cursor()
    c.execute("INSERT INTO njia_na_nauli (kutoka, kwenda, umbali_km, nauli_tsh) VALUES (?, ?, ?, ?)", (njia.kutoka, njia.kwenda, njia.umbali_km, njia.nauli_tsh))
    conn.commit()
    conn.close()
    return {"ujumbe": "Imebadilishwa!"}

@app.delete("/njia/{njia_id}")


