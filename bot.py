import os
import json
import random
import requests

BOT_TOKEN = os.environ["BOT_TOKEN"]
CHANNEL_ID = os.environ["CHANNEL_ID"]
HISTORY_FILE = "posted.json"

S = chr(47)
D = chr(46)
H = "https:" + S + S

TG_API = H + D.join(["api", "telegram", "org"]) + S + "bot" + BOT_TOKEN
GP_API = H + D.join(["www", "gamerpower", "com"]) + S + "api" + S + "giveaways?type=game"
CS_API = H + D.join(["www", "cheapshark", "com"]) + S + "api" + S + "1" + D + "0" + S + "deals?storeID=1&lowerPrice=0" + D + "5&onSale=1&steamRating=80&sortBy=Savings&pageSize=25"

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
        try:
            r = requests.post(
                TG_API + S + "sendPhoto",
                data={"chat_id": CHANNEL_ID, "photo": image_url, "caption": text, "parse_mode": "HTML"},
                timeout=15
            )
            if r.status_code == 200:
                return True
        except Exception:
            pass
    r = requests.post(
        TG_API + S + "sendMessage",
        data={"chat_id": CHANNEL_ID, "text": text, "parse_mode": "HTML"},
        timeout=15
    )
    return r.status_code == 200

def check_free_games(history):
    r = requests.get(GP_API, timeout=15).json()
    for item in r[:20]:
        plat = item.get("platforms", "")
        if "steam" not in plat.lower() and "epic" not in plat.lower():
            continue
        gid = f"free_{item['id']}"
        if gid in history:
            continue
        title = item["title"]
        link = item["open_giveaway_url"]
        worth = item["worth"]
        img = item.get("image")

        templates = [
            f"🎁 <b>ПОДЪЕХАЛА ХАЛЯВА! {title} отдают за 0₽</b>\n\nЗабираем в библиотеку навсегда, пока лавочку не прикрыли.\n\n💸 <b>Обычная цена:</b> {worth}\n🎮 <b>Где забрать:</b> {plat}\n\n👉 <a href='{link}'>Урвать бесплатно</a>",
            f"🚨 <b>СРОЧНЫЙ ЛУТ: {title} за 0₽!</b>\n\nОбычно за неё просят {worth}, но прямо сейчас раздают даром.\n\n🕹 <b>Площадка:</b> {plat}\n⏳ <b>Статус:</b> Остаётся на аккаунте навсегда\n\n👉 <a href='{link}'>Забрать в библиотеку</a>",
            f"🏴‍☠️ <b>Халява дня — {title} (0₽ вместо {worth})</b>\n\nНе проходи мимо, годноту раздают бесплатно. Кидай на акк, потом пройдёшь!\n\n🎮 <b>Платформа:</b> {plat}\n\n👉 <a href='{link}'>Забрать игру</a>"
        ]
        text = random.choice(templates)

        if send_post(text, img):
            history.append(gid)
            return True
    return False

def check_steam_sales(history):
    deals = requests.get(CS_API, timeout=15).json()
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
        steam_link = H + D.join(["store", "steampowered", "com"]) + S + "app" + S + str(app_id) + S
        img = H + D.join(["shared", "fastly", "steamstatic", "com"]) + S + "store_item_assets" + S + "steam" + S + "apps" + S + str(app_id) + S + "header" + D + "jpg"

        templates = [
            f"🔥 <b>Габен уронил цену: {title} (-{savings}%)</b>\n\nОтличный повод закинуть в библиотеку по цене дошика.\n\n⭐ <b>Оценка игроков:</b> {rating}% положительных\n💸 <b>Цена:</b> ${sale_price} вместо ${normal_price}\n\n👉 <a href='{steam_link}'>Забрать в Steam</a>",
            f"💣 <b>Жирный скидон в Steam — {title} за -{savings}%</b>\n\nРейтинг {rating}% говорит сам за себя — забираем, пока не вернули фулл-прайс.\n\n💸 <b>Ценник:</b> ${sale_price} (было ${normal_price})\n\n👉 <a href='{steam_link}'>Открыть в Steam</a>",
            f"⚡ <b>Выносим склад: {title} со скидкой {savings}%</b>\n\nГоднота с рейтингом {rating}% по минималке.\n\n💰 <b>По чём отдают:</b> ${sale_price} вместо ${normal_price}\n\n👉 <a href='{steam_link}'>Лутать в Steam</a>"
        ]
        text = random.choice(templates)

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
