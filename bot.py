import os
import json
import random
import requests

BOT_TOKEN = os.environ["BOT_TOKEN"]
CHANNEL_ID = os.environ["CHANNEL_ID"]
HISTORY_FILE = "posted.json"
USD_TO_RUB = 81

S = chr(47)
D = chr(46)
H = "https:" + S + S

TG_API = H + D.join(["api", "telegram", "org"]) + S + "bot" + BOT_TOKEN
GP_API = H + D.join(["www", "gamerpower", "com"]) + S + "api" + S + "giveaways?type=game"
STEAM_SPEC = H + D.join(["store", "steampowered", "com"]) + S + "api" + S + "featuredcategories?cc=us&l=russian"
STEAM_APP = H + D.join(["store", "steampowered", "com"]) + S + "api" + S + "appdetails?cc=us&l=russian&appids="

def load_history():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r") as f:
            return json.load(f)
    return []

def save_history(history):
    with open(HISTORY_FILE, "w") as f:
        json.dump(history[-200:], f)

def clean_url(u):
    if not u:
        return None
    return u.split("?")[0]

def send_post_media(text, images, video_url=None):
    clean_imgs = [clean_url(img) for img in images if clean_url(img)][:4]
    media = []

    if video_url:
        media.append({
            "type": "video",
            "media": clean_url(video_url),
            "caption": text,
            "parse_mode": "HTML"
        })
        for img in clean_imgs[:3]:
            media.append({"type": "photo", "media": img})
    elif len(clean_imgs) >= 2:
        for i, img in enumerate(clean_imgs):
            item = {"type": "photo", "media": img}
            if i == 0:
                item["caption"] = text
                item["parse_mode"] = "HTML"
            media.append(item)

    if len(media) >= 2:
        try:
            r = requests.post(
                TG_API + S + "sendMediaGroup",
                data={"chat_id": CHANNEL_ID, "media": json.dumps(media)},
                timeout=25
            )
            if r.status_code == 200:
                return True
        except Exception:
            pass

    if len(clean_imgs) >= 2:
        media_photos = []
        for i, img in enumerate(clean_imgs):
            item = {"type": "photo", "media": img}
            if i == 0:
                item["caption"] = text
                item["parse_mode"] = "HTML"
            media_photos.append(item)
        try:
            r = requests.post(
                TG_API + S + "sendMediaGroup",
                data={"chat_id": CHANNEL_ID, "media": json.dumps(media_photos)},
                timeout=20
            )
            if r.status_code == 200:
                return True
        except Exception:
            pass

    if clean_imgs:
        try:
            r = requests.post(
                TG_API + S + "sendPhoto",
                data={"chat_id": CHANNEL_ID, "photo": clean_imgs[0], "caption": text, "parse_mode": "HTML"},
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
        worth_str = item.get("worth", "$0")
        try:
            w_val = float(worth_str.replace("$", "").strip())
            rub_w = round(w_val * USD_TO_RUB)
            price_line = f"{rub_w} ₽ ({worth_str})"
        except Exception:
            price_line = worth_str

        img = item.get("image")
        hooks = [
            f"🎁 <b>ПОДЪЕХАЛА ХАЛЯВА! {title} отдают за 0₽</b>",
            f"🚨 <b>СРОЧНЫЙ ЛУТ: {title} за 0₽!</b>",
            f"🏴‍☠️ <b>Халява дня — {title} (забираем бесплатно)</b>"
        ]
        text = (
            f"{random.choice(hooks)}\n\n"
            f"Габен и компания раздают годноту даром — забираем в библиотеку один раз, остаётся на аккаунте навсегда.\n\n"
            f"<blockquote>💸 <b>Обычная цена:</b> {price_line}\n"
            f"🎮 <b>Площадка:</b> {plat}</blockquote>\n\n"
            f"👉 <a href='{link}'>Урвать игру бесплатно</a>"
        )
        if send_post_media(text, [img]):
            history.append(gid)
            return True
    return False

def check_steam_sales(history):
    data = requests.get(STEAM_SPEC, timeout=10).json()
    specials = data.get("specials", {}).get("items", [])
    for d in specials:
        discount = d.get("discount_percent", 0)
        if discount < 65:
            continue
        app_id = d["id"]
        if not app_id:
            continue
        gid = f"steam_{app_id}"
        if gid in history:
            continue

        title = d.get("name")
        final_usd = d.get("final_price", 0) / 100
        orig_usd = d.get("original_price", 0) / 100
        final_rub = round(final_usd * USD_TO_RUB)
        orig_rub = round(orig_usd * USD_TO_RUB)

        desc = ""
        genres_str = ""
        video_url = None
        imgs = [d.get("header_image")]
        try:
            app_res = requests.get(STEAM_APP + str(app_id), timeout=10).json()
            app_info = app_res.get(str(app_id), {}).get("data", {})
            raw_desc = app_info.get("short_description", "")
            desc = raw_desc.replace("&quot;", '"').replace("&amp;", "&").strip()
            if len(desc) > 250:
                desc = desc[:247] + "..."
            genres = [g["description"] for g in app_info.get("genres", [])[:3]]
            if genres:
                genres_str = ", ".join(genres)

            movies = app_info.get("movies", [])
            if movies:
                mp4_dict = movies[0].get("mp4", {})
                video_url = mp4_dict.get("480") or mp4_dict.get("max")

            screenshots = [s.get("path_full") for s in app_info.get("screenshots", [])[:4]]
            imgs.extend(screenshots)
        except Exception:
            pass

        steam_link = H + D.join(["store", "steampowered", "com"]) + S + "app" + S + str(app_id) + S
        hooks = [
            f"🔥 <b>Габен уронил цену: {title} (-{discount}%)</b>",
            f"💣 <b>Жирный скидон в Steam — {title} за -{discount}%</b>",
            f"⚡ <b>Выносим склад: {title} со скидкой {discount}%</b>"
        ]
        genre_line = f"\n🏷 <b>Жанр:</b> {genres_str}" if genres_str else ""
        desc_block = f"\n\n{desc}" if desc else ""

        text = (
            f"{random.choice(hooks)}{desc_block}\n\n"
            f"<blockquote>💸 <b>Цена:</b> ~{final_rub} ₽ (${final_usd:.2f}) вместо {orig_rub} ₽ (${orig_usd:.2f}){genre_line}</blockquote>\n\n"
            f"👉 <a href='{steam_link}'>Забрать в Steam</a>"
        )
        if send_post_media(text, imgs, video_url):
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
