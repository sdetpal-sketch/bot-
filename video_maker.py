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
            r = requests.get(url, timeout=10)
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
    queries = ["montagem phonk", "brazilian phonk", "metamorphosis", "aggressive phonk", "rave phonk", "cyberpunk beat"]
    q = random.choice(queries)
    api_url = H + D.join(["api", "deezer", "com"]) + S + "search?q=" + q + "&limit=30"
    try:
        res = requests.get(api_url, timeout=10).json()
        tracks = [t for t in res.get("data", []) if t.get("preview")]
        if tracks:
            r = requests.get(random.choice(tracks)["preview"], timeout=10)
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

    for y in range(0, 560):
        alpha = int(235 * (1 - y / 560))
        draw.line([(0, y), (W, y)], fill=(8, 8, 12, alpha))
    for y in range(1310, H_IMG):
        alpha = int(245 * ((y - 1310) / 610))
        draw.line([(0, y), (W, y)], fill=(8, 8, 12, alpha))

    font_hook = get_font(56)
    wrapped_hook = wrap_text(hook_text.upper(), font_hook, 950, draw)
    draw.multiline_text(
        (W // 2, 195),
        wrapped_hook,
        font=font_hook,
        fill=(255, 255, 255, 255),
        stroke_width=6,
        stroke_fill=(0, 0, 0, 255),
        anchor="ma",
        align="center",
        spacing=12
    )

    font_title = get_font(54)
    wrapped_title = wrap_text(game_title.upper(), font_title, 940, draw)
    draw.multiline_text(
        (W // 2, 1360),
        wrapped_title,
        font=font_title,
        fill=(255, 214, 10, 255),
        stroke_width=5,
        stroke_fill=(0, 0, 0, 255),
        anchor="ma",
        align="center",
        spacing=8
    )

    font_sub = get_font(40)
    wrapped_sub = wrap_text(sub_text, font_sub, 940, draw)
    draw.multiline_text(
        (W // 2, 1460),
        wrapped_sub,
        font=font_sub,
        fill=(240, 240, 245, 255),
        stroke_width=4,
        stroke_fill=(0, 0, 0, 255),
        anchor="ma",
        align="center",
        spacing=8
    )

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
    raw_local = "raw_part.mp4"
    dl_cmd = ["ffmpeg", "-y", "-i", video_url, "-t", "35", "-vf", "scale=854:480", "-c:v", "libx264", "-preset", "ultrafast", "-an", raw_local]
    try:
        dl_res = subprocess.run(dl_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
        if dl_res.returncode != 0 or not os.path.exists(raw_local):
            return None
    except subprocess.TimeoutExpired:
        return None

    # Узнаём точную длительность скачанного куска, чтобы нарезка никогда не выходила за края!
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", raw_local],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE
    )
    try:
        dur = float(probe.stdout.decode().strip())
    except Exception:
        dur = 12.0

    overlay_png = make_overlay(hook_text, game_title, sub_text, channel_tag)
    chosen_music = get_hard_music()

    if dur >= 22:
        step = (dur - 4) / 6.0
        filter_complex = (
            f"[0:v]trim=start={2:.1f}:duration=2.0,setpts=PTS-STARTPTS,scale=1440:1080:force_original_aspect_ratio=increase,crop=1080:920[c0];"
            f"[0:v]trim=start={2+step:.1f}:duration=2.0,setpts=PTS-STARTPTS,scale=1650:1240:force_original_aspect_ratio=increase,crop=1080:920[c1];"
            f"[0:v]trim=start={2+step*2:.1f}:duration=2.0,setpts=PTS-STARTPTS,scale=1440:1080:force_original_aspect_ratio=increase,crop=1080:920[c2];"
            f"[0:v]trim=start={2+step*3:.1f}:duration=2.0,setpts=PTS-STARTPTS,scale=1700:1275:force_original_aspect_ratio=increase,crop=1080:920[c3];"
            f"[0:v]trim=start={2+step*4:.1f}:duration=2.0,setpts=PTS-STARTPTS,scale=1480:1110:force_original_aspect_ratio=increase,crop=1080:920[c4];"
            f"[0:v]trim=start={2+step*5:.1f}:duration=2.0,setpts=PTS-STARTPTS,scale=1720:1290:force_original_aspect_ratio=increase,crop=1080:920[c5];"
            "[c0][c1][c2][c3][c4][c5]concat=n=6:v=1:a=0,eq=contrast=1.15:saturation=1.3[fg];"
            "[fg]split=2[fg_main][fg_bg];"
            "[fg_bg]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=30:8,eq=brightness=-0.15[bg];"
            "[bg][fg_main]overlay=0:480[composed];"
            "[composed][1:v]overlay=0:0[outv]"
        )
    else:
        filter_complex = (
            "[0:v]trim=start=1:duration=11,setpts=PTS-STARTPTS,scale=1500:1125:force_original_aspect_ratio=increase,crop=1080:920,eq=contrast=1.15:saturation=1.3[fg];"
            "[fg]split=2[fg_main][fg_bg];"
            "[fg_bg]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=30:8,eq=brightness=-0.15[bg];"
            "[bg][fg_main]overlay=0:480[composed];"
            "[composed][1:v]overlay=0:0[outv]"
        )

    cmd = ["ffmpeg", "-y", "-i", raw_local, "-i", overlay_png]
    if chosen_music:
        cmd.extend([
            "-ss", "10", "-i", chosen_music,
            "-filter_complex", filter_complex,
            "-map", "[outv]", "-map", "2:a:0",
            "-shortest", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "22",
            "-c:a", "aac", "-b:a", "128k", "-pix_fmt", "yuv420p", out_mp4
        ])
    else:
        cmd.extend([
            "-filter_complex", filter_complex,
            "-map", "[outv]",
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "22",
            "-pix_fmt", "yuv420p", out_mp4
        ])

    try:
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=45)
        if res.returncode != 0:
            print("FFmpeg err:", res.stderr.decode("utf-8", errors="ignore")[-400:])
            return None
    except subprocess.TimeoutExpired:
        return None
    return out_mp4 if os.path.exists(out_mp4) else None
