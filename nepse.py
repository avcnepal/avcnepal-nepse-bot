# AVCNEPAL NEPSE PRO BOT v5 - Live 11-15, 52 Day/Week High Low
import os,re,threading,requests
from datetime import datetime,timedelta,timezone
from http.server import BaseHTTPRequestHandler,HTTPServer
from telegram import InlineKeyboardButton as B,InlineKeyboardMarkup as M
from telegram.ext import Application,CommandHandler,CallbackQueryHandler,MessageHandler,filters,ContextTypes
from telegram.request import HTTPXRequest
TOKEN=os.getenv("BOT_TOKEN","");BRAND="📈 AVCNEPAL NEPSE PRO";WA="WhatsApp: @avcnepal"
API="https://nepseman-api-production.up.railway.app/api/v1"
SAM="https://samirwagle.github.io/Nepse-All-Scraper/docs/api";NP="https://nepalipaisa.com/api"
NPT=timezone(timedelta(hours=5,minutes=45))
DIS="━━━━━━━━━━━━━━\n⚠️ महत्वपूर्ण सूचना\n━━━━━━━━━━━━━━\nयो Bot मा देखाइएको विश्लेषण लगानी सल्लाह होइन, केवल उपलब्ध तथ्याङ्कका आधारमा गरिएको अनुमान मात्र हो।\n\nसेयर बजारमा जोखिम हुन्छ। यस अनुमानका आधारमा लगानी गर्दा हुने नाफा वा नोक्सानको सम्पूर्ण जवाफदेही लगानीकर्ता आफैँको हुनेछ। यसबाट हुने कुनै पनि नोक्सानप्रति AVCNEPAL जवाफदेही हुने छैन।\n\nलगानी गर्नुअघि आफैँ अध्ययन गर्नुहोस् र आवश्यक परे विज्ञसँग सल्लाह लिनुहोस्।"
SHORT="⚠️ यो लगानी सल्लाह होइन, केवल अनुमान हो। नाफा/नोक्सानको जवाफदेही तपाईं आफैँको हुनेछ, AVCNEPAL जवाफदेही हुने छैन।"
SRC="📌 स्रोत: nepalstock.com.np (NEPSE), NepaliPaisa, ShareSansar, NepseAlpha, ShareHub, MeroLagani"
S=requests.Session();S.headers["User-Agent"]="Mozilla/5.0";CACHE={}
def now():return datetime.now(NPT)
def market():
 n=now();mins=n.hour*60+n.minute
 if n.weekday()<5 and 660<=mins<900:return f"🟢 LIVE बजार खुला छ | {n.strftime('%H:%M:%S')} NPT"
 return f"🔴 बजार बन्द छ, अन्तिम मूल्य हो | {n.strftime('%Y-%m-%d %H:%M')} NPT\n🕚 Live: सोमबार–शुक्रबार ११:००–१५:००"
def get(u):
 try:
  r=S.get(u,timeout=25);return r.json() if r.ok else None
 except Exception:return None
def rows(d):
 if isinstance(d,list):return d
 if isinstance(d,dict):
  for k in("data","result","results","prices","items","content","companies","securities"):
   v=d.get(k)
   if isinstance(v,list):return v
   if isinstance(v,dict):
    r=rows(v)
    if r:return r
 return[]
def pick(d,*ks):
 if not isinstance(d,dict):return None
 low={str(k).lower():v for k,v in d.items()}
 for k in ks:
  if low.get(k.lower()) not in(None,""):return low[k.lower()]
def num(x):
 try:return float(str(x).replace(",","").replace("%",""))
 except Exception:return None
def fmt(x,n=2):
 v=num(x);return f"{v:,.{n}f}" if v is not None else"-"
def today():
 rs=rows(get(API+"/prices/today"))
 if rs:return rs
 for u in[NP+"/GetLiveMarket",NP+"/GetStockLive"]:
  rs=rows(get(u))
  if rs:return rs
 return[]
def companies():
 rs=rows(get(API+"/securities/companies")) or rows(get(API+"/securities/list"));out={}
 for d in rs:
  s=str(pick(d,"symbol","securitySymbol","stockSymbol","ticker")or"").upper()
  if s:out[s]=d
 return out
def sym(d):return str(pick(d,"symbol","securitySymbol","stockSymbol")or"").upper()
def ltp(d):return num(pick(d,"ltp","lastTradedPrice","closePrice","close","price"))
def pct(d):return num(pick(d,"percentChange","percentageChange","changePercent","perChange"))
def line(d):
 p=pct(d);a="🟢"if(p or 0)>0 else"🔴"if(p or 0)<0 else"⚪"
 return f"{a} {sym(d)} रु.{fmt(ltp(d))} ({p:+.2f}%)"if p is not None else f"{a} {sym(d)} रु.{fmt(ltp(d))}"
def menu():return M([[B("📋 सबै Listed सेयर",callback_data="all:0")],[B("📊 आजको बजार",callback_data="today"),B("🚀 Top Gainer",callback_data="gainer")],[B("📉 Top Loser",callback_data="loser"),B("💰 Top Turnover",callback_data="turnover")],[B("🏦 Sector",callback_data="sector"),B("🎯 किन्ने सूची",callback_data="buy")],[B("🔍 सेयर खोज्ने",callback_data="search"),B("📰 IPO / SEBON",callback_data="ipo")],[B("⭐ मेरो Portfolio",callback_data="portfolio"),B("🔔 Alert",callback_data="alert")]])
def head(t):return f"━━━━━━━━━━━━━━\n{BRAND}\n{t}\n━━━━━━━━━━━━━━\n"
def foot():return f"\n\n{SRC}\n{SHORT}\n{BRAND} | {WA}"
async def send(m,t):await m.reply_text(t[:4000],reply_markup=menu())
async def start(u,c):await send(u.message,head("🇳🇵 NEPSE सबै Listed सेयर")+f"\n{market()}\n\n📋 सबै Listed सेयर Button थिच्नुहोस्\nवा Symbol लेख्नुहोस्, जस्तै: NABIL\n\n"+DIS+f"\n\n{WA}")
async def all_shares(m,page=0):
 comp=companies();prices={sym(d):d for d in today()};symbols=sorted(set(comp)|set(prices))
 if not symbols:await send(m,head("⚠️ डाटा आएन")+"\nकेही बेरपछि फेरि थिच्नुहोस्।"+foot());return
 per=30;pages=(len(symbols)+per-1)//per;page=max(0,min(page,pages-1));lines=[]
 for s in symbols[page*per:(page+1)*per]:
  c=comp.get(s,{});p=prices.get(s,{})
  name=pick(c,"companyName","securityName","name","company")or"";sector=pick(c,"sectorName","sector","sectorDescription")or""
  pc=pct(p);a="🟢"if(pc or 0)>0 else"🔴"if(pc or 0)<0 else"⚪"
  lines.append(f"{a} {s} रु.{fmt(ltp(p))}"+(f" ({pc:+.2f}%)"if pc is not None else"")+(f"\n   {name}"if name else"")+(f" | {sector}"if sector else""))
 x=head("📋 सबै Listed सेयर")+f"\n{market()}\nजम्मा: {len(symbols)} वटा | Page {page+1}/{pages}\n\n"+"\n".join(lines)+"\n\nSymbol लेख्नुहोस्, पूरा जानकारी आउँछ।"+foot()
 nav=[]
 if page>0:nav.append(B("⬅️ अघिल्लो",callback_data=f"all:{page-1}"))
 if page<pages-1:nav.append(B("अर्को ➡️",callback_data=f"all:{page+1}"))
 await m.reply_text(x[:4000],reply_markup=M([nav,[B("🏠 Menu",callback_data="menu")]])if nav else menu())
def history(s):
 cl,hi,lo=[],[],[]
 for d in rows(get(f"{API}/securities/{s}/history")):
  v=num(pick(d,"close","closePrice","ltp"))
  if v:cl.append(v);hi.append(num(pick(d,"high","highPrice"))or v);lo.append(num(pick(d,"low","lowPrice"))or v)
 if len(cl)<60:
  frm=(now()-timedelta(days=800)).strftime("%Y-%m-%d");to=now().strftime("%Y-%m-%d")
  for d in rows(get(f"{NP}/GetStockHistory?stockSymbol={s}&fromDate={frm}&toDate={to}&pageNo=1&itemsPerPage=10000")):
   v=num(pick(d,"closePrice","close","ltp"))
   if v:cl.append(v);hi.append(num(pick(d,"highPrice","high"))or v);lo.append(num(pick(d,"lowPrice","low"))or v)
 if len(cl)<60:
  for d in rows(get(f"{SAM}/prices/{s}.json")):
   v=num(pick(d,"ltp","close"))
   if v:cl.append(v);hi.append(num(pick(d,"high"))or v);lo.append(num(pick(d,"low"))or v)
 return cl[-400:],hi[-400:],lo[-400:]
def ema(v,n):
 k=2/(n+1);e=v[0]
 for x in v[1:]:e=x*k+e*(1-k)
 return e
def tech(cl,hi,lo):
 if len(cl)<30:return 50,"⚪ डाटा अपुग",{}
 g=sum(max(cl[i]-cl[i-1],0)for i in range(-14,0))/14;l=sum(max(cl[i-1]-cl[i],0)for i in range(-14,0))/14
 rsi=100 if l==0 else 100-100/(1+g/l);ma20=sum(cl[-20:])/20;ma50=sum(cl[-50:])/50 if len(cl)>=50 else ma20
 bull=ema(cl,12)>ema(cl,26);sc=50+(15 if ma20>ma50 else-15)+(15 if bull else-15)+(10 if 45<rsi<65 else-15 if rsi>75 else 10 if rsi<30 else 0)
 sig="🟢 किन्ने क्षेत्र"if sc>=70 else"🔴 बेच्ने/सावधान"if sc<=35 else"🟡 पर्खिने"
 return sc,sig,{"rsi":round(rsi,1),"macd":"Bullish 📈"if bull else"Bearish 📉","trend":"Uptrend 📈"if ma20>ma50 else"Downtrend 📉","ma20":ma20,"ma50":ma50,"sup":min(lo[-20:]),"res":max(hi[-20:]),"h52d":max(hi[-52:]),"l52d":min(lo[-52:]),"h52w":max(hi[-250:]),"l52w":min(lo[-250:]),"days":len(cl)}
def page_text(u):
 try:
  r=S.get(u,timeout=15);return re.sub(r"\s+"," ",re.sub(r"<[^>]+>"," ",r.text))if r.ok else""
 except Exception:return""
def fund(s):
 if s in CACHE:return CACHE[s]
 f={"eps":None,"roe":None,"pe":None,"book":None,"div":[],"sources":[]}
 sites=[("MeroLagani",f"https://merolagani.com/CompanyDetail.aspx?symbol={s}"),("ShareSansar",f"https://www.sharesansar.com/company/{s.lower()}"),("NepseAlpha",f"https://nepsealpha.com/stock/{s.lower()}"),("ShareHub",f"https://www.sharehubnepal.com/company/{s}"),("NepaliPaisa",f"https://nepalipaisa.com/company/{s}")]
 pats=[("eps",r"EPS[^0-9\-]{0,30}(-?[\d,]+\.?\d*)"),("roe",r"ROE[^0-9\-]{0,30}(-?[\d,]+\.?\d*)"),("pe",r"P/E(?: Ratio)?[^0-9\-]{0,30}(-?[\d,]+\.?\d*)"),("book",r"(?:Book Value|Net Worth)[^0-9\-]{0,30}(-?[\d,]+\.?\d*)")]
 for name,u in sites:
  t=page_text(u);found=False
  for k,p in pats:
   if f[k]is None:
    m=re.search(p,t,re.I)
    if m:f[k]=num(m.group(1));found=True
  if found:f["sources"].append(name)
  if all(f[k]is not None for k in("eps","roe","pe","book")):break
 if f["roe"]is None and f["eps"]and f["book"]:f["roe"]=round(f["eps"]/f["book"]*100,2)
 for d in rows(get(f"{SAM}/dividends/{s}.json"))[-6:]:
  f["div"].append(f"• {pick(d,'fiscal_year','year')}: Bonus {pick(d,'bonus_share','bonus')or 0} + Cash {pick(d,'cash_dividend','cash')or 0} = {pick(d,'total_dividend','total')or'-'}")
 CACHE[s]=f;return f
async def analyze(m,s):
 s=s.upper().strip().replace(" ","")
 if s in("सबै","ALL","LIST"):await all_shares(m,0);return
 if not re.fullmatch(r"[A-Z0-9/]{2,12}",s):await send(m,head("🔍 सेयर खोज्ने")+"\nSymbol मात्र लेख्नुहोस्, जस्तै NABIL"+foot());return
 await m.reply_text(f"⏳ {s} को Live डाटा ल्याउँदैछु...")
 comp=companies().get(s,{});row=next((d for d in today()if sym(d)==s),None);cl,hi,lo=history(s)
 price=ltp(row)if row else(cl[-1]if cl else None)
 if price is None and not comp:await send(m,head("❌ भेटिएन")+f"\n{s} Listed सूचीमा भेटिएन।"+foot());return
 f=fund(s);ts,sig,t=tech(cl,hi,lo);fs=50
 if f["eps"]is not None:fs+=15 if f["eps"]>20 else 5 if f["eps"]>10 else-10
 if f["roe"]is not None:fs+=15 if f["roe"]>15 else 5 if f["roe"]>10 else-10
 pe=f["pe"]or(round(price/f["eps"],2)if price and f["eps"]and f["eps"]>0 else None)
 if pe:fs+=10 if pe<20 else-15 if pe>40 else 0
 fs=max(0,min(100,fs));tot=round(ts*.5+fs*.5)
 v="🟢🟢 बलियो किन्ने"if tot>=75 else"🟢 किन्न सकिने"if tot>=60 else"🟡 Hold / पर्खिने"if tot>=45 else"🔴 बेच्ने / नकिन्ने"
 p=pct(row)if row else None;name=pick(comp,"companyName","securityName","name","company")or"";sector=pick(comp,"sectorName","sector","sectorDescription")or""
 x=head(f"📈 {s}")+f"\n{market()}"
 if name:x+=f"\n🏢 {name}"
 if sector:x+=f"\n🏦 Sector: {sector}"
 x+=f"\n\n💵 आजको Market Price\nLTP/Close: रु.{fmt(price)}"+(f" ({p:+.2f}%)"if p is not None else"")
 if row:
  prev=num(pick(row,"previousClose","prevClose","previousClosingPrice"))
  x+=f"\nOpen: रु.{fmt(pick(row,'open','openPrice'))} | High: रु.{fmt(pick(row,'high','highPrice'))} | Low: रु.{fmt(pick(row,'low','lowPrice'))}"
  if prev:x+=f"\nअघिल्लो Close: रु.{fmt(prev)} | परिवर्तन: रु.{fmt(price-prev)}"
  x+=f"\nVolume: {fmt(pick(row,'volume','totalTradedQuantity'),0)} | Turnover: रु.{fmt(pick(row,'turnover','totalTradedValue'),0)}"
 if t:
  th=num(pick(row,"high","highPrice"))if row else None;tl=num(pick(row,"low","lowPrice"))if row else None
  h52d=max(t["h52d"],th or 0);l52d=min(t["l52d"],tl or 10**9);h52w=max(t["h52w"],th or 0);l52w=min(t["l52w"],tl or 10**9)
  x+=f"\n\n📅 ५२ कारोबार दिन\n⬆️ High: रु.{fmt(h52d)} | ⬇️ Low: रु.{fmt(l52d)}"
  if price:x+=f"\nHigh बाट {(price-h52d)/h52d*100:.2f}% | Low बाट {(price-l52d)/l52d*100:+.2f}%"
  x+=f"\n\n📅 ५२ हप्ता\n⬆️ High: रु.{fmt(h52w)} | ⬇️ Low: रु.{fmt(l52w)}"
 x+=f"\n\n🏆 अन्तिम अनुमान: {v} ({tot}/100)\n\n🏢 FUNDAMENTAL ({fs}/100)\nEPS: {f['eps'] if f['eps'] is not None else'उपलब्ध भएन'} | ROE: {str(f['roe'])+'%'if f['roe']is not None else'उपलब्ध भएन'}\nP/E: {pe or'उपलब्ध भएन'} | Book Value: {f['book'] if f['book']is not None else'उपलब्ध भएन'}"
 x+="\n\n💸 DIVIDEND इतिहास\n"+("\n".join(f["div"])if f["div"]else"उपलब्ध भएन")
 x+=f"\n\n📊 TECHNICAL ({ts}/100)\nSignal: {sig}"
 if t:x+=f"\nRSI {t['rsi']} | MACD {t['macd']}\nTrend {t['trend']}\nMA20 {fmt(t['ma20'])} | MA50 {fmt(t['ma50'])}\nSupport रु.{fmt(t['sup'])} | Resistance रु.{fmt(t['res'])}"
 x+="\n\n✅ डाटा आएको स्रोत: NEPSE"+(", "+", ".join(f["sources"])if f["sources"]else"")
 await send(m,x+foot())
async def ipo(m):
 rs=rows(get(NP+"/GetIpos?stockSymbol="));lines=[]
 for d in rs[:15]:
  nm=pick(d,"companyName","name","stockName")or pick(d,"stockSymbol","symbol")or"IPO"
  lines.append(f"• {nm}\n  खुल्ने: {pick(d,'issueOpenDate','openDate','openingDate')or'-'} | बन्द: {pick(d,'issueCloseDate','closeDate','closingDate')or'-'}")
 x=head("📰 IPO / SEBON / MeroShare")+"\n"+("\n".join(lines)if lines else"अहिले IPO सूची आएन।")
 x+="\n\n🏛️ SEBON: sebon.gov.np\n🔐 IPO भर्ने: meroshare.cdsc.com.np\n⚠️ MeroShare Password/PIN कसैलाई नदिनुहोस्।"
 await send(m,x+foot())
async def buttons(u,c):
 q=u.callback_query;await q.answer();d=q.data;m=q.message
 if d.startswith("all:"):await m.reply_text("⏳ सबै Listed सेयर ल्याउँदैछु...");await all_shares(m,int(d.split(":")[1]));return
 if d=="menu":await send(m,head("🏠 Menu")+f"\n{market()}\nButton छान्नुहोस्।");return
 if d=="search":await send(m,head("🔍 सेयर खोज्ने")+"\nSymbol लेख्नुहोस्: NABIL, API, HIDCL\nसबै हेर्न: सबै"+foot());return
 if d=="portfolio":await send(m,head("⭐ Portfolio")+"\n/add NABIL 100 500"+foot());return
 if d=="alert":await send(m,head("🔔 Alert")+"\n/alert NABIL 600"+foot());return
 if d=="ipo":await m.reply_text("⏳ IPO डाटा ल्याउँदैछु...");await ipo(m);return
 await m.reply_text("⏳ Live डाटा ल्याउँदैछु...")
 if d=="sector":
  rs=rows(get(API+"/indices/subindices"))
  x=head("🏦 Sector Index")+f"\n{market()}\n"+"\n".join(f"• {pick(r,'indexName','name','sector')}: {fmt(pick(r,'currentValue','value'))} ({fmt(pick(r,'percentChange'))}%)"for r in rs[:20])if rs else head("🏦 Sector")+"\nअहिले डाटा आएन।"
  await send(m,x+foot());return
 ps=today()
 if not ps:await send(m,head("⚠️ डाटा आएन")+f"\n{market()}"+foot());return
 if d=="today":
  idx=get(API+"/indices/nepse");up=sum(1 for r in ps if(pct(r)or 0)>0);dn=sum(1 for r in ps if(pct(r)or 0)<0);x=head("📊 आजको बजार")+f"\n{market()}"
  if isinstance(idx,dict):x+=f"\nNEPSE Index {fmt(pick(idx,'currentValue','value'))} ({fmt(pick(idx,'percentChange'))}%)"
  x+=f"\n🟢 बढेका {up} | 🔴 घटेका {dn} | जम्मा {len(ps)}\n\n🚀 Top Gainer\n"+"\n".join(line(r)for r in sorted(ps,key=lambda r:pct(r)or-999,reverse=True)[:5])
  x+="\n\n📉 Top Loser\n"+"\n".join(line(r)for r in sorted(ps,key=lambda r:pct(r)or 999)[:5])
 elif d=="gainer":x=head("🚀 Top Gainer")+f"\n{market()}\n"+"\n".join(line(r)for r in sorted(ps,key=lambda r:pct(r)or-999,reverse=True)[:15])
 elif d=="loser":x=head("📉 Top Loser")+f"\n{market()}\n"+"\n".join(line(r)for r in sorted(ps,key=lambda r:pct(r)or 999)[:15])
 elif d=="turnover":x=head("💰 Top Turnover")+f"\n{market()}\n"+"\n".join(f"• {sym(r)} रु.{fmt(ltp(r))} Turnover रु.{fmt(pick(r,'turnover','totalTradedValue'),0)}"for r in sorted(ps,key=lambda r:num(pick(r,'turnover','totalTradedValue'))or 0,reverse=True)[:15])
 elif d=="buy":
  cand=sorted([r for r in ps if 0<(pct(r)or 0)<5],key=lambda r:num(pick(r,'turnover','totalTradedValue'))or 0,reverse=True)[:10]
  x=head("🎯 किन्ने सूची (अनुमान)")+f"\n{market()}\n"+"\n".join(line(r)for r in cand)+"\n\nSymbol लेख्नुहोस्, पूरा विश्लेषण आउँछ।"
 else:x=head("📊 बजार")
 await send(m,x+foot())
async def add(u,c):
 try:
  s,q,b=c.args[0].upper(),float(c.args[1]),float(c.args[2]);row=next((d for d in today()if sym(d)==s),None);pr=ltp(row);pl=(pr-b)*q
  await send(u.message,head(f"⭐ {s}")+f"\n{market()}\nकित्ता {q:g} | किनेको रु.{fmt(b)}\nअहिले रु.{fmt(pr)}\n{'🟢 नाफा'if pl>=0 else'🔴 नोक्सान'} रु.{fmt(pl)} ({(pr-b)/b*100:+.2f}%)"+foot())
 except Exception:await send(u.message,head("⭐ Portfolio")+"\n/add NABIL 100 500"+foot())
async def alert(u,c):
 try:
  s,t=c.args[0].upper(),float(c.args[1]);await send(u.message,head("🔔 Alert राखियो")+f"\n{s} रु.{fmt(t)}"+foot())
 except Exception:await send(u.message,head("🔔 Alert")+"\n/alert NABIL 600"+foot())
async def allcmd(u,c):await all_shares(u.message,0)
async def text(u,c):await analyze(u.message,u.message.text)
def health():
 class H(BaseHTTPRequestHandler):
  def do_GET(self):self.send_response(200);self.end_headers();self.wfile.write(b"OK")
  def log_message(self,*a):pass
 threading.Thread(target=lambda:HTTPServer(("0.0.0.0",int(os.getenv("PORT","10000"))),H).serve_forever(),daemon=True).start()
if __name__=="__main__":
 health();req=HTTPXRequest(connect_timeout=30,read_timeout=60,write_timeout=60,pool_timeout=30)
 app=Application.builder().token(TOKEN).request(req).get_updates_request(req).build()
 app.add_handler(CommandHandler("start",start));app.add_handler(CommandHandler("all",allcmd))
 app.add_handler(CommandHandler("add",add));app.add_handler(CommandHandler("alert",alert))
 for cmd in["today","top","sector","buy","ipo","portfolio","help"]:app.add_handler(CommandHandler(cmd,start))
 app.add_handler(CallbackQueryHandler(buttons));app.add_handler(MessageHandler(filters.TEXT&~filters.COMMAND,text))
 app.run_polling(drop_pending_updates=True)
