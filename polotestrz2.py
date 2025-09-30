# merged_btc_fng_bot.py
import requests
import time
from telegram import Bot, Update
from telegram.ext import Updater, CommandHandler, CallbackContext
from apscheduler.schedulers.background import BackgroundScheduler
from pytz import timezone

# === CONFIG ===
BOT_TOKEN = "7523822753:AAHx5-2T9nuxW_uU5cQipB1tycCrY790shY"

CHAT_ID = -4973034935  # Telegram group chat ID

# Fear & Greed config
FNG_HOUR = 20     # রাত 9 টা
FNG_MINUTE = 44   # রাত 9:30 মিনিট

# BTC Price Alert config
THRESHOLD = 10   # USD change
USE_MINUTES = False   # True = মিনিট, False = সেকেন্ড
CHECK_INTERVAL = 30   # মিনিট/সেকেন্ড (যেটা উপরে সেট করা আছে)

bot = Bot(token=BOT_TOKEN)
scheduler = BackgroundScheduler()
tz = timezone("Asia/Dhaka")

last_price = None  # BTC initial price

# === Fear & Greed Functions ===
def send_fng_manual(update: Update, context: CallbackContext):
    """Manual /fng কমান্ডের জন্য"""
    send_fng_to_group()
    update.message.reply_text("✅ Fear & Greed update sent!")

def send_fng_to_group():
    """Fear & Greed API থেকে data নিয়ে পাঠানো"""
    url = "https://api.alternative.me/fng/"
    response = requests.get(url).json()
    data = response["data"][0]
    value = data["value"]
    value_class = data["value_classification"]

    # Fresh picture (cache bypass)
    image_url = f"https://alternative.me/crypto/fear-and-greed-index.png?{int(time.time())}"

    text = f"📊 Fear & Greed Index: {value} ({value_class})"
    bot.send_photo(chat_id=CHAT_ID, photo=image_url, caption=text)
    print(f"Sent Fear & Greed update: {value} ({value_class})")

# === BTC Price Functions ===
def fetch_btc_price():
    """CoinGecko API থেকে BTC price fetch"""
    url = "https://api.coingecko.com/api/v3/simple/price?ids=bitcoin&vs_currencies=usd"
    response = requests.get(url).json()
    return response["bitcoin"]["usd"]

def check_price_change():
    global last_price
    current_price = fetch_btc_price()
    
    if last_price is None:
        last_price = current_price
        print(f"Initial BTC Price: ${current_price}")
        return

    change = current_price - last_price
    if abs(change) >= THRESHOLD:
        text = f"⚡ BTC Price Alert!\nCurrent Price: ${current_price}\nChange: ${change:+}"
        bot.send_message(chat_id=CHAT_ID, text=text)
        print(f"Alert sent: {text}")
        last_price = current_price
    else:
        print(f"No big change: Current ${current_price}, Last ${last_price}")

# === Manual BTC Command ===
def btc_command(update: Update, context: CallbackContext):
    """/btc কমান্ডের জন্য current price দেখানো"""
    price = fetch_btc_price()
    update.message.reply_text(f"💰 Current BTC Price: ${price}")

# === Main Function ===
def main():
    global last_price
    last_price = fetch_btc_price()

    # Telegram Updater (for commands)
    updater = Updater(BOT_TOKEN, use_context=True)
    dp = updater.dispatcher

    # Commands
    dp.add_handler(CommandHandler("fng", send_fng_manual))
    dp.add_handler(CommandHandler("btc", btc_command))  # Added BTC command

    updater.start_polling()
    print("🤖 Bot Running... (Fear & Greed + BTC Alert + /btc command)")

    # Fear & Greed Auto Daily
    scheduler.add_job(send_fng_to_group, 'cron', hour=FNG_HOUR, minute=FNG_MINUTE, timezone=tz)

    # BTC Price Alert interval
    if USE_MINUTES:
        scheduler.add_job(check_price_change, 'interval', minutes=CHECK_INTERVAL, timezone=tz)
        print(f"⏱️ BTC check every {CHECK_INTERVAL} minutes")
    else:
        scheduler.add_job(check_price_change, 'interval', seconds=CHECK_INTERVAL, timezone=tz)
        print(f"⏱️ BTC check every {CHECK_INTERVAL} seconds")

    scheduler.start()
    updater.idle()

if __name__ == "__main__":
    main()
