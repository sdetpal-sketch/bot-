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
STEAM_API = H + D.join(["store", "steampowered", "com"]) + S + "api" + S + "featuredcategories?cc=kz&l=russian"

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
                timeout=10
            )
            if r.status_code == 200:
                return True
        except Exception:
            pass
    r = requests.post(
        TG_API + S + "sendMessage",
        data={"chat_id": CHANNEL_ID, "text": text, "parse_mode": "HTML"},
        timeout=10
    )
    return r.status_code == 200

def check_free_games(history):
    r = requests.get(GP_API, timeout=10).json()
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
        if send_post(random.choice(templates), img):
            history.append(gid)
            return True
    return False

def check_steam_sales(history):
    data = requests.get(STEAM_API, timeout=10).json()
    specials = data.get("specials", {}).get("items", [])
    for d in specials:
        discount = d.get("discount_percent", 0)
        if discount < 70:
            continue
        app_id = d.get("id")
        if not app_id:
            continue
        gid = f"steam_{app_id}"
        if gid in history:
            continue
        title = d.get("name")
        final_p = round(d.get("final_price", 0) / 100)
        orig_p = round(d.get("original_price", 0) / 100)
        steam_link = H + D.join(["store", "steampowered", "com"]) + S + "app" + S + str(app_id) + S
        img = d.get("large_capsule_image") or d.get("header_image")

        templates = [
            f"🔥 <b>Габен уронил цену: {title} (-{discount}%)</b>\n\nОтличный повод закинуть в библиотеку по цене дошика.\n\n💸 <b>Цена:</b> {final_p} ₸ вместо {orig_p} ₸\n\n👉 <a href='{steam_link}'>Забрать в Steam</a>",
            f"💣 <b>Жирный скидон в Steam — {title} за -{discount}%</b>\n\nОфициальная распродажа в самом разгаре — забираем, пока не вернули фулл-прайс.\n\n💸 <b>Ценник:</b> {final_p} ₸ (было {orig_p} ₸)\n\n👉 <a href='{steam_link}'>Открыть в Steam</a>",
            f"⚡ <b>Выносим склад: {title} со скидкой {discount}%</b>\n\nЗабираем годноту в библиотеку по минималке.\n\n💰 <b>По чём отдают:</b> {final_p} ₸ вместо {orig_p} ₸\n\n👉 <a href='{steam_link}'>Лутать в Steam</a>"
        ]
        if send_post(random.choice(templates), img):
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
