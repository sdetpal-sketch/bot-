import os
import json
import random
import requests
from video_maker import build_reels

BOT_TOKEN = os.environ["BOT_TOKEN"]
ADMIN_ID = os.environ["ADMIN_ID"]
POSTED_FILE = "posted.json"
REELS_HISTORY = "reels_posted.json"
USD_TO_RUB = 81

S = chr(47)
D = chr(46)
H = "https:" + S + S

TG_API = H + D.join(["api", "telegram", "org"]) + S + "bot" + BOT_TOKEN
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

    # Берём только игры Steam, которые УЖЕ вышли в твоём ТГ-канале (с конца списка — самые свежие)
    steam_ids = []
    for item in reversed(channel_posts):
        if isinstance(item, str) and item.startswith("steam_"):
            try:
                aid = int(item.split("_")[1])
                if aid not in reels_hist:
                    steam_ids.append(aid)
            except Exception:
                pass

    if not steam_ids:
        print("Нет новых постов из канала для Reels")
        return

    for app_id in steam_ids:
        try:
            app_res = requests.get(STEAM_APP + str(app_id), timeout=15).json()
            app_info = app_res.get(str(app_id), {}).get("data", {})
            if not app_info:
                continue

            title = app_info.get("name", "Игру")
            price_overview = app_info.get("price_overview", {})
            discount = price_overview.get("discount_percent", 0)
            final_rub = round((price_overview.get("final", 0) / 100) * USD_TO_RUB)
            orig_rub = round((price_overview.get("initial", 0) / 100) * USD_TO_RUB)

            movies = app_info.get("movies", [])
            if not movies:
                continue
            m = movies[0]
            mp4_dict = m.get("mp4", {})
            video_url = mp4_dict.get("max") or mp4_dict.get("480") or m.get("hls_h264")
            if not video_url:
                continue

            hooks = [
                f"ГАБЕН СЛИВАЕТ {title} ПО ЦЕНЕ ШАУРМЫ",
                f"ЕСЛИ ЕЩЁ НЕ ПРОШЁЛ {title} — СЕЙЧАС САМОЕ ВРЕМЯ",
                f"В STEAM СЕЙЧАС ОТДАЮТ {title} ЗА КОПЕЙКИ"
            ]
            discount_tag = f"-{discount}%  |  ~{final_rub} ₽" if discount > 0 else "ЗАБИРАЙ В STEAM"
            sub_text = f"Вместо {orig_rub} ₽ — прямая ссылка в шапке 👇" if orig_rub > 0 else "Прямая ссылка уже в шапке профиля 👇"

            print("Рендерим лютый эдит для игры из канала:", title)
            mp4_path = build_reels(video_url, random.choice(hooks), discount_tag, sub_text)

            if mp4_path:
                clean_tag = "".join(c for c in title.lower() if c.isalnum())
                cap = (
                    f"🔥 <b>Готовый эдит для Reels (игра уже в твоём ТГК!):</b>\n\n"
                    f"Прямая ссылка на <b>{title}</b> со скидкой {discount}% уже ждёт в шапке профиля 👆\n\n"
                    f"Кидай тиммейту, пока распродажа не кончилась 👇\n\n"
                    f"#steam #{clean_tag} #игрынапк #скидкистим #геймеры"
                )
                with open(mp4_path, "rb") as vf:
                    r = requests.post(
                        TG_API + S + "sendVideo",
                        data={"chat_id": ADMIN_ID, "caption": cap, "parse_mode": "HTML"},
                        files={"video": vf},
                        timeout=55
                    )
                print("TG send status:", r.status_code)
                if r.status_code == 200:
                    reels_hist.append(app_id)
                    save_json(REELS_HISTORY, reels_hist)
                    return
        except Exception as e:
            print("Err:", e)

if __name__ == "__main__":
    make_daily_reels()
