# BullBot Upstox REAL - FINAL FIX - No Dummy, No Fake
# Verified ISINs (searched): NIFTYBEES INF204KB14I2, TATAPOWER INE245A01021, NBCC INE095N01031, IRFC INE053F01010, YESBANK INE528G01035
# Run: pip install flask requests
#      python BullBot_Upstox_Real.py
import os, time, json
from flask import Flask, request, jsonify, send_from_directory
import requests
app = Flask(__name__)
UPSTOX_API_KEY = os.environ.get("UPSTOX_API_KEY", "")
UPSTOX_API_SECRET = os.environ.get("UPSTOX_API_SECRET", "")
REDIRECT_URI = os.environ.get("UPSTOX_REDIRECT_URI", "https://bullbot-upstox.onrender.com/callback")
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
    try: json.dump({"access_token": tok, "token_time": time.time()}, open(TOKEN_FILE, "w"))
    except: pass
load_token()
def token_valid():
    if not STORE["access_token"]: return False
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
INSTRUMENT_MAP = {
  "NIFTYBEES": "NSE_EQ|INF204KB14I2",
  "TATAPOWER": "NSE_EQ|INE245A01021",
  "NBCC": "NSE_EQ|INE095N01031",
  "IRFC": "NSE_EQ|INE053F01010",
  "YESBANK": "NSE_EQ|INE528G01035",
}
def resolve_token(symbol, provided):
    # If provided is old wrong format NSE_EQ|SYMBOL -> map to correct INE/INF key
    if provided == f"NSE_EQ|{symbol}":
        return INSTRUMENT_MAP.get(symbol, provided)
    # If provided already has a real ISIN part (INF/INE + 10 chars) -> use it
    if provided and "|" in provided:
        tail = provided.split("|",1)[1]
        if (tail.startswith("INE") or tail.startswith("INF")) and len(tail) >= 11:
            return provided
    if symbol in INSTRUMENT_MAP: return INSTRUMENT_MAP[symbol]
    return provided
def parse_quote(upstox_json, instrument_key):
    # Upstox returns: {"status":"success","data":{"NSE_EQ|INE...":{"last_price":..,"change":..}}}
    try:
        data = upstox_json.get("data") or {}
        if isinstance(data, dict) and instrument_key in data:
            q = data[instrument_key]
            return {"last_price": q.get("last_price"), "change": q.get("change"), "percent_change": q.get("percent_change") or q.get("change_percent"), "raw": q}
        if isinstance(data, dict) and "last_price" in data:
            return {"last_price": data.get("last_price"), "change": data.get("change"), "percent_change": data.get("percent_change"), "raw": data}
    except: pass
    return {"last_price": None, "raw": upstox_json}
FRONTEND_HTML = """<!DOCTYPE html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#0E1116"><meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-capable" content="yes">
<link rel="manifest" href="/manifest.json"><link rel="apple-touch-icon" href="/logo.png"><link rel="icon" href="/logo.png">
<title>BullBot - Upstox Real</title>
<style>body{margin:0;font-family:Inter,Arial;background:#0E1116;color:#fff}.top{background:#151A21;padding:14px 18px;display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #2A2F37}.card{background:#151A21;border:1px solid #2A2F37;border-radius:12px;padding:16px;margin:14px}.btn-green{background:#22C55E;color:#000;border:0;padding:10px 16px;border-radius:8px;font-weight:700;cursor:pointer}.btn-dark{background:#222;border:1px solid #444;color:#fff;padding:8px 12px;border-radius:8px;cursor:pointer}input,select{background:#0E1116;color:#fff;border:1px solid #333;padding:8px;border-radius:8px;width:100%;box-sizing:border-box}table{width:100%;border-collapse:collapse}td,th{padding:8px;border-bottom:1px solid #2A2F37;text-align:left;font-size:14px}.green{color:#22C55E}.red{color:#EF4444}.small{color:#9CA3AF;font-size:12px}.grid{display:grid;grid-template-columns:1fr 1fr;gap:12px}@media(max-width:700px){.grid{grid-template-columns:1fr}}</style></head>
<body><div class="top"><div><b>🐃 BullBot</b> <span class="small">Upstox Real - No Demo Orders</span></div><div><span id="brokerBadge">Broker: Checking...</span> | <span id="dataBadge">Market Data: Checking...</span></div></div>
<div class="card"><h3>Broker Login</h3><p class="small">Login sirf Upstox ke official page pe hoga. Password is app me kabhi mat dalo.</p><label>Backend URL</label><input id="backendUrl" placeholder="https://bullbot-upstox.onrender.com"><label style="margin-top:8px;display:block">Redirect URI (Upstox Developer App me yahi hona chahiye)</label><input id="redirectUri" readonly><div style="display:flex;gap:8px;margin-top:10px"><button class="btn-green" onclick="loginUpstox()">Login with Upstox</button><button class="btn-dark" onclick="testBackend()">Test Backend</button><button class="btn-dark" onclick="loadFunds()">Load Funds</button></div><p id="setupMsg" class="small"></p><p>Funds: <b id="funds">Login ke baad Load Funds dabao</b></p></div>
<div class="card"><h3>Scanner - Live Only</h3><p id="scannerStatus" class="small">Login karo, fir Scan Now dabao. Bina login ke koi price nahi dikhega - koi dummy price nahi hai.</p><button class="btn-green" onclick="scanNow()">Scan Now - Live Quotes</button><label style="margin-top:10px;display:block">Max Trades (Capital Rs 500 ko barabar baata jayega)</label><select id="maxTrades"><option value="1">1 Trade - Rs 500 per trade</option><option value="2">2 Trades - Rs 250 per trade</option><option value="3" selected>3 Trades - Rs 166 per trade</option></select><label style="margin-top:8px;display:block"><input type="checkbox" id="autoExecute" checked style="width:auto"> Auto Execute - ON hone par hi real order jayega</label><label><input type="checkbox" id="trailing" checked style="width:auto"> Trailing SL ON</label><label><input type="checkbox" id="auto315" checked style="width:auto"> 3:15 PM Auto Square-off ON</label><p>3:15 tak bacha time: <b id="countdown">-</b></p><table><thead><tr><th>Stock</th><th>Live Price</th><th>Change</th><th>Signal</th><th>Action</th></tr></thead><tbody id="scanBody"><tr><td colspan="5" class="small">Scan Now dabao - Live price yaha aayega</td></tr></tbody></table></div>
<div class="grid"><div class="card"><h3>Agents</h3><p>Scanner: <span id="scannerAgent">Waiting for Scan</span></p><p>Predictor: <span id="predictorStatus">Waiting for Scan</span></p><p>Bear / Bull: <span id="bearBullStatus">Waiting for Scan</span></p><p>News / Sentiment: <span id="newsStatus">Live price se hi mood banta hai, bina price ke koi mood nahi</span></p><p>Executor: <span id="executorStatus">Ready - No order sent yet</span></p></div>
<div class="card"><h3>Live Chart - NIFTYBEES</h3><p class="small" id="chartSource">No live data yet - Scan Now dabao</p><canvas id="chart" width="520" height="200" style="width:100%;background:#0E1116;border-radius:8px"></canvas></div></div>
<div class="card"><h3>Active Trades - Real Orders Only</h3><div id="activeTrades"><p class="small">No active trade.</p></div><h3>History - Sirf Real Upstox Order ID wale</h3><table><thead><tr><th>Time</th><th>Stock</th><th>Buy</th><th>Sell</th><th>P&L</th><th>Order ID</th></tr></thead><tbody id="history"></tbody></table><p class="small">Wins: <span id="wins">0</span> | Net P&L: Rs <span id="netPnl">0</span></p></div>
<div class="card"><h3>Alerts + PIN</h3><label>Telegram Bot Token</label><input id="tgToken" placeholder="Telegram token yaha - khali hai to alert nahi jayega"><label>Telegram Chat ID</label><input id="tgChat" placeholder="Chat ID"><button class="btn-dark" onclick="testAlert()" style="margin-top:8px">Test Alert</button><p id="alertMsg" class="small"></p><label style="margin-top:10px;display:block">Set 4-digit PIN</label><input id="pinSet" maxlength="4" placeholder="4 digit"><button class="btn-dark" onclick="setPin()" style="margin-top:8px">Set PIN</button><button class="btn-dark" onclick="tryFingerprint()" style="margin-top:8px">Fingerprint / Biometric</button><p id="bioMsg" class="small"></p></div>
<script>
let bot=false, trades=JSON.parse(localStorage.getItem('bullbot_trades')||'[]'), history=JSON.parse(localStorage.getItem('bullbot_history')||'[]');
trades=trades.filter(t=>t.orderId && !String(t.orderId).startsWith('ORD-'));
history=history.filter(h=>h.orderId && !String(h.orderId).startsWith('ORD-'));
let priceHistory=[], squaredOffDate='';
let stocks=[
{s:'NIFTYBEES',token:'NSE_EQ|INF204KB14I2',p:null,c:null},
{s:'TATAPOWER',token:'NSE_EQ|INE245A01021',p:null,c:null},
{s:'NBCC',token:'NSE_EQ|INE095N01031',p:null,c:null},
{s:'IRFC',token:'NSE_EQ|INE053F01010',p:null,c:null},
{s:'YESBANK',token:'NSE_EQ|INE528G01035',p:null,c:null}
];
function backendUrl(){let v=document.getElementById('backendUrl').value;if(v){localStorage.setItem('bullbot_backend',v);return v;}return localStorage.getItem('bullbot_backend')||window.location.origin;}
function saveTrades(){localStorage.setItem('bullbot_trades',JSON.stringify(trades));localStorage.setItem('bullbot_history',JSON.stringify(history));renderHistory();renderTrades();}
function renderHistory(){document.getElementById('history').innerHTML=history.map(h=>`<tr><td>${h.time}</td><td>${h.s}</td><td>Rs ${h.buy}</td><td>Rs ${h.sell}</td><td>Rs ${h.pnl}</td><td>${h.orderId||'-'}</td></tr>`).join('');let wins=history.filter(h=>parseFloat(h.pnl)>0).length;let net=history.reduce((a,h)=>a+parseFloat(h.pnl||0),0);document.getElementById('wins').innerText=wins;document.getElementById('netPnl').innerText=net.toFixed(2);}
function renderTrades(){document.getElementById('activeTrades').innerHTML=trades.length?trades.map(t=>`<p>${t.s} - Buy Rs ${t.buy} x ${t.qty} | SL Rs ${t.sl} | Order ${t.orderId} | <button onclick="squareOff('${t.s}')">Square Off</button></p>`).join(''):'<p class="small">No active trade.</p>';}
function renderScan(){let h='';stocks.forEach((st,i)=>{let priceTxt=st.p==null?'Login + Scan Required':('Rs '+st.p.toFixed(2));let changeTxt=st.c==null?'-':(st.c+'%');let sig=st.p==null?'No Live Data':(st.c>0.5?'Strong Bullish':(st.c>0?'Wait - Bullish Only':'Avoid - Bearish'));let maxT=parseInt(document.getElementById('maxTrades').value||3);let perTrade=(500/maxT).toFixed(0);let canBuy=st.p!=null && st.c>0 && st.p<=parseFloat(perTrade);h+=`<tr><td>${st.s}</td><td>${priceTxt}</td><td class="${(st.c||0)>=0?'green':'red'}">${changeTxt}</td><td>${sig}<br><span class="small">Per-trade Rs ${perTrade}</span></td><td>${canBuy?`<button class="btn-green" onclick="tryBuy(${i})">Buy</button>`:st.p==null?`<button class="btn-dark" onclick="scanNow()">Scan</button>`:'<span class="small">Buy Blocked</span>'}</td></tr>`;});document.getElementById('scanBody').innerHTML=h;
let live=stocks.filter(s=>s.p!=null);if(!live.length){document.getElementById('bearBullStatus').innerText='Waiting for Scan';document.getElementById('predictorStatus').innerText='Waiting for Scan';document.getElementById('newsStatus').innerText='Live price se hi mood banta hai, bina price ke koi mood nahi';document.getElementById('scannerAgent').innerText='Waiting for Scan';return;}
let bull=live.filter(s=>s.c>0).length, bullPct=Math.round(bull/live.length*100);document.getElementById('bearBullStatus').innerText=`Bull ${bullPct}% vs Bear ${100-bullPct}% - Live`;
let avg=live.reduce((a,s)=>a+parseFloat(s.c||0),0)/live.length;document.getElementById('newsStatus').innerText=`Mood: ${avg>0.3?'Positive':avg<-0.3?'Negative':'Neutral'} | Avg Live Change ${avg.toFixed(2)}%`;
document.getElementById('predictorStatus').innerText=`Confidence: ${bullPct}% | ${bullPct>=60?'Bullish Signal - Bullish Only':'Wait'}`;document.getElementById('scannerAgent').innerText='Live Scan Done';}
async function scanNow(){
document.getElementById('scannerStatus').innerText='Scanning live...';
let anyLive=false;
for(let st of stocks){
try{let r=await fetch(backendUrl()+'/quote?symbol='+encodeURIComponent(st.token)+'&symbol_name='+encodeURIComponent(st.s));let d=await r.json();
if(d && d.last_price!=null){st.p=parseFloat(d.last_price);st.c=d.percent_change!=null?parseFloat(d.percent_change).toFixed(2):(d.change!=null?parseFloat(d.change).toFixed(2):'0.00');anyLive=true;document.getElementById('chartSource').innerText='Live - Upstox';}
else{document.getElementById('chartSource').innerText='Not Logged In - Login with Upstox, fir Scan dabao';}
}catch(e){document.getElementById('chartSource').innerText='Backend Sleeping - Render URL khol ke 30 sec ruko';}
}
renderScan();drawChart();document.getElementById('scannerStatus').innerText=anyLive?('Last scan: '+new Date().toLocaleTimeString()+' | Live quotes'):'Scan failed - Login check karo';
if(stocks[0].p!=null){priceHistory.push(stocks[0].p);if(priceHistory.length>80)priceHistory.shift();}
}
async function tryBuy(i){
let maxT=parseInt(document.getElementById('maxTrades').value);
if(trades.length>=maxT){alert('Max '+maxT+' trades reached. Square off one first.');return;}
let st=stocks[i];
if(st.p==null){alert('Pehle Scan Now dabao - Bina live price ke order nahi jayega. Koi dummy price use nahi hota.');return;}
if(st.c<=0){alert('Bullish Only - This stock is bearish, Buy blocked.');return;}
let perTrade=500/maxT;
if(st.p>perTrade){alert('Capital split - Per-trade capital Rs '+perTrade.toFixed(0)+' hai. Price Rs '+st.p+' isse zyada hai, isliye Buy blocked. Max Trades 1 karke try karo ya sasta stock chuno.');return;}
if(!document.getElementById('autoExecute').checked){alert('Signal Only Mode - Signal: Buy '+st.s+' at Rs '+st.p+' | SL Rs '+(st.p*0.98).toFixed(2)+' | Order NOT sent because Auto Execute is OFF.');return;}
try{let r=await fetch(backendUrl()+'/status');let d=await r.json();if(!d.upstox_logged_in){alert('Broker not connected - Token expired or Render restarted. Click Login with Upstox again, then try Buy.');return;}}catch(e){alert('Backend not reachable - Render may be sleeping. Open backend URL once, wait 30 sec, then try again.');return;}
let qty=Math.floor(perTrade/st.p);if(qty<1){alert('Qty 0 ban rahi hai - Price per-trade capital se zyada hai.');return;}
if(qty*st.p>perTrade){alert('Order exceeds per-trade capital Rs '+perTrade.toFixed(0));return;}
document.getElementById('executorStatus').innerText='Sending order to Backend -> Upstox...';
try{
let r=await fetch(backendUrl()+'/place-order',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({symbol:st.s,instrument_token:st.token,quantity:qty,price:st.p,transaction_type:'BUY',order_type:'MARKET'})});
let d=await r.json();
if(d.sent && d.upstox_response && d.upstox_response.data && d.upstox_response.data.order_id){let orderId=d.upstox_response.data.order_id;let sl=(st.p*0.98).toFixed(2);trades.push({s:st.s,token:st.token,buy:st.p,qty,sl,orderId});saveTrades();document.getElementById('executorStatus').innerText='Order Sent - Real Order ID '+orderId+' - Upstox Pro me check karo';alert('Order Sent! Real Order ID: '+orderId+'\\nUpstox Pro > Orders me check karo.');}
else{let err=(d.upstox_error||d.error||'Upstox ne reject kiya');document.getElementById('executorStatus').innerText='Order Failed: '+err;alert('Order FAILED - Upstox ne reject kiya: '+err+'\\nTrade add nahi hua, Upstox Pro me bhi nahi dikhega.');return;}
}catch(e){alert('Order failed - Backend error: '+e);}
}
async function squareOff(sym){
let t=trades.find(x=>x.s===sym);if(!t)return;
let sellPrice=t.buy;
try{let r=await fetch(backendUrl()+'/quote?symbol='+encodeURIComponent(t.token)+'&symbol_name='+encodeURIComponent(t.s));let d=await r.json();if(d && d.last_price!=null)sellPrice=parseFloat(d.last_price);}catch(e){}
let pnl=((sellPrice-t.buy)*t.qty).toFixed(2);
try{
let sq=await fetch(backendUrl()+'/square-off',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({symbol:t.s,instrument_token:t.token,quantity:t.qty,price:sellPrice,transaction_type:'SELL'})});
let sd=await sq.json();
if(!sd.sent){alert('Square-off FAILED - Upstox ne reject kiya: '+(sd.upstox_error||sd.error||'Unknown')+'\\nTrade abhi bhi active rahega.');return;}
}catch(e){alert('Square-off failed - Backend error: '+e);return;}
history.push({s:sym,buy:t.buy.toFixed(2),sell:sellPrice.toFixed(2),pnl,orderId:t.orderId,time:new Date().toLocaleTimeString()});
trades=trades.filter(x=>x.s!==sym);saveTrades();sendAlert('BullBot Square-off: '+sym+' Sell Rs '+sellPrice+' P&L Rs '+pnl);
}
async function testBackend(){try{let r=await fetch(backendUrl()+'/status');let d=await r.json();document.getElementById('setupMsg').innerText='Backend Connected: '+JSON.stringify(d);}catch(e){document.getElementById('setupMsg').innerText='Backend Not Connected - Deploy backend first.';}}
async function loginUpstox(){try{let r=await fetch(backendUrl()+'/login');let d=await r.json();window.open(d.login_url,'_blank');document.getElementById('setupMsg').innerText='Opened Upstox official login page. Login there, never enter password in this app.';}catch(e){alert('Backend not connected. Deploy backend first.');}}
async function loadFunds(){try{let r=await fetch(backendUrl()+'/funds');let d=await r.json();document.getElementById('funds').innerText=JSON.stringify(d).slice(0,300);}catch(e){document.getElementById('funds').innerText='Not logged in';}}
async function sendAlert(msg){try{await fetch(backendUrl()+'/alert',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:msg,token:document.getElementById('tgToken').value,chat_id:document.getElementById('tgChat').value})});}catch(e){}}
async function testAlert(){await sendAlert('BullBot Test Alert - Backend working');document.getElementById('alertMsg').innerText='Test alert sent to backend. Check Telegram if token/chat_id correct.';}
async function hashPin(p){if(window.crypto && window.crypto.subtle){let enc=new TextEncoder().encode('bullbot-pin-'+p);let buf=await window.crypto.subtle.digest('SHA-256',enc);return Array.from(new Uint8Array(buf)).map(b=>b.toString(16).padStart(2,'0')).join('');}return 'pin-'+p.length;}
async function setPin(){if(document.getElementById('pinSet').value.length===4){let h=await hashPin(document.getElementById('pinSet').value);localStorage.setItem('bullbot_pin_hash',h);document.getElementById('bioMsg').innerText='PIN Set Successfully (Stored as SHA-256 Hash)';}else document.getElementById('bioMsg').innerText='Enter 4-digit PIN';}
async function tryFingerprint(){if(window.PublicKeyCredential){document.getElementById('bioMsg').innerText='Fingerprint: Phone will ask for biometric. App never sees your fingerprint, only Yes/No.';try{await navigator.credentials.get({publicKey:{challenge:new Uint8Array(32),allowCredentials:[],userVerification:'required',timeout:60000}});document.getElementById('bioMsg').innerText='Biometric Verified - Yes';}catch(e){document.getElementById('bioMsg').innerText='Biometric failed / cancelled';}}else{document.getElementById('bioMsg').innerText='Biometric not supported on this device';}}
function drawChart(){let c=document.getElementById('chart');let ctx=c.getContext('2d');ctx.clearRect(0,0,c.width,c.height);if(priceHistory.length<2){ctx.fillStyle='#9CA3AF';ctx.fillText('No live history yet - Click Scan Now',20,110);return;}ctx.strokeStyle='#22C55E';ctx.beginPath();let max=Math.max(...priceHistory),min=Math.min(...priceHistory);let range=(max-min)||1;priceHistory.forEach((p,i)=>{let x=i/(priceHistory.length-1)*c.width;let y=180-((p-min)/range*160);if(i===0)ctx.moveTo(x,y);else ctx.lineTo(x,y);});ctx.stroke();}
function tickCountdown(){let now=new Date();let t=new Date();t.setHours(15,15,0,0);let diff=t-now;if(diff<0)diff=0;let h=Math.floor(diff/3600000),m=Math.floor(diff%3600000/60000),s=Math.floor(diff%60000/1000);document.getElementById('countdown').innerText=h+'h '+m+'m '+s+'s';
let today=now.toDateString();if(document.getElementById('auto315').checked && now.getHours()===15 && now.getMinutes()>=15 && trades.length && squaredOffDate!==today){squaredOffDate=today;let copy=[...trades];copy.forEach(tr=>squareOff(tr.s));alert('3:15 PM Auto Square-off - All trades closed (Ek hi baar chalega aaj)');}}
async function checkTrailing(){
if(!document.getElementById('trailing').checked) return;
for(let tr of [...trades]){
try{let r=await fetch(backendUrl()+'/quote?symbol='+encodeURIComponent(tr.token)+'&symbol_name='+encodeURIComponent(tr.s));let d=await r.json();let live=d?.last_price!=null?parseFloat(d.last_price):null;if(!live) continue;
if(live<=parseFloat(tr.sl)){await squareOff(tr.s);alert('SL Hit - Auto Square-off '+tr.s+' at Rs '+live);continue;}
if(live>=tr.buy*1.02){let newSl=tr.buy.toFixed(2);if(parseFloat(tr.sl)<parseFloat(newSl)){tr.sl=newSl;saveTrades();}}
}catch(e){}
}}
async function checkBackendStatus(){try{let r=await fetch(backendUrl()+'/status');let d=await r.json();document.getElementById('brokerBadge').innerText=d.upstox_logged_in?'Broker: Upstox - Connected':'Broker: Upstox - Not Connected';document.getElementById('dataBadge').innerText=d.upstox_logged_in?'Market Data: Live':'Market Data: Login Required';}catch(e){document.getElementById('brokerBadge').innerText='Broker: Backend Sleeping';document.getElementById('dataBadge').innerText='Market Data: Backend Sleeping';}}
let savedBackend=localStorage.getItem('bullbot_backend')||window.location.origin;document.getElementById('backendUrl').value=savedBackend;document.getElementById('redirectUri').value=window.location.origin+'/callback';
renderScan();renderHistory();renderTrades();drawChart();setInterval(tickCountdown,1000);checkBackendStatus();setInterval(checkBackendStatus,15000);setInterval(()=>{if(bot)scanNow()},30000);setInterval(checkTrailing,10000);
if('serviceWorker' in navigator){navigator.serviceWorker.register('/sw.js').catch(()=>{});}
</script></body></html>
"""
@app.route("/")
def home(): return FRONTEND_HTML
@app.route("/manifest.json")
def manifest(): return jsonify({"name":"BullBot","short_name":"BullBot","start_url":"/","display":"standalone","background_color":"#0E1116","theme_color":"#0E1116","icons":[{"src":"/logo.png","sizes":"512x512","type":"image/png"}]})
@app.route("/sw.js")
def sw(): return "self.addEventListener('fetch',e=>{});", 200, {"Content-Type":"application/javascript"}
@app.route("/logo.png")
def logo():
    if os.path.exists("bullbot_jumping_buffalo_cutout.png"):
        return send_from_directory(".", "bullbot_jumping_buffalo_cutout.png")
    # Fallback buffalo SVG - not 404, so PWA icon never breaks. Upload real PNG to repo to replace it.
    svg = '<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512"><rect width="512" height="512" rx="80" fill="#0E1116"/><text x="256" y="300" font-size="180" text-anchor="middle">🐃</text><text x="256" y="400" font-size="48" fill="#22C55E" text-anchor="middle" font-family="Arial" font-weight="bold">BullBot</text></svg>'
    return svg, 200, {"Content-Type":"image/svg+xml"}
@app.route("/status")
def status(): return jsonify({"backend":"connected","upstox_logged_in": token_valid(),"token_valid": token_valid(),"api_key_configured": bool(UPSTOX_API_KEY)})
@app.route("/login")
def login():
    if not UPSTOX_API_KEY: return jsonify({"error":"UPSTOX_API_KEY not set in Render Env"}), 500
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
    symbol_name = request.args.get("symbol_name", "")
    raw = request.args.get("symbol", "")
    token = resolve_token(symbol_name, raw)
    if not token_valid(): return jsonify({"error":"Not logged in","demo":False}), 401
    try:
        r = requests.get(f"{BASE}/market-quote/quotes?instrument_key={token}", headers=headers(), timeout=10)
        uj = r.json()
        parsed = parse_quote(uj, token)
        if parsed.get("last_price") is None:
            return jsonify({"error":"Quote not found for "+token,"upstox_response":uj}), 400
        return jsonify({"last_price": parsed["last_price"], "change": parsed.get("change"), "percent_change": parsed.get("percent_change"), "instrument_key": token, "symbol": symbol_name})
    except Exception as e: return jsonify({"error":str(e)}), 500
@app.route("/funds")
def funds():
    if not token_valid(): return jsonify({"error":"Not logged in"}), 401
    r = requests.get(f"{BASE}/user/get-funds-and-margin", headers=headers())
    return jsonify(r.json())
def get_available_margin():
    # Returns (available, error_message). If API fails, error_message is not None - caller must block order, not assume funds exist.
    try:
        fr = requests.get(f"{BASE}/user/get-funds-and-margin", headers=headers(), timeout=10)
        fd = fr.json()
        if fd.get("status") != "success": return None, f"Funds API failed: {fd.get('errors') or fd}"
        data = fd.get("data", {})
        eq = data.get("equity", {})
        avail = eq.get("available_margin")
        if avail is None: return None, "Funds API: available_margin missing"
        return float(avail), None
    except Exception as e: return None, f"Funds API error: {e}"
@app.route("/place-order", methods=["POST"])
def place_order():
    if not token_valid(): return jsonify({"error":"Broker not connected","sent":False,"upstox_error":"Not logged in - Login with Upstox again"}), 401
    body = request.get_json() or {}
    try: price = float(body.get("price", 0)); qty = int(body.get("quantity", 1))
    except: return jsonify({"error":"Invalid price/qty","sent":False,"upstox_error":"Invalid price/qty"}), 400
    if qty < 1: return jsonify({"error":"Qty must be >=1","sent":False,"upstox_error":"Qty must be >=1"}), 400
    if price <= 0: return jsonify({"error":"Price must be >0","sent":False,"upstox_error":"Price is 0 - Scan karke live price lo, dummy price se order nahi jayega"}), 400
    if body.get("transaction_type") not in ["BUY","SELL"]: return jsonify({"error":"Invalid transaction_type","sent":False,"upstox_error":"Invalid transaction_type"}), 400
    avail, ferr = get_available_margin()
    if ferr: return jsonify({"error":"Funds check failed","sent":False,"upstox_error":ferr}), 400
    if avail < price * qty:
        return jsonify({"error":"Insufficient funds","sent":False,"upstox_error":f"Insufficient funds - Available Rs {avail}, Needed Rs {price*qty}. Add money to Upstox first."}), 400
    symbol = body.get("symbol", "")
    token = resolve_token(symbol, body.get("instrument_token", ""))
    if not token or "|" not in token or len(token.split("|",1)[1]) < 11:
        return jsonify({"error":"Invalid instrument_token","sent":False,"upstox_error":f"Invalid instrument_token for {symbol}. Could not resolve."}), 400
    payload = {"quantity": qty, "product": "I", "validity": "DAY", "price": 0 if body.get("order_type","MARKET")=="MARKET" else price, "tag": "BullBot", "instrument_token": token, "order_type": body.get("order_type","MARKET"), "transaction_type": body.get("transaction_type"), "disclosed_quantity": 0, "trigger_price": 0, "is_amo": False}
    r = requests.post(f"{BASE}/order/place", json=payload, headers=headers())
    try: resp = r.json()
    except: resp = {"raw": r.text}
    data = resp.get("data") or {}
    if resp.get("status") == "success" and data.get("order_id"):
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
    if not token_valid(): return jsonify({"error":"Not logged in","sent":False,"upstox_error":"Not logged in"}), 401
    body = request.get_json() or {}
    try: qty = int(body.get("quantity", 1)); price = float(body.get("price", 0))
    except: return jsonify({"error":"Invalid qty/price","sent":False,"upstox_error":"Invalid qty/price"}), 400
    symbol = body.get("symbol", "")
    token = resolve_token(symbol, body.get("instrument_token", ""))
    if not token or "|" not in token:
        return jsonify({"error":"Invalid instrument_token","sent":False,"upstox_error":f"Invalid instrument_token for {symbol}"}), 400
    payload = {"quantity": qty, "product": "I", "validity": "DAY", "price": 0, "tag": "BullBot-SquareOff", "instrument_token": token, "order_type": "MARKET", "transaction_type": "SELL", "disclosed_quantity": 0, "trigger_price": 0, "is_amo": False}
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
