import os
import json
import requests
from video_maker import build_reels

BOT_TOKEN = os.environ["BOT_TOKEN"]
ADMIN_ID = os.environ["ADMIN_ID"]
REELS_HISTORY = "reels_posted.json"
USD_TO_RUB = 81

S = chr(47)
D = chr(46)
H = "https:" + S + S

TG_API = H + D.join(["api", "telegram", "org"]) + S + "bot" + BOT_TOKEN
STEAM_SPEC = H + D.join(["store", "steampowered", "com"]) + S + "api" + S + "featuredcategories?cc=us&l=russian"
STEAM_APP = H + D.join(["store", "steampowered", "com"]) + S + "api" + S + "appdetails?cc=us&l=russian&appids="

def load_reels_hist():
    if os.path.exists(REELS_HISTORY):
        with open(REELS_HISTORY, "r") as f:
            return json.load(f)
    return []

def save_reels_hist(hist):
    with open(REELS_HISTORY, "w") as f:
        json.dump(hist[-200:], f)

def make_daily_reels():
    hist = load_reels_hist()
    data = requests.get(STEAM_SPEC, timeout=15).json()
    items = data.get("specials", {}).get("items", []) + data.get("top_sellers", {}).get("items", [])

    for d in items:
        discount = d.get("discount_percent", 0)
        if discount < 40:
            continue
        app_id = d.get("id")
        if not app_id or app_id in hist:
            continue

        title = d.get("name")
        final_rub = round((d.get("final_price", 0) / 100) * USD_TO_RUB)
        orig_rub = round((d.get("original_price", 0) / 100) * USD_TO_RUB)

        video_url = None
        try:
            app_res = requests.get(STEAM_APP + str(app_id), timeout=15).json()
            app_info = app_res.get(str(app_id), {}).get("data", {})
            movies = app_info.get("movies", [])
            if movies:
                m = movies[0]
                mp4_dict = m.get("mp4", {})
                video_url = mp4_dict.get("480") or mp4_dict.get("max") or m.get("hls_h264") or m.get("dash_h264")
        except Exception as e:
            print("App err:", e)

        if not video_url:
            continue

        print("Building reels for:", title, video_url[:40])
        hook = f"В Steam сейчас отдают {title} за -{discount}%"
        badge = f"~{final_rub} ₽ вместо {orig_rub} ₽ — ссылка в шапке 👇"
        mp4_path = build_reels(video_url, hook, badge)

        if mp4_path:
            clean_tag = "".join(c for c in title.lower() if c.isalnum())
            cap = (
                f"🎬 <b>Готовый Reels для Инсты!</b>\n\n"
                f"Прямая ссылка на {title} со скидкой {discount}% уже ждёт в шапке профиля 👆\n\n"
                f"#steam #{clean_tag} #игрынапк #скидкистим #геймеры"
            )
            with open(mp4_path, "rb") as vf:
                r = requests.post(
                    TG_API + S + "sendVideo",
                    data={"chat_id": ADMIN_ID, "caption": cap, "parse_mode": "HTML"},
                    files={"video": vf},
                    timeout=50
                )
            print("TG send status:", r.status_code, r.text)
            if r.status_code == 200:
                hist.append(app_id)
                save_reels_hist(hist)
                return

if __name__ == "__main__":
    make_daily_reels()
