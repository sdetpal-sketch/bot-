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

    # 1. Сначала ищем игры, которые УЖЕ есть в твоём ТГК
    steam_ids = []
    for item in reversed(channel_posts):
        if isinstance(item, str) and item.startswith("steam_"):
            try:
                aid = int(item.split("_")[1])
                if aid not in reels_hist:
                    steam_ids.append(aid)
            except Exception:
                pass

    # 2. Если по всем играм из ТГК ролики уже сделаны — берём свежую игру из топа скидок Steam
    if not steam_ids:
        try:
            spec = requests.get(STEAM_SPEC, timeout=15).json()
            for item in spec.get("specials", {}).get("items", []) + spec.get("top_sellers", {}).get("items", []):
                aid = item.get("id")
                if aid and aid not in reels_hist and item.get("discount_percent", 0) >= 40:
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

            # Если этой игры ещё не было в ТГК — сначала публикуем её в канал, чтобы пост и Reels совпадали!
            gid = f"steam_{app_id}"
            if gid not in channel_posts and CHANNEL_ID:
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

            hooks = [
                "ИГРА, ПОСЛЕ КОТОРОЙ ВСЕ ОСТАЛЬНЫЕ КАЖУТСЯ СКУЧНЫМИ",
                "ПОЧЕМУ ЭТА ИГРА РАЗОРВАЛА TWITCH И STEAM",
                "ТОТ САМЫЙ ШЕДЕВР, КОТОРЫЙ ТЫ ПОЧЕМУ-ТО ЕЩЁ НЕ ПРОШЁЛ",
                "СЮЖЕТ, КОТОРЫЙ ЛОМАЕТ МОЗГ В ПЕРВЫЕ 15 МИНУТ",
                "ИГРА, В КОТОРУЮ ЗАЛИПАЕШЬ ДО 5 УТРА БЕЗ ОСТАНОВКИ"
            ]
            sub_text = f"Сейчас в Steam за {final_rub} ₽ (-{discount}%)" if discount > 0 else "Уже в нашей подборке лучших игр"

            mp4_path = build_reels(video_url, random.choice(hooks), title, sub_text, CHANNEL_ID)

            if mp4_path:
                clean_tag = "".join(c for c in title.lower() if c.isalnum())
                baits = [
                    "Кто уже проходил — 10/10 или переоценена? Пиши в комменты 👇",
                    "Сколько часов в ней оставили? Делитесь в комментах 👇",
                    "Взяли бы себе за такой прайс или мимо? 👇"
                ]
                cap = (
                    f"🎬 <b>Готовый динамичный Reels (игра уже в твоём ТГК!):</b>\n\n"
                    f"<b>{title}</b> — сейчас в Steam со скидкой {discount}% (~{final_rub} ₽). Прямую ссылку закинула в наш ТГК в шапке профиля 👆\n\n"
                    f"{random.choice(baits)}\n\n"
                    f"#steam #{clean_tag} #игрынапк #вочтопоиграть #геймеры #twitch"
                )
                with open(mp4_path, "rb") as vf:
                    r = requests.post(
                        TG_API + S + "sendVideo",
                        data={"chat_id": ADMIN_ID, "caption": cap, "parse_mode": "HTML"},
                        files={"video": vf},
                        timeout=55
                    )
                if r.status_code == 200:
                    reels_hist.append(app_id)
                    save_json(REELS_HISTORY, reels_hist)
                    return
        except Exception as e:
            print("Err:", e)

if __name__ == "__main__":
    make_daily_reels()
