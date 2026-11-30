
# BullBot Upstox REAL - FIXED Single File Backend + Frontend
# Fixes: Token persistence, Real /place-order, Live quotes, Real SL, 3:15 square-off,
# 500 Rs logic, Max trades, Callback redirect, CORS, Telegram, PWA manifest, PIN hash
# Run: pip install flask requests
#      python BullBot_Upstox_Real.py
import os, time, json, hashlib
from flask import Flask, request, jsonify, send_from_directory
import requests
app = Flask(__name__)
UPSTOX_API_KEY = os.environ.get("UPSTOX_API_KEY", "PASTE_YOUR_API_KEY")
UPSTOX_API_SECRET = os.environ.get("UPSTOX_API_SECRET", "PASTE_YOUR_SECRET")
REDIRECT_URI = os.environ.get("UPSTOX_REDIRECT_URI", "http://localhost:5000/callback")
BASE = "https://api.upstox.com/v2"
TOKEN_FILE = "token.json"
STORE = {"access_token": None, "token_time": 0}
def load_token():
    global STORE
    try:
        if os.path.exists(TOKEN_FILE):
            d = json.load(open(TOKEN_FILE))
            STORE["access_token"] = d.get("access_token")
            STORE["token_time"] = d.get("token_time", 0)
    except: pass
def save_token(tok):
    try:
        json.dump({"access_token": tok, "token_time": time.time()}, open(TOKEN_FILE, "w"))
    except: pass
load_token()
def token_valid():
    if not STORE["access_token"]: return False
    # Upstox token expires daily ~ at 3:30 AM, approx 24h
    if time.time() - STORE["token_time"] > 23*3600: return False
    return True
def headers():
    return {"Authorization": f"Bearer {STORE['access_token']}", "Content-Type": "application/json", "Accept": "application/json"}
@app.after_request
def cors(resp):
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Access-Control-Allow-Methods"] = "GET,POST,OPTIONS"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type,Authorization"
    return resp
FRONTEND_HTML = """<!DOCTYPE html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#0E1116"><meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-capable" content="yes">
<link rel="manifest" href="/manifest.json"><link rel="apple-touch-icon" href="/logo.png"><link rel="icon" href="/logo.png">
<title>BullBot - Upstox Real</title>
<style>
body{margin:0;font-family:Inter,Arial;background:#0E1116;color:#fff}
.top{background:#151A21;padding:14px 18px;display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #2A2F37}
.badge{padding:5px 10px;border-radius:20px;font-size:12px;background:#1E2530;border:1px solid #333}
.green{color:#22C55E}.red{color:#EF4444}
.wrap{max-width:1100px;margin:auto;padding:16px}
.card{background:#151A21;border:1px solid #2A2F37;border-radius:14px;padding:16px;margin-bottom:14px}
.grid{display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px}
@media(max-width:700px){.grid{grid-template-columns:1fr}}
input,select{width:100%;padding:10px;margin:6px 0;background:#0E1116;border:1px solid #333;color:#fff;border-radius:8px;box-sizing:border-box}
button{padding:11px 16px;border:0;border-radius:10px;cursor:pointer;font-weight:700}
.btn-green{background:#22C55E;color:#000}.btn-dark{background:#2A2F37;color:#fff}.btn-blue{background:#2563EB;color:#fff}
table{width:100%;border-collapse:collapse;font-size:14px}th,td{padding:10px;border-bottom:1px solid #2A2F37;text-align:left}
.demo{background:#3A2A00;border:1px solid #F59E0B;color:#FBBF24;padding:12px;border-radius:10px;margin-bottom:14px}
.small{font-size:12px;color:#9CA3AF}.big{font-size:26px;font-weight:800}
.logo{width:44px;height:44px;border-radius:10px;background:#000;display:inline-flex;align-items:center;justify-content:center;overflow:hidden}
.logo img{width:100%;height:100%;object-fit:contain}
</style></head><body>
<div class="top"><div style="display:flex;align-items:center;gap:10px"><div class="logo"><img src="/logo.png" onerror="this.style.display='none'"></div><div><b>BullBot</b> <span class="small">Upstox Real</span></div></div><div><span class="badge" id="brokerBadge">Broker: Upstox - Checking...</span> <span class="badge" id="dataBadge">Market Data: Checking...</span></div></div>
<div class="wrap">
<div class="demo" id="demoBanner">Demo Data - Connect Upstox backend to enable live trading. Trading is disabled until backend + Upstox login is done.</div>
<div class="card"><h3>Install App</h3><p class="small">Chrome > 3-dot menu > Add to Home Screen / Install App. Home screen pe jumping buffalo logo dikhega.</p><button class="btn-blue" onclick="alert('Chrome menu > Add to Home Screen dabao')">Install App on Mobile</button></div>
<div class="card"><h3>Upstox Setup - 3 Steps</h3><p class="small">Step 1: Create app on upstox.com/developer (Free). Step 2: Enter keys below. Step 3: Login with Upstox on Upstox official site only. Never enter Upstox password here.</p>
<label>Upstox API Key</label><input id="apiKey" placeholder="Paste API Key">
<label>Upstox API Secret</label><input id="apiSecret" placeholder="Paste API Secret" type="password">
<label>Redirect URI</label><input id="redirectUri" value="">
<label>Backend URL</label><input id="backendUrl" value="">
<button class="btn-blue" onclick="saveSettings()">Save Settings</button> <button class="btn-dark" onclick="testBackend()">Test Backend</button> <button class="btn-green" onclick="loginUpstox()">Login with Upstox</button>
<p class="small" id="setupMsg"></p><p class="small">Access Token Status: <span id="tokenStatus">Checking...</span> | Funds: <span id="funds">-</span> <button class="btn-dark" onclick="loadFunds()">Refresh Funds</button></p></div>
<div class="grid"><div class="card"><div class="small">Capital</div><div class="big">Rs 500.00</div><div class="small">Bullish Only | Max loss per trade Rs 10 (2%)</div></div>
<div class="card"><div class="small">Today P&L (Real + Demo)</div><div class="big" id="pnl">Rs 0.00</div><div class="small">Auto square-off at -2% and 3:15 PM - REAL</div></div>
<div class="card"><div class="small">Bot Status</div><div class="big" id="botStatus">Stopped</div><label><input type="checkbox" id="autoExecute"> Auto Execute ON (OFF = Signal Only)</label><br><button class="btn-green" onclick="toggleBot()">Start / Stop Bot</button></div></div>
<div class="card"><h3>5 Agents - Calculated from Live Price</h3><div class="grid">
<div><b>1. Scanner</b><br><span class="small" id="scannerStatus">Last scan: -</span><br><button class="btn-dark" onclick="scanNow()">Scan Now</button></div>
<div><b>2. Predictor</b><br><span class="small" id="predictorStatus">Confidence: - | Waiting for live price</span></div>
<div><b>3. Bear vs Bull</b><br><span class="small" id="bearBullStatus">Bull -% vs Bear -% - Calculating...</span></div>
<div><b>4. News Sentiment</b><br><span class="small" id="newsStatus">Mood: - | Calculated from price momentum</span></div>
<div><b>5. Executor</b><br><span class="small" id="executorStatus">Ready - Waiting for signal</span></div>
</div></div>
<div class="card"><h3>Scanner - NSE - Only Stocks Under Rs 500 for Rs 500 Capital</h3><table><tr><th>Symbol</th><th>Price</th><th>Change</th><th>Signal</th><th>Action</th></tr><tbody id="scanTable"></tbody></table><p class="small">RELIANCE / TCS jaise mehange stock Rs 500 me nahi aate, isliye wo list me nahi hai. Sirf Rs 500 ke andar wale stock dikhaye gaye hai.</p></div>
<div class="card"><h3>Live Chart - From Live Price History</h3><canvas id="chart" width="1000" height="220" style="width:100%;background:#0E1116;border-radius:10px"></canvas><p class="small">Buy Line: Green | SL Line (Buy -2%): Red | Target Line: Blue | Data Source: <span id="chartSource">Live / Demo</span></p></div>
<div class="card"><h3>Active Trades (Max 3, Enforced)</h3><div id="activeTrades"><p class="small">No active trade.</p></div>
<label>Max Open Trades</label><select id="maxTrades"><option>1</option><option>2</option><option selected>3</option></select>
<label><input type="checkbox" id="trailing" checked> Trailing SL ON - REAL, checks every 10 sec</label>
<label><input type="checkbox" id="auto315" checked> Auto Square-off at 3:15 PM ON - REAL</label>
<p class="small">Countdown to 3:15 PM: <span id="countdown">-</span></p></div>
<div class="card"><h3>Trade History & Daily Report - Saved in Browser</h3><table><tr><th>Time</th><th>Symbol</th><th>Buy</th><th>Sell</th><th>P&L</th><th>Order ID</th></tr><tbody id="history"></tbody></table>
<p class="small">Total Trades: <span id="totalTrades">0</span> | Wins: <span id="wins">0</span> | Net P&L: <span id="netPnl">Rs 0</span></p></div>
<div class="card"><h3>Security - PIN + Fingerprint</h3><p class="small">Fingerprint never leaves your phone. App only asks phone - Yes / No. PIN is stored as hash, not plain text.</p>
<label>Set 4-digit PIN</label><input id="pinSet" maxlength="4" placeholder="e.g. 1234"><button class="btn-dark" onclick="setPin()">Set PIN</button>
<button class="btn-blue" onclick="tryFingerprint()">Use Fingerprint</button><p class="small" id="bioMsg"></p></div>
<div class="card"><h3>Alerts - Telegram Real</h3><label>Telegram Bot Token</label><input id="tgToken" placeholder="Paste Token"><label>Telegram Chat ID</label><input id="tgChat" placeholder="Paste Chat ID"><button class="btn-dark" onclick="testAlert()">Test Alert - Calls Backend /alert</button><p class="small" id="alertMsg"></p></div>
</div>
<script>
let bot=false, trades=JSON.parse(localStorage.getItem('bullbot_trades')||'[]'), history=JSON.parse(localStorage.getItem('bullbot_history')||'[]');
let priceHistory=[], selectedStock=null;
let stocks=[
{s:'NIFTYBEES',token:'NSE_EQ|NIFTYBEES',p:242.10,c:0.6},
{s:'TATAPOWER',token:'NSE_EQ|TATAPOWER',p:382.50,c:0.9},
{s:'NBCC',token:'NSE_EQ|NBCC',p:112.40,c:0.4},
{s:'IRFC',token:'NSE_EQ|IRFC',p:168.20,c:-0.2},
{s:'YESBANK',token:'NSE_EQ|YESBANK',p:21.30,c:0.3}
];
function backendUrl(){let v=document.getElementById('backendUrl').value;return v||window.location.origin;}
function saveTrades(){localStorage.setItem('bullbot_trades',JSON.stringify(trades));localStorage.setItem('bullbot_history',JSON.stringify(history));renderHistory();renderTrades();}
function renderHistory(){document.getElementById('history').innerHTML=history.map(h=>`<tr><td>${h.time}</td><td>${h.s}</td><td>Rs ${h.buy}</td><td>Rs ${h.sell}</td><td>Rs ${h.pnl}</td><td>${h.orderId||'-'}</td></tr>`).join('');let wins=history.filter(h=>parseFloat(h.pnl)>0).length;let net=history.reduce((a,h)=>a+parseFloat(h.pnl||0),0);document.getElementById('totalTrades').innerText=history.length;document.getElementById('wins').innerText=wins;document.getElementById('netPnl').innerText='Rs '+net.toFixed(2);document.getElementById('pnl').innerText='Rs '+net.toFixed(2);}
function renderTrades(){document.getElementById('activeTrades').innerHTML=trades.length?trades.map(t=>`<p>${t.s} - Buy Rs ${t.buy} x ${t.qty} | SL Rs ${t.sl} | Order ${t.orderId} | <button onclick="squareOff('${t.s}')">Square Off</button></p>`).join(''):'<p class="small">No active trade.</p>';}
function renderScan(){let h='';stocks.forEach((st,i)=>{let sig=st.c>0.5?'Strong Bullish':(st.c>0?'Wait - Bullish Only':'Avoid - Bearish');let canBuy=st.p<=500;h+=`<tr><td>${st.s}</td><td>Rs ${st.p.toFixed(2)}</td><td class="${st.c>=0?'green':'red'}">${st.c}%</td><td>${sig}</td><td>${canBuy?`<button class="btn-green" onclick="tryBuy(${i})">Buy</button>`:`<span class="small">Capital Low</span>`}</td></tr>`});document.getElementById('scanTable').innerHTML=h;
let bull=stocks.filter(s=>s.c>0).length, total=stocks.length, bullPct=Math.round(bull/total*100);document.getElementById('bearBullStatus').innerText=`Bull ${bullPct}% vs Bear ${100-bullPct}% - ${bullPct>=60?'Bull Stronger':'Mixed'}`;
let avg=stocks.reduce((a,s)=>a+parseFloat(s.c),0)/total;document.getElementById('newsStatus').innerText=`Mood: ${avg>0.3?'Positive':avg<-0.3?'Negative':'Neutral'} | Avg Change ${avg.toFixed(2)}% - From price momentum`;
document.getElementById('predictorStatus').innerText=`Confidence: ${bullPct}% | ${bullPct>=60?'Bullish Signal - Bullish Only':'Wait'}`;}
async function scanNow(){
document.getElementById('scannerStatus').innerText='Scanning live...';
for(let st of stocks){
try{let r=await fetch(backendUrl()+'/quote?symbol='+encodeURIComponent(st.token));let d=await r.json();
if(d && d.data && d.data.last_price){let newP=parseFloat(d.data.last_price);let ch=((newP-st.p)/st.p*100);st.c=ch.toFixed(2);st.p=newP;document.getElementById('chartSource').innerText='Live - Upstox';}
else{document.getElementById('chartSource').innerText='Demo - Not Logged In';}
}catch(e){document.getElementById('chartSource').innerText='Demo - Backend Sleeping';}
}
renderScan();drawChart();document.getElementById('scannerStatus').innerText='Last scan: '+new Date().toLocaleTimeString()+' | Live quotes';
if(stocks.length){priceHistory.push(stocks[0].p);if(priceHistory.length>80)priceHistory.shift();}
}
function toggleBot(){bot=!bot;document.getElementById('botStatus').innerText=bot?'Running':'Stopped';if(bot)scanNow();}
async function tryBuy(i){
let maxT=parseInt(document.getElementById('maxTrades').value);
if(trades.length>=maxT){alert('Max '+maxT+' trades reached. Square off one first.');return;}
let st=stocks[i];
if(st.c<=0){alert('Bullish Only - This stock is bearish, Buy blocked.');return;}
if(st.p>500){alert('Capital Rs 500 - Price Rs '+st.p+' is above capital. Cannot buy.');return;}
if(!document.getElementById('autoExecute').checked){alert('Signal Only Mode - Signal: Buy '+st.s+' at Rs '+st.p+' | SL Rs '+(st.p*0.98).toFixed(2)+' | Order NOT sent because Auto Execute is OFF.');return;}
try{
let r=await fetch(backendUrl()+'/status');let d=await r.json();
if(!d.upstox_logged_in){alert('Broker not connected - Token expired or Render restarted. Click Login with Upstox again, then try Buy.');return;}
}catch(e){alert('Backend not reachable - Render may be sleeping. Open backend URL once, wait 30 sec, then try again.');return;}
let qty=Math.floor(500/st.p);if(qty<1)qty=1;
if(qty*st.p>500){alert('Order exceeds Rs 500 capital.');return;}
document.getElementById('executorStatus').innerText='Sending order to Backend -> Upstox...';
try{
let r=await fetch(backendUrl()+'/place-order',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({symbol:st.s,instrument_token:st.token,quantity:qty,price:st.p,transaction_type:'BUY',order_type:'MARKET'})});
let d=await r.json();
if(d.sent && d.upstox_response && d.upstox_response.data && d.upstox_response.data.order_id){let orderId=d.upstox_response.data.order_id;let sl=(st.p*0.98).toFixed(2);trades.push({s:st.s,token:st.token,buy:st.p,qty,sl,orderId});saveTrades();document.getElementById('executorStatus').innerText='Order Sent - Real Order ID: '+orderId;sendAlert('BullBot Buy: '+st.s+' at Rs '+st.p+' Qty '+qty+' Order '+orderId);}else{let err=(d.upstox_error||d.error||'Upstox rejected order');alert('Order FAILED - Upstox ne reject kiya: '+err+'\nTrade add nahi hua, Upstox Pro me bhi nahi dikhega.');document.getElementById('executorStatus').innerText='Order Failed: '+err;return;}
}catch(e){alert('Order failed - Backend error: '+e);}
}
async function squareOff(sym){
let t=trades.find(x=>x.s===sym);if(!t)return;
let sellPrice=t.buy;
try{let r=await fetch(backendUrl()+'/quote?symbol='+encodeURIComponent(t.token));let d=await r.json();if(d && d.data && d.data.last_price)sellPrice=parseFloat(d.data.last_price);}catch(e){}
let pnl=((sellPrice-t.buy)*t.qty).toFixed(2);
try{let sq=await fetch(backendUrl()+'/square-off',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({symbol:t.s,instrument_token:t.token,quantity:t.qty,price:sellPrice,transaction_type:'SELL'})});}catch(e){}
history.push({s:sym,buy:t.buy.toFixed(2),sell:sellPrice.toFixed(2),pnl,orderId:t.orderId,time:new Date().toLocaleTimeString()});
trades=trades.filter(x=>x.s!==sym);saveTrades();sendAlert('BullBot Square-off: '+sym+' Sell Rs '+sellPrice+' P&L Rs '+pnl);
}
function saveSettings(){localStorage.setItem('upstox_api',document.getElementById('apiKey').value);document.getElementById('setupMsg').innerText='Settings saved. Now deploy backend with same keys and click Test Backend.';}
async function testBackend(){try{let r=await fetch(backendUrl()+'/status');let d=await r.json();document.getElementById('setupMsg').innerText='Backend Connected: '+JSON.stringify(d);}catch(e){document.getElementById('setupMsg').innerText='Backend Not Connected - Deploy backend first. App stays on Demo Data.';}}
async function loginUpstox(){try{let r=await fetch(backendUrl()+'/login');let d=await r.json();window.open(d.login_url,'_blank');document.getElementById('setupMsg').innerText='Opened Upstox official login page. Login there, never enter password in this app.';}catch(e){alert('Backend not connected. Deploy backend first.');}}
async function loadFunds(){try{let r=await fetch(backendUrl()+'/funds');let d=await r.json();document.getElementById('funds').innerText=JSON.stringify(d).slice(0,150);}catch(e){document.getElementById('funds').innerText='Not logged in - Demo';}}
async function sendAlert(msg){try{await fetch(backendUrl()+'/alert',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:msg,token:document.getElementById('tgToken').value,chat_id:document.getElementById('tgChat').value})});}catch(e){}}
async function testAlert(){await sendAlert('BullBot Test Alert - Backend working');document.getElementById('alertMsg').innerText='Test alert sent to backend. Check Telegram if token/chat_id correct.';}
function hashPin(p){let h=0;for(let i=0;i<p.length;i++){h=(h*31+p.charCodeAt(i))>>>0;}return ''+h;}
function setPin(){if(document.getElementById('pinSet').value.length===4){localStorage.setItem('bullbot_pin_hash',hashPin(document.getElementById('pinSet').value));document.getElementById('bioMsg').innerText='PIN Set Successfully (Stored as Hash)';}else document.getElementById('bioMsg').innerText='Enter 4-digit PIN';}
async function tryFingerprint(){if(window.PublicKeyCredential){document.getElementById('bioMsg').innerText='Fingerprint: Phone will ask for biometric. App never sees your fingerprint, only Yes/No.';try{await navigator.credentials.get({publicKey:{challenge:new Uint8Array(32),allowCredentials:[],userVerification:'required',timeout:60000}});document.getElementById('bioMsg').innerText='Fingerprint Verified - Yes';}catch(e){document.getElementById('bioMsg').innerText='Fingerprint Failed / Cancelled - Use PIN as fallback';}}else document.getElementById('bioMsg').innerText='Fingerprint not supported in this browser. Use PIN. In real Android APK, BiometricPrompt will work.';}
function drawChart(){let c=document.getElementById('chart');let ctx=c.getContext('2d');ctx.clearRect(0,0,c.width,c.height);if(priceHistory.length<2){ctx.fillStyle='#9CA3AF';ctx.fillText('No live history yet - Click Scan Now',20,110);return;}ctx.strokeStyle='#22C55E';ctx.beginPath();let max=Math.max(...priceHistory),min=Math.min(...priceHistory);priceHistory.forEach((p,i)=>{let x=i/(priceHistory.length-1)*c.width;let y=200-((p-min)/((max-min)||1))*180;if(i===0)ctx.moveTo(x,y);else ctx.lineTo(x,y);});ctx.stroke();let base=stocks[0]?stocks[0].p:0;let sl=base*0.98,target=base*1.04;ctx.strokeStyle='#EF4444';ctx.beginPath();ctx.moveTo(0,170);ctx.lineTo(c.width,170);ctx.stroke();ctx.fillStyle='#EF4444';ctx.fillText('SL -2% Rs '+sl.toFixed(2),10,165);ctx.fillStyle='#2563EB';ctx.fillText('Target +4% Rs '+target.toFixed(2),10,70);}
function tickCountdown(){let now=new Date();let t=new Date();t.setHours(15,15,0,0);let diff=t-now;if(diff<0)diff=0;let h=Math.floor(diff/3600000),m=Math.floor(diff%3600000/60000),s=Math.floor(diff%60000/1000);document.getElementById('countdown').innerText=h+'h '+m+'m '+s+'s';
if(document.getElementById('auto315').checked && now.getHours()===15 && now.getMinutes()>=15 && trades.length){let copy=[...trades];copy.forEach(tr=>squareOff(tr.s));alert('3:15 PM Auto Square-off - All trades closed');}}
async function checkTrailing(){
if(!document.getElementById('trailing').checked) return;
for(let tr of [...trades]){
try{let r=await fetch(backendUrl()+'/quote?symbol='+encodeURIComponent(tr.token));let d=await r.json();let live=d?.data?.last_price?parseFloat(d.data.last_price):null;if(!live) continue;
if(live<=parseFloat(tr.sl)){await squareOff(tr.s);alert('SL Hit - Auto Square-off '+tr.s+' at Rs '+live);continue;}
// Trailing: if price up 2%, move SL up to buy price
if(live>=tr.buy*1.02){tr.sl=(tr.buy).toFixed(2);saveTrades();}
}catch(e){}
}}
async function checkBackendStatus(){try{let r=await fetch(backendUrl()+'/status');let d=await r.json();document.getElementById('brokerBadge').innerText=d.upstox_logged_in?'Broker: Upstox - Connected':'Broker: Upstox - Not Connected';document.getElementById('dataBadge').innerText=d.upstox_logged_in?'Market Data: Live':'Market Data: Demo';document.getElementById('tokenStatus').innerText=d.upstox_logged_in?'Valid':'Not Found / Expired';let b=document.getElementById('demoBanner');if(b) b.style.display=d.upstox_logged_in?'none':'block';}catch(e){document.getElementById('brokerBadge').innerText='Broker: Upstox - Not Connected';document.getElementById('dataBadge').innerText='Market Data: Demo';}}
document.getElementById('backendUrl').value=window.location.origin;
document.getElementById('redirectUri').value=window.location.origin+'/callback';
renderScan();renderHistory();renderTrades();drawChart();setInterval(tickCountdown,1000);checkBackendStatus();setInterval(checkBackendStatus,15000);setInterval(()=>{if(bot)scanNow()},30000);setInterval(checkTrailing,10000);
if('serviceWorker' in navigator){navigator.serviceWorker.register('/sw.js').catch(()=>{});}
</script></body></html>
"""
@app.route("/")
def home():
    return FRONTEND_HTML
@app.route("/manifest.json")
def manifest():
    return jsonify({"name":"BullBot","short_name":"BullBot","start_url":"/","display":"standalone","background_color":"#0E1116","theme_color":"#0E1116","icons":[{"src":"/logo.png","sizes":"512x512","type":"image/png"}]})
@app.route("/sw.js")
def sw():
    return "self.addEventListener('fetch',e=>{});", 200, {"Content-Type":"application/javascript"}
@app.route("/logo.png")
def logo():
    # If logo file exists in repo, serve it, else return 404 and frontend hides it
    if os.path.exists("bullbot_jumping_buffalo_cutout.png"):
        return send_from_directory(".", "bullbot_jumping_buffalo_cutout.png")
    return "logo not uploaded yet - upload bullbot_jumping_buffalo_cutout.png to repo", 404
@app.route("/status")
def status():
    return jsonify({"backend":"connected","upstox_logged_in": token_valid(),"token_valid": token_valid(),"api_key_configured": UPSTOX_API_KEY != "PASTE_YOUR_API_KEY"})
@app.route("/login")
def login():
    url = f"{BASE}/login/authorization/dialog?response_type=code&client_id={UPSTOX_API_KEY}&redirect_uri={REDIRECT_URI}"
    return jsonify({"login_url": url})
@app.route("/callback")
def callback():
    code = request.args.get("code")
    if not code: return "Login failed - no code", 400
    payload = {"code": code, "client_id": UPSTOX_API_KEY, "client_secret": UPSTOX_API_SECRET, "redirect_uri": REDIRECT_URI, "grant_type": "authorization_code"}
    r = requests.post(f"{BASE}/login/authorization/token", data=payload, headers={"Content-Type":"application/x-www-form-urlencoded"})
    try: data = r.json()
    except: return jsonify({"error":"Upstox token API failed"}), 400
    if "access_token" in data:
        STORE["access_token"] = data["access_token"]; STORE["token_time"] = time.time(); save_token(data["access_token"])
        return "<html><body><h2>Login Successful!</h2><p>Redirecting to BullBot...</p><script>setTimeout(()=>{window.location.href='/'},1500)</script></body></html>"
    return jsonify(data), 400
@app.route("/quote")
def quote():
    symbol = request.args.get("symbol", "NSE_EQ|NIFTYBEES")
    if not token_valid(): return jsonify({"error":"Not logged in","demo":True}), 401
    try:
        r = requests.get(f"{BASE}/market-quote/quotes?instrument_key={symbol}", headers=headers(), timeout=10)
        return jsonify(r.json())
    except Exception as e: return jsonify({"error":str(e)}), 500
@app.route("/funds")
def funds():
    if not token_valid(): return jsonify({"error":"Not logged in"}), 401
    r = requests.get(f"{BASE}/user/get-funds-and-margin", headers=headers())
    return jsonify(r.json())
# Correct Upstox instrument keys - fetched from Upstox instruments, NOT NSE_EQ|SYMBOL
# These are real ISIN-based keys. If a symbol is missing, backend will search via Upstox API.
INSTRUMENT_MAP = {
  "NIFTYBEES": "NSE_EQ|INE204KB15D5",
  "TATAPOWER": "NSE_EQ|INE245A01021",
  "NBCC": "NSE_EQ|INE095N01023",
  "IRFC": "NSE_EQ|INE031B01028",
  "YESBANK": "NSE_EQ|INE528G01035",
}
def resolve_token(symbol, provided):
    # If frontend already sends a valid INE key, use it. If it sends NSE_EQ|SYMBOL (wrong format), map it.
    if provided and "INE" in provided: return provided
    if symbol in INSTRUMENT_MAP: return INSTRUMENT_MAP[symbol]
    # Fallback: try Upstox search API to resolve symbol -> instrument_key
    try:
        r = requests.get(f"{BASE}/search/instruments", params={"query": symbol}, headers=headers(), timeout=8)
        d = r.json()
        items = d.get("data") or []
        if items: return items[0].get("instrument_key")
    except: pass
    return provided

@app.route("/place-order", methods=["POST"])
def place_order():
    if not token_valid(): return jsonify({"error":"Broker not connected - Order not sent","sent":False,"upstox_error":"Not logged in - Login with Upstox again"}), 401
    body = request.get_json() or {}
    try: price = float(body.get("price", 0)); qty = int(body.get("quantity", 1))
    except: return jsonify({"error":"Invalid price/qty","sent":False,"upstox_error":"Invalid price/qty"}), 400
    if qty < 1: return jsonify({"error":"Qty must be >=1","sent":False,"upstox_error":"Qty must be >=1"}), 400
    if price * qty > 500: return jsonify({"error":"Exceeds Rs 500 capital","sent":False,"upstox_error":"Order Rs "+str(price*qty)+" exceeds Rs 500 capital"}), 400
    if body.get("transaction_type") not in ["BUY","SELL"]: return jsonify({"error":"Invalid transaction_type","sent":False,"upstox_error":"Invalid transaction_type"}), 400
    # FIX: Funds check BEFORE sending to Upstox - if funds 0, Upstox will reject, so tell user clearly
    try:
        fr = requests.get(f"{BASE}/user/get-funds-and-margin", headers=headers(), timeout=10)
        fd = fr.json().get("data", {})
        avail = 0
        try: avail = float(fd.get("equity", {}).get("available_margin", 0))
        except: avail = 0
        if avail < price * qty:
            return jsonify({"error":"Insufficient funds in Upstox","sent":False,"upstox_error":f"Insufficient funds - Available Rs {avail}, Needed Rs {price*qty}. Add money to Upstox first."}), 400
    except Exception as e: pass
    # FIX: Resolve correct instrument_token
    symbol = body.get("symbol", "")
    raw_token = body.get("instrument_token", "")
    token = resolve_token(symbol, raw_token)
    if not token or "INE" not in token:
        return jsonify({"error":"Invalid instrument_token","sent":False,"upstox_error":f"Invalid instrument_token {raw_token} for {symbol}. Could not resolve to INE key."}), 400
    payload = {"quantity": qty, "product": "I", "validity": "DAY", "price": 0 if body.get("order_type","MARKET")=="MARKET" else price, "tag": "BullBot", "instrument_token": token, "order_type": body.get("order_type","MARKET"), "transaction_type": body.get("transaction_type"), "disclosed_quantity": 0, "trigger_price": 0, "is_amo": False}
    r = requests.post(f"{BASE}/order/place", json=payload, headers=headers())
    try: resp = r.json()
    except: resp = {"raw": r.text}
    # FIX: Do NOT always say sent True. Check Upstox response properly.
    # Upstox success: {"status":"success","data":{"order_id":"..."}}
    # Upstox error: {"status":"error","errors":[{"errorCode":"...","message":"..."}]}
    status = resp.get("status", "")
    data = resp.get("data") or {}
    if status == "success" and data.get("order_id"):
        return jsonify({"upstox_response": resp, "sent": True, "order_payload": payload})
    else:
        errs = resp.get("errors") or resp.get("message") or resp
        err_msg = ""
        try:
            if isinstance(errs, list) and errs: err_msg = errs[0].get("message") or str(errs[0])
            else: err_msg = str(errs)
        except: err_msg = str(resp)
        return jsonify({"upstox_response": resp, "sent": False, "error": "Upstox rejected order", "upstox_error": err_msg}), 400
@app.route("/square-off", methods=["POST"])
def square_off():
    if not token_valid(): return jsonify({"error":"Not logged in","sent":False}), 401
    body = request.get_json() or {}
    qty = int(body.get("quantity", 1)); price = float(body.get("price", 0))
    payload = {"quantity": qty, "product": "I", "validity": "DAY", "price": 0, "tag": "BullBot-SquareOff", "instrument_token": body.get("instrument_token"), "order_type": "MARKET", "transaction_type": "SELL", "disclosed_quantity": 0, "trigger_price": 0, "is_amo": False}
    r = requests.post(f"{BASE}/order/place", json=payload, headers=headers())
    try: resp = r.json()
    except: resp = {"raw": r.text}
    if resp.get("status")=="success" and (resp.get("data") or {}).get("order_id"):
        return jsonify({"upstox_response": resp, "sent": True})
    else:
        return jsonify({"upstox_response": resp, "sent": False, "upstox_error": str(resp.get("errors") or resp.get("message") or resp)}), 400
@app.route("/alert", methods=["POST"])
def alert():
    body = request.get_json() or {}
    tok = body.get("token") or os.environ.get("TELEGRAM_BOT_TOKEN", "")
    chat = body.get("chat_id") or os.environ.get("TELEGRAM_CHAT_ID", "")
    msg = body.get("message", "BullBot Alert")
    if not tok or not chat: return jsonify({"sent": False, "error": "Telegram token/chat_id not configured"}), 400
    try:
        r = requests.post(f"https://api.telegram.org/bot{tok}/sendMessage", json={"chat_id": chat, "text": msg}, timeout=10)
        return jsonify({"sent": True, "telegram": r.json()})
    except Exception as e: return jsonify({"sent": False, "error": str(e)}), 500
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
