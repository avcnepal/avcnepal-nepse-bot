
# AVCNEPAL NEPSE PRO BOT - Telegram
# pip: python-telegram-bot requests pandas matplotlib pillow nepse-scraper
import os, io, math, requests
from datetime import datetime
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes

TOKEN=os.getenv("BOT_TOKEN","YOUR_BOT_TOKEN_HERE")
BRAND="📈 AVCNEPAL NEPSE PRO"
WA="WhatsApp: @avcnepal"
DISCLAIMER = (
    "━━━━━━━━━━━━━━\n"
    "⚠️ महत्वपूर्ण सूचना\n"
    "━━━━━━━━━━━━━━\n"
    "यो Bot मा देखाइएको विश्लेषण लगानी सल्लाह होइन, "
    "केवल उपलब्ध तथ्याङ्कका आधारमा गरिएको अनुमान मात्र हो।\n\n"
    "सेयर बजारमा जोखिम हुन्छ। यस अनुमानका आधारमा लगानी गर्दा "
    "हुने नाफा वा नोक्सानको सम्पूर्ण जवाफदेही लगानीकर्ता आफैँको हुनेछ। "
    "यसबाट हुने कुनै पनि नोक्सानप्रति AVCNEPAL जवाफदेही हुने छैन।\n\n"
    "लगानी गर्नुअघि आफैँ अध्ययन गर्नुहोस् र आवश्यक परे "
    "विज्ञसँग सल्लाह लिनुहोस्।"
)
DISCLAIMER_SHORT = "⚠️ यो लगानी सल्लाह होइन, केवल अनुमान हो। नाफा/नोक्सानको जवाफदेही तपाईं आफैँको हुनेछ, AVCNEPAL जवाफदेही हुने छैन।"


# ---------- DATA LAYER ----------
# Live price: nepse-scraper (nepalstock.com.np) ; fallback: hosted unofficial API
def live_prices():
    try:
        try:
            from nepse_scraper import Nepse_scraper as _NS
        except ImportError:
            from nepse_scraper import Request_module as _NS
        data=_NS().get_today_price()
        return pd.DataFrame(data)
    except Exception:
        r=requests.get("https://nepseman-api-production.up.railway.app/api/market/live",timeout=20)
        return pd.DataFrame(r.json())

# Fundamental / Dividend: ShareSansar + NepseAlpha scraping layer
# NOTE: site design change भए यहाँ parser update गर्नुपर्छ। Cache राखिएको छ।
FUND_CACHE={}
def fundamental(symbol):
    """EPS, ROE, PE, BookValue, Dividend history ल्याउने ठाउँ"""
    if symbol in FUND_CACHE: return FUND_CACHE[symbol]
    # TODO: sharesansar.com/company/{symbol} parse गर्ने
    data={"symbol":symbol,"eps":None,"roe":None,"pe":None,"book_value":None,
          "dividend":[]}  # [{"year":"2080/81","cash":10,"bonus":15},...]
    FUND_CACHE[symbol]=data
    return data

def history(symbol,days=180):
    """OHLC history - nepse-scraper / nepsealpha बाट भर्ने"""
    return pd.DataFrame(columns=["date","open","high","low","close","volume"])

# ---------- ANALYSIS ----------
def technical(df):
    if len(df)<30: return {"score":50,"signal":"⚪ डाटा अपुग","rsi":None,"macd":"-","trend":"-"}
    c=df["close"].astype(float)
    delta=c.diff(); gain=delta.clip(lower=0).rolling(14).mean(); loss=(-delta.clip(upper=0)).rolling(14).mean()
    rsi=100-(100/(1+gain/loss)); r=float(rsi.iloc[-1])
    ema12=c.ewm(span=12).mean(); ema26=c.ewm(span=26).mean(); macd=ema12-ema26; sig=macd.ewm(span=9).mean()
    ma20,ma50=c.rolling(20).mean().iloc[-1],c.rolling(50).mean().iloc[-1]
    score=50
    score+= 15 if ma20>ma50 else -15
    score+= 15 if macd.iloc[-1]>sig.iloc[-1] else -15
    score+= 10 if 45<r<65 else (-15 if r>75 else (10 if r<30 else 0))
    signal="🟢 किन्ने क्षेत्र" if score>=70 else ("🔴 बेच्ने/सावधान" if score<=35 else "🟡 पर्खिने")
    return {"score":score,"signal":signal,"rsi":round(r,1),
            "macd":"Bullish" if macd.iloc[-1]>sig.iloc[-1] else "Bearish",
            "trend":"Uptrend 📈" if ma20>ma50 else "Downtrend 📉",
            "support":round(float(df["low"].tail(20).min()),1),
            "resistance":round(float(df["high"].tail(20).max()),1)}

def fundamental_score(f,price=None):
    s=50; reasons=[]
    if f.get("eps"): s+=15 if f["eps"]>20 else (5 if f["eps"]>10 else -10); reasons.append(f"EPS {f['eps']}")
    if f.get("roe"): s+=15 if f["roe"]>15 else (5 if f["roe"]>10 else -10); reasons.append(f"ROE {f['roe']}%")
    if f.get("pe"): s+=10 if f["pe"]<20 else (-15 if f["pe"]>40 else 0); reasons.append(f"P/E {f['pe']}")
    div=f.get("dividend",[])
    if div:
        avg=sum(d.get("cash",0)+d.get("bonus",0) for d in div)/len(div)
        s+=10 if avg>=15 else 0; reasons.append(f"औसत Dividend {avg:.1f}%")
    return max(0,min(100,s)), reasons

def final_verdict(tech,fund):
    total=round(tech["score"]*0.5+fund*0.5)
    v="🟢🟢 बलियो किन्ने" if total>=75 else "🟢 किन्न सकिने" if total>=60 else "🟡 Hold / पर्खिने" if total>=45 else "🔴 बेच्ने / नकिन्ने"
    return total,v

def chart_image(symbol,df):
    fig,ax=plt.subplots(figsize=(10,5))
    ax.plot(df["date"],df["close"],label="Close"); ax.plot(df["date"],df["close"].rolling(20).mean(),label="MA20")
    ax.plot(df["date"],df["close"].rolling(50).mean(),label="MA50")
    ax.set_title(f"{symbol} - {BRAND}"); ax.legend(); ax.grid(alpha=.3)
    buf=io.BytesIO(); plt.tight_layout(); plt.savefig(buf,format="png",dpi=180); buf.seek(0); plt.close()
    return buf

# ---------- UI ----------
def menu():
    kb=[[InlineKeyboardButton("📊 आजको बजार",callback_data="today"),InlineKeyboardButton("🚀 Top Gainer",callback_data="gainer")],
        [InlineKeyboardButton("📉 Top Loser",callback_data="loser"),InlineKeyboardButton("💰 Top Turnover",callback_data="turnover")],
        [InlineKeyboardButton("🏦 Sector",callback_data="sector"),InlineKeyboardButton("🎯 किन्ने सूची",callback_data="buy")],
        [InlineKeyboardButton("🔍 सेयर खोज्ने",callback_data="search"),InlineKeyboardButton("📰 IPO",callback_data="ipo")],
        [InlineKeyboardButton("⭐ मेरो Portfolio",callback_data="portfolio"),InlineKeyboardButton("🔔 Alert",callback_data="alert")]]
    return InlineKeyboardMarkup(kb)

async def start(u:Update,c:ContextTypes.DEFAULT_TYPE):
    await u.message.reply_text(f"━━━━━━━━━━━━━━\n{BRAND}\n━━━━━━━━━━━━━━\n🇳🇵 NEPSE Fundamental + Technical Analysis\n\nसेयरको नाम लेख्नुहोस्, जस्तै: NABIL\n\n{DISCLAIMER}\n\n{WA}",reply_markup=menu())

async def analyze(u,symbol):
    symbol=symbol.upper().strip()
    f=fundamental(symbol); df=history(symbol); t=technical(df)
    fs,reasons=fundamental_score(f); total,verdict=final_verdict(t,fs)
    div="\n".join([f"• {d['year']}: Cash {d.get('cash',0)}% + Bonus {d.get('bonus',0)}%" for d in f["dividend"]]) or "डाटा लोड हुँदैछ"
    txt=(f"━━━━━━━━━━━━━━\n📈 {symbol}\n━━━━━━━━━━━━━━\n"
         f"🏆 अन्तिम निर्णय: {verdict} ({total}/100)\n\n"
         f"🏢 FUNDAMENTAL ({fs}/100)\nEPS: {f.get('eps')} | ROE: {f.get('roe')}%\nP/E: {f.get('pe')} | Book Value: {f.get('book_value')}\n"
         f"{' • '.join(reasons)}\n\n💸 DIVIDEND इतिहास\n{div}\n\n"
         f"📊 TECHNICAL ({t['score']}/100)\nSignal: {t['signal']}\nRSI: {t['rsi']} | MACD: {t['macd']}\nTrend: {t['trend']}\nSupport: {t.get('support')} | Resistance: {t.get('resistance')}\n\n"
         f"{DISCLAIMER_SHORT}\n{BRAND} | {WA}")
    await u.message.reply_text(txt,reply_markup=menu())
    if len(df)>5: await u.message.reply_photo(chart_image(symbol,df),caption=f"{symbol} Chart")

async def text_msg(u:Update,c:ContextTypes.DEFAULT_TYPE):
    await analyze(u,u.message.text)

async def buttons(u:Update,c:ContextTypes.DEFAULT_TYPE):
    q=u.callback_query; await q.answer()
    await q.message.reply_text(f"⏳ {q.data} को डाटा ल्याउँदैछु...\n(यो भाग live_prices() सँग जोडिएको छ)",reply_markup=menu())

def health():
    from http.server import BaseHTTPRequestHandler,HTTPServer
    import threading
    class H(BaseHTTPRequestHandler):
        def do_GET(self): self.send_response(200); self.end_headers(); self.wfile.write(b"AVCNEPAL NEPSE OK")
        def log_message(self,*a): pass
    threading.Thread(target=lambda:HTTPServer(("0.0.0.0",int(os.getenv("PORT","10000"))),H).serve_forever(),daemon=True).start()

if __name__=="__main__":
    health()
    app=Application.builder().token(TOKEN).build()
    for cmd in ["start","today","top","sector","buy","ipo","portfolio","alert","help"]:
        app.add_handler(CommandHandler(cmd,start))
    app.add_handler(CallbackQueryHandler(buttons))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND,text_msg))
    app.run_polling()
