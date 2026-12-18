"""Draws the GUI icons and writes nostale_tools/icons.py (base64 PNG).
Dev tool only - needs cairocffi:  pip install cairocffi ; python tools/make_icons.py
All icons are original drawings made for this project."""
import base64, io, math, os
import cairocffi as cairo

SIZES = (18, 24, 44)
COL = {"home": "#d6aa4c", "archive": "#d6aa4c", "database": "#7cc4ff", "search": "#b7a0ff",
       "info": "#9aa1ad", "folder": "#e6bf68", "dat": "#7cc4ff", "lst": "#9aa1ad", "globe": "#6fd3b0",
       "items": "#e8a05a", "looks": "#f07fb0", "monsters": "#ff6b6b", "drops": "#e6bf68",
       "quests": "#d6c28a", "skills": "#b7a0ff", "cards": "#6fd3b0", "maps": "#7cc4ff",
       "build": "#1a1406", "export": "#e8eaee", "open": "#1a1406", "ok": "#5fd38a", "warn": "#ff6b6b",
       "image": "#f07fb0", "sound": "#6fd3b0", "model": "#e8a05a", "text": "#7cc4ff"}

def rgb(h): return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))

def rr(c, x, y, w, h, r):
    c.new_sub_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2); c.close_path()

# every icon is drawn on a 24 x 24 grid
def home(c):
    c.move_to(3, 11.5); c.line_to(12, 4); c.line_to(21, 11.5); c.stroke()
    c.move_to(5.5, 10); c.line_to(5.5, 20); c.line_to(18.5, 20); c.line_to(18.5, 10); c.stroke()
    rr(c, 10, 14, 4, 6, 1); c.fill()
def archive(c):
    rr(c, 3, 4, 18, 5, 1.5); c.stroke(); rr(c, 4.5, 9, 15, 11, 1.5); c.stroke()
    c.move_to(10, 13); c.line_to(14, 13); c.stroke()
def database(c):
    c.save(); c.translate(12, 6); c.scale(8, 2.6); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore(); c.stroke()
    for y in (12, 18):
        c.save(); c.translate(12, y - 6); c.scale(8, 2.6); c.arc(0, 0, 1, 0, math.pi); c.restore(); c.stroke()
    c.move_to(4, 6); c.line_to(4, 18); c.stroke(); c.move_to(20, 6); c.line_to(20, 18); c.stroke()
def search(c):
    c.arc(10.5, 10.5, 6, 0, 2 * math.pi); c.stroke(); c.set_line_width(3); c.move_to(15, 15); c.line_to(20.5, 20.5); c.stroke()
def info(c):
    c.arc(12, 12, 9, 0, 2 * math.pi); c.stroke(); c.arc(12, 7.8, 1.4, 0, 2 * math.pi); c.fill()
    c.set_line_width(2.4); c.move_to(12, 11); c.line_to(12, 17.5); c.stroke()
def folder(c):
    c.move_to(3, 6.5); c.line_to(9, 6.5); c.line_to(11, 8.5); c.line_to(21, 8.5); c.line_to(21, 19); c.line_to(3, 19); c.close_path(); c.fill()
def doc(c, label):
    c.move_to(6, 3); c.line_to(14, 3); c.line_to(19, 8); c.line_to(19, 21); c.line_to(6, 21); c.close_path(); c.stroke()
    c.move_to(14, 3); c.line_to(14, 8); c.line_to(19, 8); c.stroke()
    for i in range(label):
        c.move_to(8.5, 12 + i * 3); c.line_to(16.5 - (i % 2) * 3, 12 + i * 3); c.stroke()
def dat(c): doc(c, 3)
def lst(c):
    for i in range(4):
        c.arc(5, 6 + i * 4, 1.3, 0, 2 * math.pi); c.fill(); c.move_to(8.5, 6 + i * 4); c.line_to(20, 6 + i * 4); c.stroke()
def text(c): doc(c, 3)
def globe(c):
    c.arc(12, 12, 9, 0, 2 * math.pi); c.stroke()
    c.save(); c.translate(12, 12); c.scale(4, 9); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore(); c.stroke()
    c.move_to(3, 12); c.line_to(21, 12); c.stroke()
def items(c):  # sword
    c.move_to(19.5, 3.5); c.line_to(21, 3); c.line_to(20.5, 4.5); c.line_to(9, 16); c.line_to(8, 15); c.close_path(); c.fill_preserve(); c.stroke()
    c.set_line_width(2.4); c.move_to(5.5, 12.5); c.line_to(11.5, 18.5); c.stroke()
    c.move_to(8.5, 15.5); c.line_to(4, 20); c.stroke()
def looks(c):  # crown
    c.move_to(3, 8); c.line_to(7.5, 13); c.line_to(12, 5); c.line_to(16.5, 13); c.line_to(21, 8); c.line_to(19, 18); c.line_to(5, 18); c.close_path(); c.fill()
    rr(c, 5, 19.5, 14, 2, 1); c.fill()
def monsters(c):  # paw
    c.save(); c.translate(12, 15.5); c.scale(5, 4.2); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore(); c.fill()
    for x, y in ((5, 9.5), (9, 5.5), (15, 5.5), (19, 9.5)):
        c.save(); c.translate(x, y); c.scale(2, 2.4); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore(); c.fill()
def drops(c):  # bag
    c.move_to(9, 4); c.line_to(15, 4); c.line_to(13.5, 7.5); c.line_to(10.5, 7.5); c.close_path(); c.fill()
    c.move_to(10, 8); c.curve_to(3, 12, 3, 21, 12, 21); c.curve_to(21, 21, 21, 12, 14, 8); c.close_path(); c.fill()
    c.set_source_rgba(0.08, 0.09, 0.11, 1); c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(8); c.move_to(9.6, 18); c.show_text("$")
def quests(c):  # scroll
    rr(c, 6, 4, 12, 16, 2); c.stroke(); c.arc(6, 18, 2.5, 0, 2 * math.pi); c.fill(); c.arc(18, 6, 2.5, 0, 2 * math.pi); c.fill()
    for y in (9, 12, 15): c.move_to(9, y); c.line_to(15, y); c.stroke()
def skills(c):  # star
    c.move_to(12, 2.5)
    for i in range(1, 10):
        r = 9.5 if i % 2 == 0 else 4.2; a = -math.pi / 2 + i * math.pi / 5
        c.line_to(12 + r * math.cos(a), 12.5 + r * math.sin(a))
    c.close_path(); c.fill()
def cards(c):
    c.save(); c.translate(12, 12); c.rotate(-0.2); rr(c, -7, -9, 13, 17, 2); c.restore(); c.stroke()
    c.save(); c.translate(13.5, 12.5); c.rotate(0.15); rr(c, -6, -8.5, 12, 16, 2); c.restore(); c.fill()
def maps(c):  # pin
    c.move_to(12, 21.5); c.curve_to(6, 14, 4.5, 11, 4.5, 9.5); c.arc(12, 9.5, 7.5, math.pi, 2 * math.pi)
    c.curve_to(19.5, 11, 18, 14, 12, 21.5); c.close_path(); c.fill()
    c.set_source_rgba(0.08, 0.09, 0.11, 1); c.arc(12, 9.5, 3, 0, 2 * math.pi); c.fill()
def build(c):  # hammer
    c.set_line_width(2.6); c.move_to(5, 20); c.line_to(13.5, 11.5); c.stroke()
    c.save(); c.translate(15.5, 8.5); c.rotate(math.pi / 4); rr(c, -6, -2.6, 12, 5.2, 1); c.restore(); c.fill()
def export(c):
    c.move_to(12, 15); c.line_to(12, 3.5); c.stroke(); c.move_to(7.5, 8); c.line_to(12, 3.5); c.line_to(16.5, 8); c.stroke()
    c.move_to(4, 13); c.line_to(4, 20); c.line_to(20, 20); c.line_to(20, 13); c.stroke()
def open_(c): folder(c)
def ok(c):
    c.arc(12, 12, 9, 0, 2 * math.pi); c.fill(); c.set_source_rgba(0.08, 0.09, 0.11, 1); c.set_line_width(2.6)
    c.move_to(7.5, 12.5); c.line_to(10.5, 15.5); c.line_to(16.5, 9); c.stroke()
def warn(c):
    c.move_to(12, 3); c.line_to(21.5, 20); c.line_to(2.5, 20); c.close_path(); c.fill()
    c.set_source_rgba(0.08, 0.09, 0.11, 1); c.set_line_width(2.4); c.move_to(12, 9); c.line_to(12, 14); c.stroke()
    c.arc(12, 17, 1.3, 0, 2 * math.pi); c.fill()
def image(c):
    rr(c, 3, 5, 18, 14, 2); c.stroke(); c.arc(8.5, 9.5, 1.8, 0, 2 * math.pi); c.fill()
    c.move_to(4, 18); c.line_to(10, 12); c.line_to(14, 16); c.line_to(16.5, 13.5); c.line_to(20, 17); c.line_to(20, 18); c.close_path(); c.fill()
def sound(c):
    c.move_to(4, 9.5); c.line_to(8, 9.5); c.line_to(13, 5); c.line_to(13, 19); c.line_to(8, 14.5); c.line_to(4, 14.5); c.close_path(); c.fill()
    c.arc(13, 12, 4, -0.9, 0.9); c.stroke(); c.arc(13, 12, 7.5, -0.9, 0.9); c.stroke()
def model(c):  # cube
    c.move_to(12, 3); c.line_to(20, 7.5); c.line_to(20, 16.5); c.line_to(12, 21); c.line_to(4, 16.5); c.line_to(4, 7.5); c.close_path(); c.stroke()
    c.move_to(4, 7.5); c.line_to(12, 12); c.line_to(20, 7.5); c.stroke(); c.move_to(12, 12); c.line_to(12, 21); c.stroke()

ICONS = {"home": home, "archive": archive, "database": database, "search": search, "info": info,
         "folder": folder, "dat": dat, "lst": lst, "text": text, "globe": globe, "items": items, "looks": looks,
         "monsters": monsters, "drops": drops, "quests": quests, "skills": skills, "cards": cards, "maps": maps,
         "build": build, "export": export, "open": open_, "ok": ok, "warn": warn, "image": image,
         "sound": sound, "model": model}

def render(name, size):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size); c = cairo.Context(s)
    c.scale(size / 24, size / 24); c.set_source_rgb(*rgb(COL[name])); c.set_line_width(1.9)
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    ICONS[name](c)
    b = io.BytesIO(); s.write_to_png(b); return base64.b64encode(b.getvalue()).decode()

def app_icon(size):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size); c = cairo.Context(s); c.scale(size / 64, size / 64)
    c.move_to(32, 3)
    for i in range(1, 6):
        a = -math.pi / 2 + i * math.pi / 3; c.line_to(32 + 29 * math.cos(a), 32 + 29 * math.sin(a))
    c.close_path()
    g = cairo.LinearGradient(0, 0, 64, 64); g.add_color_stop_rgb(0, *rgb("#e6bf68")); g.add_color_stop_rgb(1, *rgb("#a77a22"))
    c.set_source(g); c.fill()
    c.set_source_rgb(*rgb("#14161b")); c.set_line_width(4.5); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    rr(c, 17, 21, 30, 9, 2.5); c.stroke(); rr(c, 19.5, 30, 25, 14, 2.5); c.stroke(); c.move_to(28, 36.5); c.line_to(36, 36.5); c.stroke()
    b = io.BytesIO(); s.write_to_png(b); return base64.b64encode(b.getvalue()).decode()

out = ['"""GUI icons as base64 PNG. Generated by tools/make_icons.py - do not edit by hand.\n'
       'Original drawings made for this project (MIT, like the rest of the code)."""', "", "ICONS = {"]
for n in ICONS:
    out.append(f'    "{n}": {{' + ", ".join(f'{sz}: "{render(n, sz)}"' for sz in SIZES) + "},")
out.append("}")
out.append(f'APP = {{32: "{app_icon(32)}", 64: "{app_icon(64)}", 128: "{app_icon(128)}"}}')
path = os.path.join(os.path.dirname(__file__), "..", "nostale_tools", "icons.py")
open(path, "w").write("\n".join(out) + "\n")

# contact sheet for checking
sheet = cairo.ImageSurface(cairo.FORMAT_RGB24, 60 * 13, 140); c = cairo.Context(sheet); c.set_source_rgb(*rgb("#1c1f26")); c.paint()
for i, n in enumerate(ICONS):
    s = cairo.ImageSurface.create_from_png(io.BytesIO(base64.b64decode(render(n, 44))))
    c.set_source_surface(s, 8 + (i % 13) * 60, 8 + (i // 13) * 60); c.paint()
s = cairo.ImageSurface.create_from_png(io.BytesIO(base64.b64decode(app_icon(64))))
sheet.write_to_png("/tmp/icons_sheet.png")
print(len(open(path).read()), "bytes")
