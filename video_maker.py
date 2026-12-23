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

def get_hard_music(out_mp3="bg_music.mp3"):
    # Ищем треки с жёстким дропом и динамикой, а не унылый чилл
    queries = ["montagem phonk", "brazilian phonk", "metamorphosis", "aggressive phonk", "rave phonk"]
    q = random.choice(queries)
    api_url = H + D.join(["api", "deezer", "com"]) + S + "search?q=" + q + "&limit=25"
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

def make_overlay(hook_text, game_title, sub_text, channel_tag, out_png="overlay.png"):
    W, H_IMG = 1080, 1920
    img = Image.new("RGBA", (W, H_IMG), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Тёмные киношные поля сверху и снизу для идеальной читаемости
    for y in range(0, 540):
        alpha = int(235 * (1 - y / 540))
        draw.line([(0, y), (W, y)], fill=(8, 8, 12, alpha))
    for y in range(1320, H_IMG):
        alpha = int(245 * ((y - 1320) / 600))
        draw.line([(0, y), (W, y)], fill=(8, 8, 12, alpha))

    # 1. Верхний цепляющий хук (крупный белый + жёсткая тень)
    font_hook = get_font(60)
    wrapped_hook = wrap_text(hook_text.upper(), font_hook, 950, draw)
    draw.multiline_text(
        (W // 2, 210),
        wrapped_hook,
        font=font_hook,
        fill=(255, 255, 255, 255),
        stroke_width=6,
        stroke_fill=(0, 0, 0, 255),
        anchor="ma",
        align="center",
        spacing=12
    )

    # 2. Название игры ярким акцентом под окном геймплея
    font_title = get_font(56)
    wrapped_title = wrap_text(game_title.upper(), font_title, 940, draw)
    draw.multiline_text(
        (W // 2, 1365),
        wrapped_title,
        font=font_title,
        fill=(255, 214, 10, 255),
        stroke_width=5,
        stroke_fill=(0, 0, 0, 255),
        anchor="ma",
        align="center",
        spacing=8
    )

    # 3. Выгода и привязка к твоему ТГК снизу
    font_sub = get_font(40)
    wrapped_sub = wrap_text(sub_text, font_sub, 940, draw)
    draw.multiline_text(
        (W // 2, 1465),
        wrapped_sub,
        font=font_sub,
        fill=(240, 240, 245, 255),
        stroke_width=4,
        stroke_fill=(0, 0, 0, 255),
        anchor="ma",
        align="center",
        spacing=8
    )

    # 4. Фирменная плашка твоего ТГ-канала внизу
    if channel_tag:
        font_ch = get_font(38)
        ch_label = f"TG: {channel_tag}  •  ссылка в шапке 👇"
        bbox_c = draw.textbbox((0, 0), ch_label, font=font_ch)
        cw, ch = bbox_c[2] - bbox_c[0], bbox_c[3] - bbox_c[1]
        cx1, cy1 = (W - cw) // 2 - 34, 1595
        cx2, cy2 = (W + cw) // 2 + 34, 1595 + ch + 30
        draw.rounded_rectangle([cx1, cy1, cx2, cy2], radius=20, fill=(30, 32, 42, 235), outline=(255, 214, 10, 220), width=3)
        draw.text((W // 2, cy1 + 13), ch_label, font=font_ch, fill=(255, 214, 10, 255), anchor="ma")

    img.save(out_png)
    return out_png

def build_reels(video_url, hook_text, game_title, sub_text, channel_tag="", out_mp4="reels_ready.mp4"):
    overlay_png = make_overlay(hook_text, game_title, sub_text, channel_tag)
    chosen_music = get_hard_music()

    # Быстрая динамичная нарезка из 4 экшен-сцен по 1.8 сек с разным масштабом (панч-зум в такт басу!)
    # И сохранением широкого обзора (кроп 4:3 по центру + живой размытый фон), чтобы всё было чётко видно!
    filter_complex = (
        "[0:v]trim=start=16:duration=1.8,setpts=PTS-STARTPTS,scale=1440:1080:force_original_aspect_ratio=increase,crop=1080:920[c0];"
        "[0:v]trim=start=26:duration=1.8,setpts=PTS-STARTPTS,scale=1620:1215:force_original_aspect_ratio=increase,crop=1080:920[c1];"
        "[0:v]trim=start=38:duration=1.8,setpts=PTS-STARTPTS,scale=1440:1080:force_original_aspect_ratio=increase,crop=1080:920[c2];"
        "[0:v]trim=start=50:duration=2.0,setpts=PTS-STARTPTS,scale=1680:1260:force_original_aspect_ratio=increase,crop=1080:920[c3];"
        "[c0][c1][c2][c3]concat=n=4:v=1:a=0,eq=contrast=1.15:saturation=1.3[fg];"
        "[fg]split=2[fg_main][fg_bg];"
        "[fg_bg]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=30:8,eq=brightness=-0.15[bg];"
        "[bg][fg_main]overlay=0:480[composed];"
        "[composed][1:v]overlay=0:0[outv]"
    )

    cmd = ["ffmpeg", "-y", "-i", video_url, "-i", overlay_png]
    if chosen_music:
        # Берём с 14-й секунды превью Deezer — там самый сочный дроп и бас!
        cmd.extend([
            "-ss", "14", "-i", chosen_music,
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
        print("FFmpeg err:", res.stderr.decode("utf-8", errors="ignore")[-400:])
        return None
    return out_mp4 if os.path.exists(out_mp4) else None
