import os
import json
import requests

BOT_TOKEN = os.environ["BOT_TOKEN"]
CHANNEL_ID = os.environ["CHANNEL_ID"]
HISTORY_FILE = "posted.json"

S = chr(47)
TG_API = f"https:{S}{S}api.telegram.org{S}bot{BOT_TOKEN}"
GP_API = f"https:{S}{S}gamerpower.com{S}api{S}giveaways?type=game"
CS_API = f"https:{S}{S}cheapshark.com{S}api{S}1.0{S}deals?storeID=1&lowerPrice=0.5&onSale=1&steamRating=80&sortBy=Savings&pageSize=20"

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
            f"{TG_API}{S}sendPhoto",
            data={"chat_id": CHANNEL_ID, "photo": image_url, "caption": text, "parse_mode": "HTML"}
        )
        if r.status_code == 200:
            return True
    r = requests.post(
        f"{TG_API}{S}sendMessage",
        data={"chat_id": CHANNEL_ID, "text": text, "parse_mode": "HTML"}
    )
    return r.status_code == 200

def check_free_games(history):
    r = requests.get(GP_API).json()
    for item in r[:8]:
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
        if savings < 80:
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
        steam_link = f"https:{S}{S}steampowered.com{S}app{S}{app_id}{S}"
        img = f"https:{S}{S}steamstatic.com{S}store_item_assets{S}steam{S}apps{S}{app_id}{S}header.jpg"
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
    if len(hist) % 2 == 0:
        if not check_steam_sales(hist):
            check_free_games(hist)
    else:
        if not check_free_games(hist):
            check_steam_sales(hist)
    save_history(hist)
