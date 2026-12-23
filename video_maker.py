import os
import random
import subprocess
import requests
from PIL import Image, ImageDraw, ImageFont

S = chr(47)
D = chr(46)
H = "https:" + S + S

def get_font(size):
    font_path = "font.ttf"
    if not os.path.exists(font_path):
        font_url = H + D.join(["github", "com"]) + S + "googlefonts" + S + "roboto" + S + "raw" + S + "main" + S + "src" + S + "hinted" + S + "Roboto-Bold" + D + "ttf"
        try:
            r = requests.get(font_url, timeout=15)
            if r.status_code == 200:
                with open(font_path, "wb") as f:
                    f.write(r.content)
        except Exception:
            pass
    if os.path.exists(font_path):
        return ImageFont.truetype(font_path, size)
    for p in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def get_trending_music(out_mp3="bg_music.mp3"):
    cid = random.choice(["0", "113", "116"])
    api_url = H + D.join(["api", "deezer", "com"]) + S + "chart" + S + cid + S + "tracks?limit=25"
    try:
        res = requests.get(api_url, timeout=10).json()
        tracks = [t for t in res.get("data", []) if t.get("preview")]
        if not tracks:
            return None
        chosen = random.choice(tracks)
        r = requests.get(chosen["preview"], timeout=15)
        if r.status_code == 200 and len(r.content) > 10000:
            with open(out_mp3, "wb") as f:
                f.write(r.content)
            return out_mp3
    except Exception as e:
        print("Music err:", e)
    return None

def wrap_text(text, font, max_width, draw):
    words = text.split()
    lines = []
    cur = ""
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

def make_overlay(hook_text, badge_text, out_png="overlay.png"):
    W, H_IMG = 1080, 1920
    img = Image.new("RGBA", (W, H_IMG), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    font_hook = get_font(66)
    wrapped_hook = wrap_text(hook_text, font_hook, 920, draw)
    bbox_h = draw.multiline_textbbox((0, 0), wrapped_hook, font=font_hook, align="center", spacing=14)
    tw, th = bbox_h[2] - bbox_h[0], bbox_h[3] - bbox_h[1]

    pad_x, pad_y = 44, 30
    box_x1 = (W - tw) // 2 - pad_x
    box_y1 = 260
    box_x2 = (W + tw) // 2 + pad_x
    box_y2 = box_y1 + th + pad_y * 2

    draw.rounded_rectangle([box_x1, box_y1, box_x2, box_y2], radius=32, fill=(15, 15, 20, 225), outline=(255, 255, 255, 60), width=3)
    draw.multiline_text((W // 2, box_y1 + pad_y), wrapped_hook, font=font_hook, fill=(255, 255, 255, 255), anchor="ma", align="center", spacing=14)

    font_badge = get_font(56)
    wrapped_badge = wrap_text(badge_text, font_badge, 900, draw)
    bbox_b = draw.multiline_textbbox((0, 0), wrapped_badge, font=font_badge, align="center", spacing=10)
    bw, bh = bbox_b[2] - bbox_b[0], bbox_b[3] - bbox_b[1]

    bx1 = (W - bw) // 2 - 46
    by1 = 1430
    bx2 = (W + bw) // 2 + 46
    by2 = by1 + bh + 52

    draw.rounded_rectangle([bx1, by1, bx2, by2], radius=28, fill=(76, 107, 34, 245), outline=(164, 208, 7, 255), width=4)
    draw.multiline_text((W // 2, by1 + 26), wrapped_badge, font=font_badge, fill=(190, 238, 17, 255), anchor="ma", align="center", spacing=10)

    img.save(out_png)
    return out_png

def build_reels(video_url, hook_text, badge_text, out_mp4="reels_ready.mp4"):
    raw_vid = "raw_trailer.mp4"
    try:
        r = requests.get(video_url, stream=True, timeout=30)
        print("Trailer status:", r.status_code)
        if r.status_code != 200:
            return None
        with open(raw_vid, "wb") as f:
            for chunk in r.iter_content(chunk_size=1024 * 256):
                if chunk:
                    f.write(chunk)
    except Exception as e:
        print("Trailer download err:", e)
        return None

    overlay_png = make_overlay(hook_text, badge_text)
    chosen_music = get_trending_music()

    filter_complex = (
        "[0:v]split=2[bg][fg];"
        "[bg]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=25:5[bg_blur];"
        "[fg]scale=1080:-2[fg_scaled];"
        "[bg_blur][fg_scaled]overlay=(W-w)/2:(H-h)/2[base];"
        "[base][1:v]overlay=0:0[outv]"
    )

    cmd = ["ffmpeg", "-y", "-ss", "10", "-t", "9", "-i", raw_vid, "-i", overlay_png]
    if chosen_music:
        cmd.extend(["-ss", "5", "-i", chosen_music])
        cmd.extend([
            "-filter_complex", filter_complex,
            "-map", "[outv]", "-map", "2:a:0",
            "-shortest", "-c:v", "libx264", "-preset", "fast", "-crf", "23",
            "-c:a", "aac", "-b:a", "128k", "-pix_fmt", "yuv420p", out_mp4
        ])
    else:
        cmd.extend([
            "-filter_complex", filter_complex,
            "-map", "[outv]", "-map", "0:a?",
            "-c:v", "libx264", "-preset", "fast", "-crf", "23",
            "-c:a", "aac", "-b:a", "128k", "-pix_fmt", "yuv420p", out_mp4
        ])

    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if res.returncode != 0:
        print("FFmpeg err:", res.stderr.decode("utf-8", errors="ignore")[-500:])
        return None
    if os.path.exists(out_mp4):
        return out_mp4
    return None
