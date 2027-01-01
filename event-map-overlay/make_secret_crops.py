import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
WS = os.environ.get('REDCLOUD_WS') or os.path.dirname(HERE)
SRC = os.environ.get('REDCLOUD_BASEMAP') or os.path.join(WS, 'redcloud-guide', 'tools', 'versions', '1.7.11', 'basemap.png')
OUT = HERE
im = Image.open(SRC).convert("RGB")
font = ImageFont.truetype(r"C:\Windows\Fonts\msyhbd.ttc", 26)
font_s = ImageFont.truetype(r"C:\Windows\Fonts\msyhbd.ttc", 20)

def make(name, x0, y0, x1, y1, title, sub, Z=9, crop_w=92, crop_h=66):
    cx = (x0 + x1 + 1) / 2.0
    cy = (y0 + y1 + 1) / 2.0
    left = int(round(cx - crop_w / 2))
    top = int(round(cy - crop_h / 2))
    right = left + crop_w
    bottom = top + crop_h
    crop = im.crop((left, top, right, bottom)).resize((crop_w * Z, crop_h * Z), Image.NEAREST)
    d = ImageDraw.Draw(crop)
    pcx = (cx - left) * Z
    pcy = (cy - top) * Z
    rx = (x1 - x0 + 1) / 2.0 * Z + 18
    ry = (y1 - y0 + 1) / 2.0 * Z + 18
    d.ellipse([pcx - rx, pcy - ry, pcx + rx, pcy + ry], outline=(255, 40, 40), width=5)
    # text
    d.rectangle([0, 0, crop_w * Z, 68], fill=(0, 0, 0))
    d.text((12, 4), title, font=font, fill=(255, 255, 255))
    d.text((12, 38), sub, font=font_s, fill=(255, 230, 120))
    # coords corner
    lx = (x0 - left) * Z
    ly = (y0 - top) * Z
    d.rectangle([lx, ly, (x1 - left + 1) * Z - 1, (y1 - top + 1) * Z - 1], outline=(255, 255, 0), width=2)
    path = OUT + "\\" + name
    crop.save(path)
    print("saved", path, crop.size)

# 1. Soul Skull (green skull) 2x2 @ top-left (4085, 908), occupies 4085-4086 x 908-909
make("quest_greenskull.png", 4085, 908, 4086, 909,
     "绿色骷髅头 Soul Skull (2x2)",
     "左上角坐标 (4085, 908)  占地 x4085-4086, y908-909  奖励: Aaron's Protection Stone")

# 2. Hanging Soul Skelly 3x3 @ top-left (4233, 985), occupies 4233-4235 x 985-987
make("quest_hangingskelly.png", 4233, 985, 4235, 987,
     "绿色悬挂骷髅 Hanging Soul Skelly (3x3)",
     "左上角坐标 (4233, 985)  占地 x4233-4235, y985-987  奖励: Farron Dart")

# 3. Amber Stone Block cluster @ (4082-4085, 1118-1125)
make("quest_amber.png", 4082, 1118, 4085, 1125,
     "散落的琥珀石块 Amber Stone Block",
     "范围 x4082-4085, y1118-1125 (15格)  中心约 (4084, 1122)  可挖走")
