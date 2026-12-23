import os
import json
import requests

BOT_TOKEN = os.environ["BOT_TOKEN"]
CHANNEL_ID = os.environ["CHANNEL_ID"]
HISTORY_FILE = "posted.json"

TG_API = "https://api." + "telegram.org/bot" + BOT_TOKEN
GP_API = "https://www." + "gamerpower.com"
CS_API = "https://www." + "cheapshark.com"

def load_history():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r") as f:
            return json.load(f)
    return []

def save_history(history):
    with open(HISTORY_FILE, "w") as f:
        json.dump(history[-200:], f)

def send_post(text, image_url=None):
    if image_url:
        r = requests.post(
            f"{TG_API}/sendPhoto",
            data={"chat_id": CHANNEL_ID, "photo": image_url, "caption": text, "parse_mode": "HTML"}
        )
        if r.status_code == 200:
            return True
    r = requests.post(
        f"{TG_API}/sendMessage",
        data={"chat_id": CHANNEL_ID, "text": text, "parse_mode": "HTML"}
    )
    return r.status_code == 200

def check_free_games(history):
    r = requests.get(GP_API).json()
    for item in r[:5]:
        gid = f"free_{item['id']}"
        if gid in history:
            continue
        title = item["title"]
        link = item["open_giveaway_url"]
        worth = item["worth"]
        plat = item["platforms"]
        img = item.get("image")
        text = (
            f"🎁 <b>ПОДЪЕХАЛА ХАЛЯВА! {title} за 0₽</b>\n\n"
            f"💸 <b>Обычная цена:</b> {worth} (сейчас бесплатно!)\n"
            f"🎮 <b>Платформа:</b> {plat}\n\n"
            f"👉 <a href='{link}'>Забрать игру бесплатно</a>"
        )
        if send_post(text, img):
            history.append(gid)
            return True
    return False

def check_steam_sales(history):
    deals = requests.get(CS_API).json()
    for d in deals:
        savings = round(float(d["savings"]))
        if savings < 85:
            continue
        app_id = d["steamAppID"]
        if not app_id:
            continue
        gid = f"steam_{app_id}"
        if gid in history:
            continue
        title = d["title"]
        sale_price = d["salePrice"]
        normal_price = d["normalPrice"]
        rating = d["steamRatingPercent"]
        steam_link = "https://store." + f"steampowered.com{app_id}/"
        img = "https://shared.fastly." + f"steamstatic.com{app_id}/header.jpg"
        text = (
            f"🔥 <b>{title} — скидка {savings}%</b>\n\n"
            f"⭐ <b>Рейтинг в Steam:</b> {rating}% положительных\n"
            f"💸 <b>Цена:</b> ${sale_price} вместо ${normal_price}\n\n"
            f"👉 <a href='{steam_link}'>Забрать в Steam</a>"
        )
        if send_post(text, img):
            history.append(gid)
            return True
    return False

if __name__ == "__main__":
    hist = load_history()
    if not check_free_games(hist):
        check_steam_sales(hist)
    save_history(hist)
