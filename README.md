# BullBot - Upstox Real Trading App

Real Upstox trading app. No demo orders, no fake Order ID. Sirf real Upstox Order ID hi History me aayega.

## Files
- BullBot_Upstox_Real.py - Backend + Frontend single file
- requirements.txt - Flask + requests + gunicorn
- Procfile - gunicorn start command
- render.yaml - Render deploy config
- .gitignore - token.json ko GitHub pe jaane se rokta hai
- bullbot_jumping_buffalo_cutout.png - Logo

## Deploy - Render
1. GitHub repo me ye saari files upload karo
2. Render > New Web Service > Repo select karo
3. Render Env Vars me dalo:
   - UPSTOX_API_KEY = tumhari Upstox Developer App ki API Key
   - UPSTOX_API_SECRET = tumhari Upstox Developer App ki API Secret
   - UPSTOX_REDIRECT_URI = https://bullbot-upstox.onrender.com/callback
4. Upstox Developer App me Redirect URI bhi yahi rakho, aakhir me / nahi
5. Deploy hone ke baad https://bullbot-upstox.onrender.com/ kholo

## Use
1. Login with Upstox dabao - Upstox ke official page pe login hoga
2. Load Funds dabao - Funds check karo
3. Upstox me 500 Rs add karo, bina funds ke order reject hoga
4. Scan Now dabao - Live price aayega
5. Buy dabao - Real order Upstox Pro > Orders me dikhega

## Rules
- Capital Rs 500, Max 3 trades me split hota hai: 1 trade=500, 2 trade=250, 3 trade=166 per trade
- Bullish Only, SL 2%, 3:15 PM Auto Square-off
- Koi dummy price nahi hai, bina login ke price nahi dikhega
- Token token.json me save hota hai, .gitignore me hai isliye GitHub pe nahi jayega
