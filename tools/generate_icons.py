from PIL import Image, ImageDraw
from pathlib import Path

out = Path("assets")
out.mkdir(exist_ok=True)
S = 512
im = Image.new("RGBA", (S, S), (7, 29, 27, 255))
d = ImageDraw.Draw(im)
# Rounded dark-teal app tile with gold frame
d.rounded_rectangle((12, 12, 500, 500), radius=112, fill=(7, 29, 27, 255), outline=(215, 181, 109, 255), width=14)
# Emerald outer arch and inner mihrab
d.arc((75, 65, 437, 475), 180, 360, fill=(44, 139, 109, 255), width=18)
d.rounded_rectangle((132, 170, 380, 450), radius=118, fill=(11, 40, 35, 255), outline=(215, 181, 109, 255), width=12)
# Crescent
d.ellipse((211, 95, 302, 186), fill=(232, 196, 111, 255))
d.ellipse((239, 78, 322, 164), fill=(7, 29, 27, 255))
# Mosque dome and minarets
d.polygon([(160, 310), (160, 260), (180, 235), (200, 260), (200, 310)], fill=(243, 235, 216, 255))
d.polygon([(312, 310), (312, 260), (332, 235), (352, 260), (352, 310)], fill=(243, 235, 216, 255))
d.polygon([(188, 330), (188, 268), (256, 205), (324, 268), (324, 330)], fill=(243, 235, 216, 255))
d.rectangle((178, 315, 334, 420), fill=(243, 235, 216, 255))
# Central arch silhouette
d.pieslice((204, 275, 308, 408), 180, 360, fill=(11, 40, 35, 255))
d.rectangle((204, 341, 308, 408), fill=(11, 40, 35, 255))
# Kneeling worshipper
d.ellipse((232, 309, 272, 349), fill=(243, 235, 216, 255))
d.polygon([(239, 344), (270, 345), (286, 376), (270, 394), (225, 394), (218, 375)], fill=(243, 235, 216, 255))
d.line((262, 356, 291, 341), fill=(243, 235, 216, 255), width=10)
d.line((251, 355, 277, 337), fill=(243, 235, 216, 255), width=8)
# Emerald base
d.arc((55, 365, 457, 525), 195, 345, fill=(44, 139, 109, 255), width=22)
im.save(out / "prayer_focus_logo.png")
im.save(out / "prayer_focus.ico", format="ICO", sizes=[(256,256),(128,128),(64,64),(48,48),(32,32),(16,16)])
