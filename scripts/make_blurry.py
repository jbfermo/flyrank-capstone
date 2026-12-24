from PIL import Image

img = Image.open("data/images/wolf/" + "pexels-natarajan-m-272680561-12859255.jpg").convert("RGB")
w, h = img.size
tiny = img.resize((24, max(1, round(24 * h / w))))
tiny.resize((640, round(640 * h / w))).save("data/images/wolf/zz_blurred_01.jpg")