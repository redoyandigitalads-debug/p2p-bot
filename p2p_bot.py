import os
import requests
import logging
from datetime import datetime, time
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

# Key গুলো Environment Variable থেকে নেবে (নিরাপদ)
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
YOUR_CHAT_ID = os.environ.get("YOUR_CHAT_ID")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

logging.basicConfig(level=logging.INFO)


def get_crypto_prices():
    try:
        url = "https://api.coingecko.com/api/v3/simple/price"
        params = {
            "ids": "bitcoin,tether,ethereum,binancecoin,tron",
            "vs_currencies": "usd,bdt",
            "include_24hr_change": "true",
        }
        res = requests.get(url, params=params, timeout=10)
        return res.json()
    except Exception as e:
        logging.error(f"Price error: {e}")
        return None


def get_fear_greed():
    try:
        res = requests.get("https://api.alternative.me/fng/", timeout=10)
        return res.json()["data"][0]
    except:
        return {"value": "50", "value_classification": "Neutral"}


def ask_gemini(prompt):
    try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={GEMINI_API_KEY}"
        body = {"contents": [{"parts": [{"text": prompt}]}]}
        res = requests.post(url, json=body, timeout=30)
        data = res.json()
        return data["candidates"][0]["content"]["parts"][0]["text"]
    except Exception as e:
        return f"বিশ্লেষণ করতে সমস্যা: {e}"


def generate_report():
    prices = get_crypto_prices()
    fg = get_fear_greed()

    if not prices:
        return "❌ মার্কেট ডেটা পাওয়া যায়নি।"

    btc = prices.get("bitcoin", {})
    eth = prices.get("ethereum", {})
    bnb = prices.get("binancecoin", {})
    trx = prices.get("tron", {})
    usdt = prices.get("tether", {})

    market_data = f"""
আজকের তারিখ: {datetime.now().strftime('%d %B %Y, %I:%M %p')}

💰 লাইভ দাম:
- BTC: ${btc.get('usd', 'N/A'):,} ({btc.get('usd_24h_change', 0):.2f}%)
- ETH: ${eth.get('usd', 'N/A'):,} ({eth.get('usd_24h_change', 0):.2f}%)
- BNB: ${bnb.get('usd', 'N/A'):,} ({bnb.get('usd_24h_change', 0):.2f}%)
- TRX: ${trx.get('usd', 'N/A')} ({trx.get('usd_24h_change', 0):.2f}%)
- USDT: ${usdt.get('usd', 'N/A')}

📊 Fear & Greed: {fg['value']}/100 ({fg['value_classification']})
"""

    prompt = f"""
তুমি একজন বাংলাদেশী P2P crypto ট্রেডিং বিশেষজ্ঞ।
নিচের মার্কেট ডেটা দেখে বাংলায় রিপোর্ট দাও:

{market_data}

রিপোর্টে এগুলো থাকবে:
🌅 আজকের মার্কেট কেমন?
📈 P2P trading এ আজকের সুযোগ কোথায়?
⚠️ আজকের ঝুঁকি কী?
🔮 আগামীকাল কী হতে পারে?
💡 এখন কী করা উচিত?
💰 BDT রেটে P2P করলে লাভ কেমন?

সহজ বাংলায় লেখো, ইমোজি ব্যবহার করো।
শেষে লেখো: ⚠️ এটি বিনিয়োগ পরামর্শ নয়।
"""

    analysis = ask_gemini(prompt)
    return f"🤖 *P2P দৈনিক রিপোর্ট*\n{market_data}\n{analysis}"


async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 স্বাগতম P2P News Bot এ!\n\n"
        "📌 কমান্ড:\n"
        "/news — এখনই রিপোর্ট দেখো\n"
        "/price — লাইভ দাম\n\n"
        "⏰ প্রতিদিন সকাল ৮টায় রিপোর্ট আসবে!"
    )

async def news(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("⏳ রিপোর্ট তৈরি হচ্ছে...")
    report = generate_report()
    if len(report) > 4000:
        report = report[:4000] + "\n\n..."
    await update.message.reply_text(report, parse_mode="Markdown")

async def price(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    prices = get_crypto_prices()
    if not prices:
        await update.message.reply_text("❌ দাম পাওয়া যায়নি।")
        return
    btc = prices.get("bitcoin", {})
    eth = prices.get("ethereum", {})
    bnb = prices.get("binancecoin", {})
    trx = prices.get("tron", {})
    msg = (
        f"💹 *লাইভ দাম*\n\n"
        f"BTC: ${btc.get('usd', 'N/A'):,} ({btc.get('usd_24h_change', 0):.2f}%)\n"
        f"ETH: ${eth.get('usd', 'N/A'):,} ({eth.get('usd_24h_change', 0):.2f}%)\n"
        f"BNB: ${bnb.get('usd', 'N/A'):,} ({bnb.get('usd_24h_change', 0):.2f}%)\n"
        f"TRX: ${trx.get('usd', 'N/A')} ({trx.get('usd_24h_change', 0):.2f}%)\n"
    )
    await update.message.reply_text(msg, parse_mode="Markdown")

async def send_daily(ctx: ContextTypes.DEFAULT_TYPE):
    report = generate_report()
    if len(report) > 4000:
        report = report[:4000] + "\n\n..."
    await ctx.bot.send_message(
        chat_id=YOUR_CHAT_ID,
        text=f"🌅 *সুপ্রভাত! দৈনিক P2P রিপোর্ট*\n\n{report}",
        parse_mode="Markdown"
    )


def main():
    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("news", news))
    app.add_handler(CommandHandler("price", price))

    app.job_queue.run_daily(
        send_daily,
        time=time(2, 0),
        days=(0, 1, 2, 3, 4, 5, 6)
    )

    print("✅ P2P বট চালু!")
    app.run_polling()


if __name__ == "__main__":
    main()
