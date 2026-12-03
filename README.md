# BullBot - Real Upstox Trading Application

BullBot is a real, working trading application connected to Upstox API v2.
It is not a demo, paper trading, or simulation application. Every Buy and Sell order
is sent to Upstox through the official API. Only a real Upstox `order_id` is shown in
the trade history. If Upstox rejects an order, no trade is added.

Live Application: https://bullbot-upstox.onrender.com/
Repository: https://github.com/divakarpandey07/BullBot-upstox

---

## 1. Overview

BullBot helps you trade in the Indian stock market with a small capital of Rs 500,
using a simple bullish-only intraday strategy.

Key points:
- Live market quotes directly from Upstox. No dummy or hardcoded prices.
- Scanner checks 5 stocks and displays live price, live change, and signal.
- Bullish-only execution. Bearish stocks are blocked automatically.
- Real order placement to Upstox with real Order ID verification.
- Stop Loss at 2 percent and Trailing Stop Loss.
- Automatic square-off at 3:15 PM.
- Capital protection. Rs 500 is split equally across maximum trades.
- Trade history contains only real Upstox Order IDs.
- Telegram alerts, PIN lock, and biometric lock.
- Installable as a mobile web application (PWA) with a buffalo logo.

---

## 2. Features

### 2.1 Five Agents

| Agent | Responsibility |
| :--- | :--- |
| Scanner Agent | Fetches live quotes for NIFTYBEES, TATAPOWER, NBCC, IRFC, and YESBANK from Upstox. |
| Predictor Agent | Calculates confidence from the live bullish percentage. |
| Bear and Bull Agent | Displays live Bull versus Bear percentage based on live change. |
| News and Sentiment Agent | Displays market mood as Positive, Neutral, or Negative, calculated only from live price change. |
| Trade Executor Agent | Sends real BUY and SELL orders to Upstox and verifies the real Order ID. |

### 2.2 Live Scanner

- Click `Scan Now` to fetch live prices.
- Without login, no price is displayed. The application does not use any dummy price.
- A stock is shown as `Strong Bullish` only when its live change is greater than 0.5 percent.
- Buy is allowed only when the stock is bullish and its price is within the per-trade capital.

### 2.3 Real Order Execution

The flow for every Buy order is:

1. The frontend checks login status with `/status`.
2. The frontend checks live price, bullish signal, and per-trade capital.
3. The backend checks Upstox funds with `/user/get-funds-and-margin`.
4. If funds are less than the order value, the order is blocked with the message `Insufficient funds`.
5. The backend resolves the correct Upstox instrument key, for example `NSE_EQ|INF204KB14I2` for NIFTYBEES.
6. The backend sends the order to `POST /v2/order/place`.
7. The backend checks the Upstox response. Only if `status` is `success` and `order_id` exists, it returns `sent: true`.
8. The frontend adds the trade only after receiving a real Order ID.

If Upstox rejects the order, the frontend displays the exact Upstox error message and no trade is added. No fake Order ID is ever created.

### 2.4 Capital Management - Rs 500 Rule

Total capital is Rs 500. It is split equally based on the Maximum Trades setting.

| Maximum Trades | Per-Trade Capital |
| :--- | :--- |
| 1 | Rs 500 |
| 2 | Rs 250 |
| 3 | Rs 166 |

Example: If Maximum Trades is 3 and the NIFTYBEES price is Rs 242, Buy is blocked because Rs 242 is greater than Rs 166 per-trade capital. You must either select Maximum Trades as 1 or select a lower-priced stock such as YESBANK.

Quantity is calculated as: `quantity = floor(per-trade capital / live price)`

### 2.5 Stop Loss and Trailing Stop Loss

- Initial Stop Loss is 2 percent below the Buy Price. Example: Buy at Rs 100, Stop Loss is Rs 98.
- The application checks the live price every 10 seconds.
- If the live price falls to or below the Stop Loss, it automatically places a real SELL order to Upstox to square off.
- Trailing Stop Loss: If the live price rises 2 percent above the Buy Price, the Stop Loss moves up to the Buy Price, so the trade becomes risk-free.
- Stop Loss is enforced by live price monitoring and real square-off orders.

### 2.6 Automatic Square-off at 3:15 PM

- If `3:15 PM Auto Square-off` is ON, all open trades are squared off at 3:15 PM.
- It runs only once per day. A date flag prevents it from running repeatedly.
- Square-off also uses the real Upstox order API and is verified in the same way as Buy.

### 2.7 Live Chart

- The chart displays only real scanned prices.
- Before the first scan, it displays `No live history yet - Click Scan Now`.
- No random or demo chart data is used.

### 2.8 Alerts, PIN, and Biometric

- Telegram Alerts: Enter Telegram Bot Token and Chat ID to receive Buy and Square-off alerts.
- PIN Lock: A 4-digit PIN is stored as a SHA-256 hash, not as plain text.
- Biometric: Uses the device biometric prompt. The application never receives your fingerprint. It only receives Yes or No from the device.

---

## 3. Project Structure

| File | Purpose |
| :--- | :--- |
| `BullBot_Upstox_Real.py` | Backend (Flask) and Frontend (HTML and JavaScript) in one file. |
| `requirements.txt` | Python dependencies: Flask, requests, gunicorn. |
| `Procfile` | Start command for production: `gunicorn BullBot_Upstox_Real:app`. |
| `render.yaml` | Render deployment configuration. |
| `.gitignore` | Prevents `token.json` and secrets from going to GitHub. |
| `bullbot_jumping_buffalo_cutout.png` | Application logo and PWA icon. |
| `README.md` | This file. |

---

## 4. Prerequisites

Before deployment, you need:

1. An Upstox Demat and Trading account.
2. An Upstox Developer Application created at https://account.upstox.com/developer/apps
3. A GitHub account.
4. A Render account. The free plan is sufficient.
5. Rs 500 funds in your Upstox account for live trading.

You do not need to enter your Upstox password or API Secret inside this application. Login happens only on the official Upstox login page.

---

## 5. Upstox Developer Application Setup

1. Open the Upstox Developer Console and create a new application.
2. Set the Redirect URI exactly to:
   ```
   https://bullbot-upstox.onrender.com/callback
   ```
   Do not add a trailing slash `/` at the end. It must match exactly.
3. Copy the API Key and API Secret. Keep the Secret private. Never share it in chat or screenshots.
4. Use the same Redirect URI in the Render Environment Variables.

---

## 6. Deployment on Render

### Step 1 - Upload to GitHub

Upload all files from this project to your GitHub repository. Do not rename any file.
`BullBot_Upstox_Real.py` must keep the exact same name, because `Procfile` and `render.yaml` refer to it.

If GitHub asks to replace an existing file, click Replace. Do not create a file named `BullBot_Upstox_Real (1).py`.

### Step 2 - Create Web Service on Render

1. Open Render Dashboard, select New, then Web Service.
2. Select your `BullBot-upstox` repository.
3. Render will automatically read `render.yaml`:
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `gunicorn BullBot_Upstox_Real:app --bind 0.0.0.0:$PORT`
4. In Environment Variables, add:
   - `UPSTOX_API_KEY` = Your Upstox API Key
   - `UPSTOX_API_SECRET` = Your Upstox API Secret
   - `UPSTOX_REDIRECT_URI` = `https://bullbot-upstox.onrender.com/callback`
   - `PYTHON_VERSION` = `3.11.0`
5. Click Deploy. Wait 1 to 2 minutes for the build to finish.

### Step 3 - Verify Backend

Open in your browser:
```
https://bullbot-upstox.onrender.com/status
```
You should see:
```json
{"backend":"connected","upstox_logged_in":false}
```
`upstox_logged_in: false` before login is normal. After login it becomes `true`.

---

## 7. How to Use Daily

### First Time

1. Open https://bullbot-upstox.onrender.com/
2. Click `Login with Upstox`. It opens the official Upstox login page in a new tab. Login there. Never enter your password inside BullBot.
3. After login, you will see `Login Successful!` and it will redirect back to BullBot.
4. Click `Load Funds` to check your Upstox funds.
5. Add Rs 500 to Upstox if funds are 0. Without funds, Upstox will reject every order with `Insufficient Funds`.

### Every Trading Day

1. Open the application and check `Broker: Upstox - Connected`. If it shows Not Connected, click `Login with Upstox` again. The Upstox token expires daily.
2. Set Maximum Trades to 1, 2, or 3.
3. Keep Auto Execute ON if you want real orders. If it is OFF, the application will only show signals and will not send orders.
4. Click `Scan Now` to load live prices.
5. Click `Buy` on a bullish stock within your per-trade capital.
6. Check the order in the Upstox Pro Application under Orders. The same Order ID must appear in both BullBot and Upstox Pro.
7. To exit early, click `Square Off`. To hold, the application will automatically square off at 3:15 PM.

---

## 8. Trading Rules Summary

- Capital: Rs 500 total
- Strategy: Bullish Only. Bearish stocks are blocked.
- Stop Loss: 2 percent below Buy Price
- Maximum Trades: 1 to 3, capital split equally
- Product Type: Intraday (I), Validity: DAY
- Order Type: MARKET
- Automatic Square-off: 3:15 PM, once per day
- Funds Check: Before every order, funds are verified with Upstox

---

## 9. Security

- Never share your Upstox password, API Secret, or access token with anyone, including in screenshots or chat.
- `token.json` contains your live Upstox access token. It is listed in `.gitignore` so it never goes to GitHub.
- If you ever upload `token.json` by mistake, immediately logout from Upstox and login again to invalidate the old token.
- This application never stores your Upstox password. Login happens only on `api.upstox.com`.
- PIN is stored as a SHA-256 hash in browser local storage, not as plain text.

---

## 10. Troubleshooting

### Backend Sleeping or Not Connected
The Render free plan sleeps after inactivity. Open the backend URL once, wait 30 seconds, then try again from the application.

### Login Shows Not Connected After Login
The Upstox token expires daily at 3:30 AM. Click `Login with Upstox` again. Also check that the Redirect URI in the Upstox Developer Application and in the Render Environment Variables are exactly the same.

### Order Failed - Insufficient Funds
This means your Upstox funds are less than the order value. Add money to Upstox. This is a real Upstox rejection, not an application bug.

### Order Failed - Invalid Instrument Token
This means the instrument key is wrong. In this version, instrument keys are verified ISINs:
- NIFTYBEES: `NSE_EQ|INF204KB14I2`
- TATAPOWER: `NSE_EQ|INE245A01021`
- NBCC: `NSE_EQ|INE095N01031`
- IRFC: `NSE_EQ|INE053F01010`
- YESBANK: `NSE_EQ|INE528G01035`

### Scan Shows No Live Price
You are not logged in, or the backend is sleeping. Login again, then click `Scan Now`.

### Square-off Failed
Upstox rejected the SELL order. The trade remains active. Check the error message displayed, check funds and market hours, then try Square Off again.

### Logo Not Showing
Upload `bullbot_jumping_buffalo_cutout.png` to the repository root with the exact same name. The application has a fallback SVG logo, so the icon will never be blank.

---

## 11. Disclaimer

Trading in the stock market involves risk. BullBot is a tool that executes your trades through Upstox based on the rules you set. It does not guarantee profit. Start with small capital (Rs 500) and trade only with money you can afford to lose. Always verify every order in the Upstox Pro Application.

---

## 12. License

This project is for personal use. You are free to use and modify it for your own trading.
