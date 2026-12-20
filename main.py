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
    return """<!DOCTYPE html>
<html lang="sw">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Sikonge Usafiri</title>
<style>
body{font-family:Arial,sans-serif;background:#f4f6f8;margin:0;padding:15px}
.box{max-width:500px;margin:auto;background:#fff;padding:20px;border-radius:10px;box-shadow:0 2px 8px rgba(0,0,0,0.1)}
h1{color:#1b5e20;text-align:center;margin-bottom:5px}
.nav{text-align:center;margin-bottom:15px}
.nav a{color:#0277bd;font-weight:bold;text-decoration:none}
.stat{background:#fff3e0;border-left:5px solid #ef6c00;padding:10px;border-radius:6px;margin-bottom:15px;font-weight:bold;color:#e65100}
input,select,button{width:100%;padding:12px;margin:6px 0;border-radius:6px;border:1px solid #ccc;box-sizing:border-box;font-size:16px}
.bei{background:#e8f5e9;border:2px dashed #2e7d32;padding:12px;text-align:center;font-size:18px;font-weight:bold;color:#1b5e20;border-radius:6px}
button{background:#2e7d32;color:#fff;border:none;font-weight:bold;cursor:pointer}
.card{background:#f1f8e9;padding:12px;border-radius:6px;margin-top:10px;border-left:5px solid #2e7d32}
.done{background:#e3f2fd;border-left:5px solid #0277bd}
.btn-ok{background:#0277bd;margin-top:5px}
</style>
</head>
<body>
<div class="box">
<h1>Sikonge Usafiri</h1>
<div class="nav"><a href="/admin">Sehemu ya Admin (Pima Umbali & Panga Bei)</a></div>
<div class="stat" id="jumla">Jumla ya Nauli: Tsh 0</div>
<h3>1. Sehemu ya Abiria</h3>
<input id="jina" placeholder="Jina lako">
<input id="simu" placeholder="Namba ya simu">
<select id="njia" onchange="bei()"></select>
<div class="bei" id="bei_box">Nauli: Tsh 0</div>
<button onclick="tuma()">Tuma Request ya Pikipiki</button>
<h3>2. Sehemu ya Dereva</h3>
<button onclick="pakia()" style="background:#555">Sasisha Maombi</button>
<div id="list"></div>
</div>
<script>
let njiaData = [];
async function init() {
    let r = await fetch("/njia/");
    let d = await r.json();
    njiaData = d.njia;
    let s = document.getElementById("njia");
    s.innerHTML = njiaData.map(n => `<option value="${n.id}">${n.kutoka} - ${n.kwenda} (${n.km} km)</option>`).join("");
    bei();
    pakia();
}
function bei() {
    let id = parseInt(document.getElementById("njia").value);
    let n = njiaData.find(x => x.id === id);
    if (n) document.getElementById("bei_box").innerText = `Nauli: Tsh ${n.nauli.toLocaleString()} | ${n.km} km`;
}
async function tuma() {
    let body = { abiria: document.getElementById("jina").value, simu: document.getElementById("simu").value, njia_id: parseInt(document.getElementById("njia").value) };
    if (!body.abiria || !body.simu) return alert("Jaza jina na simu!");
    let r = await fetch("/request/", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify(body) });
    let j = await r.json();
    alert(j.ujumbe);
    document.getElementById("jina").value = ""; document.getElementById("simu").value = "";
    pakia();
}
async function pakia() {
    let r = await fetch("/maombi/");
    let d = await r.json();
    let tot = 0;
    document.getElementById("list").innerHTML = d.maombi.map(m => {
        let ok = m.hali !== "Inasubiri Dereva";
        if (ok) tot += m.nauli;
        return `<div class="card ${ok?'done':''}"><b>#${m.id} ${m.abiria}</b> (${m.simu})<br>${m.kutoka} - ${m.kwenda}<br><b>Nauli:</b> Tsh ${m.nauli.toLocaleString()}<br><b>Hali:</b> ${m.hali}${!ok?`<button class="btn-ok" onclick="kubali(${m.id})">Kubali Safari (Dereva)</button>`:""}</div>`;
    }).join("");
    document.getElementById("jumla").innerText = "Jumla ya Nauli Zilizokubaliwa: Tsh " + tot.toLocaleString();
}
async function kubali(id) {
    let pin = prompt("Ingiza PIN ya Dereva:"); if (!pin) return;
    let d = prompt("Jina lako (Dereva):"); if (!d) return;
    let r = await fetch(`/kubali/${id}?dereva=${encodeURIComponent(d)}`, { method: "PUT", headers: {"x-pin": pin} });
    let j = await r.json();
    if (!r.ok) return alert("Kosa: " + j.detail);
    alert(j.ujumbe); pakia();
}
init();
</script>
</body>
</html>"""

@app.get("/admin", response_class=HTMLResponse)
def admin_page():
    return """<!DOCTYPE html>
<html lang="sw">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Admin - Sikonge Usafiri</title>
<link rel="stylesheet" href="https://unpkg.com"/>
<script src="https://unpkg.com"></script>
<style>
body{font-family:Arial,sans-serif;background:#f4f6f8;margin:0;padding:15px}
.box{max-width:550px;margin:auto;background:#fff;padding:20px;border-radius:10px;box-shadow:0 2px 8px rgba(0,0,0,0.1)}
h1{color:#e65100;text-align:center}
#map{height:320px;width:100%;border-radius:8px;border:2px solid #ccc;margin:10px 0;background:#eee}
.km{background:#e3f2fd;border:2px solid #0277bd;padding:10px;text-align:center;font-weight:bold;color:#01579b;border-radius:6px;margin-bottom:8px}
input,button{width:100%;padding:12px;margin:6px 0;border-radius:6px;border:1px solid #ccc;box-sizing:border-box;font-size:16px}
button{background:#e65100;color:#fff;border:none;font-weight:bold;cursor:pointer}
.item{display:flex;justify-content:space-between;align-items:center;background:#fff3e0;padding:10px;margin-top:8px;border-radius:6px}
.del{width:auto;background:#c62828;padding:6px 12px;margin:0}
</style>
</head>
<body>
<div class="box">
<h1>Admin - Sikonge Usafiri</h1>
<p style="text-align:center"><a href="/">Rudi Ukurasa Mkuu</a></p>
<div id="lock" style="text-align:center">
<input type="password" id="pin" placeholder="Ingiza PIN ya Admin (1234)" style="text-align:center">
<button onclick="login()">Fungua Admin</button>
</div>
<div id="panel" style="display:none">
<p style="font-size:13px">Bofya <b>Kuanzia</b> kwenye ramani, kisha <b>Kwenda</b> kupima umbali (km).</p>
<div id="map"></div>
<button onclick="clearMap()" style="background:#555">Safisha Alama</button>
<div class="km" id="km_txt">Umbali: 0.0 km</div>
<input id="kutoka" placeholder="Kutoka (mf. Stendi Kuu)">
<input id="kwenda" placeholder="Kwenda (mf. Tutuo)">
<input type="number" step="0.1" id="km" placeholder="Umbali (km)">
<input type="number" id="nauli" placeholder="Nauli yako (Tsh)">
<button onclick="saveNjia()">Hifadhi Njia na Nauli</button>
<h3>Orodha ya Njia Zako</h3>
<div id="njia_list"></div>
</div>
</div>
<script>
let myPin = "", map = null, pts = [], line = null;
async function login() {
    let p = document.getElementById("pin").value;
    let r = await fetch("/check-pin/", { headers: {"x-pin": p} });
    if (!r.ok) return alert("PIN si sahihi!");
    myPin = p;
    document.getElementById("lock").style.display = "none";
    document.getElementById("panel").style.display = "block";
    startMap(); loadNjia();
}
function startMap() {
    if (typeof L === "undefined") return document.getElementById("map").innerHTML = "<p style='padding:20px;color:red'>Ramani imeshindwa kupakia.</p>";
    map = L.map("map").setView([-5.6333, 32.7667], 14);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {maxZoom:19}).addTo(map);
    setTimeout(() => map.invalidateSize(), 200);
    map.on("click", e => {
        if (pts.length >= 2) clearMap();
        pts.push(L.marker(e.latlng).addTo(map));
        if (pts.length === 2) {
            let a = pts[0].getLatLng(), b = pts[1].getLatLng();
            line = L.polyline([a, b], {color:"red", weight:4}).addTo(map);
            let dLat = (b.lat-a.lat)*Math.PI/180, dLon = (b.lng-a.lng)*Math.PI/180;
            let x = Math.sin(dLat/2)**2 + Math.cos(a.lat*Math.PI/180)*Math.cos(b.lat*Math.PI/180)*Math.sin(dLon/2)**2;
            let km = (6371 * 2 * Math.atan2(Math.sqrt(x), Math.sqrt(1-x)) * 1.25).toFixed(1);
            document.getElementById("km").value = km;
            document.getElementById("km_txt").innerText = "Umbali (Kadirio): " + km + " km";
        }
    });
}
function clearMap() {
    pts.forEach(m => map.removeLayer(m)); pts = [];
    if (line) map.removeLayer(line);
    document.getElementById("km").value = "";
    document.getElementById("km_txt").innerText = "Umbali: 0.0 km";
}
async function loadNjia() {
    let r = await fetch("/njia/"); let d = await r.json();
    document.getElementById("njia_list").innerHTML = d.njia.map(n => `<div class="item"><div><b>${n.kutoka} - ${n.kwenda}</b> (${n.km} km)<br>Tsh ${n.nauli.toLocaleString()}</div><button class="del" onclick="delNjia(${n.id})">Futa</button></div>`).join("");
}
async function saveNjia() {
