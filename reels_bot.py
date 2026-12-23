import os
import json
import random
import requests
from video_maker import build_reels

BOT_TOKEN = os.environ["BOT_TOKEN"]
ADMIN_ID = os.environ["ADMIN_ID"]
CHANNEL_ID = os.environ.get("CHANNEL_ID", "")
POSTED_FILE = "posted.json"
REELS_HISTORY = "reels_posted.json"
USD_TO_RUB = 81

S = chr(47)
D = chr(46)
H = "https:" + S + S

TG_API = H + D.join(["api", "telegram", "org"]) + S + "bot" + BOT_TOKEN
STEAM_SPEC = H + D.join(["store", "steampowered", "com"]) + S + "api" + S + "featuredcategories?cc=us&l=russian"
STEAM_APP = H + D.join(["store", "steampowered", "com"]) + S + "api" + S + "appdetails?cc=us&l=russian&appids="

def load_json(path):
    if os.path.exists(path):
        with open(path, "r") as f:
            return json.load(f)
    return []

def save_json(path, data):
    with open(path, "w") as f:
        json.dump(data[-200:], f)

def make_daily_reels():
    channel_posts = load_json(POSTED_FILE)
    reels_hist = load_json(REELS_HISTORY)

    steam_ids = []
    for item in reversed(channel_posts):
        if isinstance(item, str) and item.startswith("steam_"):
            try:
                aid = int(item.split("_")[1])
                if aid not in reels_hist:
                    steam_ids.append(aid)
            except Exception:
                pass

    try:
        spec = requests.get(STEAM_SPEC, timeout=15).json()
        for item in spec.get("specials", {}).get("items", []) + spec.get("top_sellers", {}).get("items", []) + spec.get("coming_soon", {}).get("items", []):
            aid = item.get("id")
            if aid and aid not in reels_hist and aid not in steam_ids:
                steam_ids.append(aid)
    except Exception:
        pass

    for app_id in steam_ids:
        try:
            app_res = requests.get(STEAM_APP + str(app_id), timeout=15).json()
            app_info = app_res.get(str(app_id), {}).get("data", {})
            if not app_info:
                continue

            title = app_info.get("name", "Игру")
            price_overview = app_info.get("price_overview", {})
            discount = price_overview.get("discount_percent", 0)
            final_usd = price_overview.get("final", 0) / 100
            orig_usd = price_overview.get("initial", 0) / 100
            final_rub = round(final_usd * USD_TO_RUB)
            orig_rub = round(orig_usd * USD_TO_RUB)

            movies = app_info.get("movies", [])
            if not movies:
                continue
            m = movies[0]
            mp4_dict = m.get("mp4", {})
            video_url = mp4_dict.get("480") or mp4_dict.get("max") or m.get("hls_h264")
            if not video_url:
                continue

            gid = f"steam_{app_id}"
            if gid not in channel_posts and CHANNEL_ID and discount > 0:
                desc = app_info.get("short_description", "").replace("&quot;", '"').replace("&amp;", "&").strip()
                if len(desc) > 250:
                    desc = desc[:247] + "..."
                steam_link = H + D.join(["store", "steampowered", "com"]) + S + "app" + S + str(app_id) + S
                img = app_info.get("header_image")
                post_text = (
                    f"🔥 <b>Габен уронил цену: {title} (-{discount}%)</b>\n\n{desc}\n\n"
                    f"<blockquote>💸 <b>Цена:</b> ~{final_rub} ₽ (${final_usd:.2f}) вместо {orig_rub} ₽ (${orig_usd:.2f})</blockquote>\n\n"
                    f"👉 <a href='{steam_link}'>Забрать в Steam</a>"
                )
                r_ch = requests.post(
                    TG_API + S + "sendPhoto",
                    data={"chat_id": CHANNEL_ID, "photo": img, "caption": post_text, "parse_mode": "HTML"},
                    timeout=15
                )
                if r_ch.status_code == 200:
                    channel_posts.append(gid)
                    save_json(POSTED_FILE, channel_posts)

            # Разнообразные форматы: мемы, интрига, подборки, эмоции, кооп с другом
            varied_hooks = [
                "«БРО, ПОГНАЛИ НА ОДНУ КАТОЧКУ И СПАТЬ» — МЫ В 03:45 НОЧИ:",
                "ОТПРАВЬ ТОМУ САМОМУ ТИММЕЙТУ, С КОТОРЫМ ВЫ ВСЁ ЕЩЁ НЕ ПРОШЛИ ЭТУ ИМБУ",
                "СКРЫТЫЙ ШЕДЕВР В STEAM, О КОТОРОМ ПОЧЕМУ-ТО МОЛЧАТ ВСЕ ОБЗОРЩИКИ",
                "ИГРА, ПОСЛЕ КОТОРОЙ ВСЕ ОСТАЛЬНЫЕ КАЖУТСЯ ПРЕСНЫМИ",
                "СЮЖЕТ, КОТОРЫЙ ЛОМАЕТ МОЗГ УЖЕ В ПЕРВЫЕ 15 МИНУТ ПРОХОЖДЕНИЯ",
                "ЕСЛИ НЕ ЗНАЕШЬ, ВО ЧТО ЗАЛИПНУТЬ НА ВЫХОДНЫХ — ПРОСТО ПОСМОТРИ ЭТО",
                "ТОТ САМЫЙ ДРУГ, КОТОРЫЙ ГОВОРИЛ «ДА ОНА СКУЧНАЯ», А ПОТОМ НАИГРАЛ 300 ЧАСОВ",
                "АТМОСФЕРА ЭТОЙ ИГРЫ ПРОБИВАЕТ ДО МУРАШЕК С ПЕРВОЙ СЕКУНДЫ"
            ]
            sub_text = f"Сейчас в Steam за {final_rub} ₽ (-{discount}%)" if discount > 0 else "Уже есть в нашей подборке лучших игр"

            mp4_path = build_reels(video_url, random.choice(varied_hooks), title, sub_text, CHANNEL_ID)

            if mp4_path:
                clean_tag = "".join(c for c in title.lower() if c.isalnum())
                baits = [
                    "Отправляй тому самому тиммейту, с кем залетел бы сюда прямо сейчас 👇",
                    "Кто уже проходил — 10/10 или переоценена? Спорим в комментах 👇",
                    "Сколько часов жизни оставили здесь? Пишите в комменты 👇",
                    "Сохраняй, чтобы не потерять на выходные 🔖"
                ]
                price_note = f"сейчас в Steam за ~{final_rub} ₽ (-{discount}%). " if discount > 0 else ""
                cap = (
                    f"🎬 <b>Готовый 12-сек Reels:</b>\n\n"
                    f"<b>{title}</b> {price_note}Прямую ссылку оставила в нашем ТГ в шапке профиля 👆\n\n"
                    f"{random.choice(baits)}\n\n"
                    f"#steam #{clean_tag} #игрынапк #вочтопоиграть #геймеры #мемыигры"
                )
                with open(mp4_path, "rb") as vf:
                    r = requests.post(
                        TG_API + S + "sendVideo",
                        data={"chat_id": ADMIN_ID, "caption": cap, "parse_mode": "HTML"},
                        files={"video": vf},
                        timeout=60
                    )
                if r.status_code == 200:
                    reels_hist.append(app_id)
                    save_json(REELS_HISTORY, reels_hist)
                    return
        except Exception as e:
            print("Err:", e)

if __name__ == "__main__":
    make_daily_reels()
