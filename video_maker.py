import os
import random
import subprocess
import requests
from PIL import Image, ImageDraw, ImageFont

S = chr(47)
D = chr(46)
H = "https:" + S + S

def get_font(size):
    font_path = "montserrat.ttf"
    if not os.path.exists(font_path):
        url = H + D.join(["github", "com"]) + S + "JulietaUla" + S + "Montserrat" + S + "raw" + S + "master" + S + "fonts" + S + "ttf" + S + "Montserrat-ExtraBold" + D + "ttf"
        try:
            r = requests.get(url, timeout=15)
            if r.status_code == 200 and len(r.content) > 20000:
                with open(font_path, "wb") as f:
                    f.write(r.content)
        except Exception:
            pass
    if os.path.exists(font_path):
        return ImageFont.truetype(font_path, size)
    for p in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def get_phonk_music(out_mp3="bg_music.mp3"):
    queries = ["phonk", "brazilian phonk", "drift phonk", "cyberpunk beat"]
    q = random.choice(queries)
    api_url = H + D.join(["api", "deezer", "com"]) + S + "search?q=" + q + "&limit=30"
    try:
        res = requests.get(api_url, timeout=10).json()
        tracks = [t for t in res.get("data", []) if t.get("preview")]
        if tracks:
            r = requests.get(random.choice(tracks)["preview"], timeout=15)
            if r.status_code == 200 and len(r.content) > 10000:
                with open(out_mp3, "wb") as f:
                    f.write(r.content)
                return out_mp3
    except Exception:
        pass
    return None

def wrap_text(text, font, max_width, draw):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        test = (cur + " " + w).strip()
        bbox = draw.textbbox((0, 0), test, font=font)
        if bbox[2] - bbox[0] <= max_width:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return "\n".join(lines)

def make_overlay(hook_text, game_title, sub_text, out_png="overlay.png"):
    W, H_IMG = 1080, 1920
    img = Image.new("RGBA", (W, H_IMG), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    for y in range(0, 560):
        alpha = int(185 * (1 - y / 560))
        draw.line([(0, y), (W, y)], fill=(0, 0, 0, alpha))
    for y in range(1340, H_IMG):
        alpha = int(200 * ((y - 1340) / 580))
        draw.line([(0, y), (W, y)], fill=(0, 0, 0, alpha))

    # 1. Главный цепляющий хук сверху (белый + мягкий жёлтый акцент, без коробок)
    font_hook = get_font(62)
    wrapped_hook = wrap_text(hook_text.upper(), font_hook, 940, draw)
    draw.multiline_text(
        (W // 2, 230),
        wrapped_hook,
        font=font_hook,
        fill=(255, 255, 255, 255),
        stroke_width=6,
        stroke_fill=(0, 0, 0, 255),
        anchor="ma",
        align="center",
        spacing=14
    )

    # 2. Название игры аккуратно снизу
    font_title = get_font(56)
    wrapped_title = wrap_text(game_title.upper(), font_title, 920, draw)
    draw.multiline_text(
        (W // 2, 1410),
        wrapped_title,
        font=font_title,
        fill=(255, 224, 102, 255),
        stroke_width=5,
        stroke_fill=(0, 0, 0, 255),
        anchor="ma",
        align="center",
        spacing=10
    )

    # 3. Ненавязчивая подпись со скидкой (без кричащей рекламы)
    font_sub = get_font(42)
    wrapped_sub = wrap_text(sub_text, font_sub, 920, draw)
    draw.multiline_text(
        (W // 2, 1510),
        wrapped_sub,
        font=font_sub,
        fill=(235, 235, 240, 255),
        stroke_width=4,
        stroke_fill=(0, 0, 0, 255),
        anchor="ma",
        align="center",
        spacing=8
    )

    img.save(out_png)
    return out_png

def build_reels(video_url, hook_text, game_title, sub_text, out_mp4="reels_ready.mp4"):
    overlay_png = make_overlay(hook_text, game_title, sub_text)
    chosen_music = get_phonk_music()

    filter_complex = (
        "[0:v]trim=start=18:duration=2.6,setpts=PTS-STARTPTS[v0];"
        "[0:v]trim=start=32:duration=2.6,setpts=PTS-STARTPTS[v1];"
        "[0:v]trim=start=46:duration=2.6,setpts=PTS-STARTPTS[v2];"
        "[v0][v1][v2]concat=n=3:v=1:a=0,"
        "scale=1080:1920:force_original_aspect_ratio=increase,"
        "crop=1080:1920,"
        "eq=contrast=1.12:saturation=1.25[bg];"
        "[bg][1:v]overlay=0:0[outv]"
    )

    cmd = ["ffmpeg", "-y", "-i", video_url, "-i", overlay_png]
    if chosen_music:
        cmd.extend([
            "-ss", "6", "-i", chosen_music,
            "-filter_complex", filter_complex,
            "-map", "[outv]", "-map", "2:a:0",
            "-shortest", "-c:v", "libx264", "-preset", "fast", "-crf", "22",
            "-c:a", "aac", "-b:a", "128k", "-pix_fmt", "yuv420p", out_mp4
        ])
    else:
        cmd.extend([
            "-filter_complex", filter_complex,
            "-map", "[outv]",
            "-c:v", "libx264", "-preset", "fast", "-crf", "22",
            "-pix_fmt", "yuv420p", out_mp4
        ])

    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if res.returncode != 0:
        return None
    return out_mp4 if os.path.exists(out_mp4) else None
