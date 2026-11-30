# BullBot - Upstox Real Trading Bot

BullBot is a real Upstox-powered trading bot with 5 AI agents - Scanner, Predictor, Bear vs Bull, News Sentiment & Executor. Built for intraday trading with Rs 500 capital, max 3 trades, 2% auto stop-loss, trailing SL and 3:15 PM auto square-off. Works as Web + Installable Mobile App (PWA).

## Features
- 5 Agents: Scanner, Predictor, Bear vs Bull, News Sentiment, Executor
- Capital Rs 500, Max 3 trades
- 2% Auto SL, Trailing SL, 3:15 PM Auto Square-off
- Login with Upstox - OAuth 2.0
- PIN + Fingerprint Lock
- Telegram Alerts
- Live Chart, Backtest, Daily Report
- Web + Mobile Installable (PWA) - Jumping Buffalo Logo

## Quick Start - Local
```bash
pip install -r requirements.txt
python BullBot_Upstox_Real.py
```
Open: http://localhost:5000

## Deploy on Render - Free
1. Go to render.com > New Web Service
2. Connect this repo: https://github.com/divakarpandey07/BullBot-upstox
3. Build Command: pip install -r requirements.txt
4. Start Command: gunicorn BullBot_Upstox_Real:app
5. Add Env Vars:
   - UPSTOX_API_KEY = your key
   - UPSTOX_API_SECRET = your secret
   - UPSTOX_REDIRECT_URI = https://your-app.onrender.com/callback
6. Deploy

## Upstox Setup
1. Go to upstox.com/developer, Create App, copy API Key + Secret
2. Set Redirect URI in Upstox Console to your Render URL + /callback
   Example: https://bullbot-upstox.onrender.com/callback
3. Open app, enter keys + Backend URL, click Test Backend
4. Click Login with Upstox, login on Upstox official site only
5. Dashboard should show: Broker Connected, Market Data Live

## Important
- Access token expires daily. Login every morning.
- Never enter Upstox password inside this app, only on upstox.com
- Without backend + login, app runs on Demo Data. This is intentional to avoid fake REAL.
- Start with 1 trade, then increase to 3.

## Files
- BullBot_Upstox_Real.py - Single file Backend + Frontend
- requirements.txt, Procfile, render.yaml - Deploy files
