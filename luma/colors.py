"""Palette generation and file formats. No desktop access."""
import colorsys
import json
from pathlib import Path
from zipfile import ZipFile

ROLES = ("accent", "window", "view", "button", "header", "text", "selection", "link")
STYLES = ("natural", "warm", "twilight", "vivid", "muted", "oled")


def rgb(value):
    return tuple(bytes.fromhex(value[1:]))


def hexcolor(parts):
    return "#" + bytes(round(v) for v in parts).hex()


def mix(a, b, t):
    return hexcolor(x * (1 - t) + y * t for x, y in zip(rgb(a), rgb(b)))


def hsl(h, s, lightness):
    return hexcolor(v * 255 for v in colorsys.hls_to_rgb(h % 1, lightness, s))


def hue(color):
    return colorsys.rgb_to_hls(*(v / 255 for v in rgb(color)))[0]


def lum(color):
    def linear(c):
        return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
    return sum(k * linear(c / 255) for k, c in zip((.2126, .7152, .0722), rgb(color)))


def contrast(a, b):
    x, y = sorted((lum(a), lum(b)))
    return (y + .05) / (x + .05)


def ink(bg):
    return max(("#ffffff", "#000000"), key=lambda c: contrast(bg, c))


def readable(color, bg, minimum=4.5):
    for i in range(21):
        c = mix(color, ink(bg), i / 20)
        if contrast(c, bg) >= minimum:
            return c
    return ink(bg)


def palette(seed, style="natural", dark=False, tint=30):
    angle = hue(seed)
    dark = dark or style == "oled"
    h, s = {
        "natural": (angle, .73),
        "warm": (.055 + .08 * (angle - .5), .83),
        "twilight": (.72 + .10 * (angle - .5), .64),
        "vivid": (angle + .09, .96),
        "muted": (angle, .28),
        "oled": (angle, .87),
    }[style]
    accent = hsl(h, s, .72 if dark else .54)
    t = tint / 100
    base = "#111218" if dark else "#ffffff"
    def shade(weight):
        return readable(mix(base, accent, weight * t), "#f8f8ff" if dark else "#181923")
    window = shade(.34)
    view = shade(.58) if dark else shade(.05)
    if style == "oled":
        window, view = "#000000", "#0b0b0d"
    return dict(accent=accent, window=window, view=view, button=shade(.69),
                header=shade(.48), text="#f8f8ff" if dark else "#181923",
                selection=accent, link=readable(accent, view))


def extract(image):
    """Rank hue bins by area and chroma. Avoid extremes and near-duplicates."""
    small = image.scaled(60, 60)
    bins = {}
    for y in range(small.height()):
        for x in range(small.width()):
            c = small.pixelColor(x, y)
            h, s, light, a = c.getHslF()
            if a < .5 or s < .09 or not .07 < light < .94:
                continue
            weight = s * (.2 + min(light, 1-light))
            group = bins.setdefault(round(h * 30) % 30, [0., 0., 0., 0.])
            group[0] += weight
            for i, v in enumerate(c.getRgb()[:3]):
                group[i+1] += weight * v
    result = []
    for weight, *channels in sorted(bins.values(), reverse=True):
        color = hexcolor(v / weight for v in channels)
        if all(abs((hue(color) - hue(c) + .5) % 1 - .5) > .052 for c in result):
            result.append(color)
    return result[:7] or ["#5266d9"]


def triplet(c):
    return ",".join(map(str, rgb(c)))


def scheme(p, name):
    lines = ["[General]", f"Name={name}", f"ColorScheme={name}",
             "shadeSortColumn=true", "", "[KDE]", "contrast=4"]
    accent = p["accent"]
    for group, role in (("Window","window"), ("View","view"), ("Header","header"),
                        ("Header][Inactive","window"), ("Button","button"),
                        ("Selection","selection"), ("Tooltip","view"),
                        ("Complementary","window")):
        bg = p[role]
        fg = ink(bg) if role == "selection" else p["text"]
        values = dict(BackgroundNormal=bg, BackgroundAlternate=mix(bg, fg, .055),
                      ForegroundNormal=fg, ForegroundInactive=mix(bg, fg, .64),
                      ForegroundActive=accent, ForegroundLink=p["link"],
                      ForegroundVisited=readable("#9851bd", bg),
                      ForegroundPositive=readable("#1b9654", bg),
                      ForegroundNegative=readable("#db3346", bg),
                      ForegroundNeutral=readable("#da890c", bg),
                      DecorationFocus=accent, DecorationHover=mix(accent, fg, .13))
        lines.extend(["", f"[Colors:{group}]"])
        lines.extend(f"{k}={triplet(v)}" for k,v in values.items())
    lines.extend(["", "[WM]", "activeBackground="+triplet(p["header"]),
                  "activeForeground="+triplet(p["text"]),
                  "inactiveBackground="+triplet(p["window"]),
                  "inactiveForeground="+triplet(mix(p["window"], p["text"], .7))])
    return "\n".join(lines)+"\n"


def konsole(p, name):
    bg, fg = p["view"], p["text"]
    data = ["[General]", f"Description={name}", "Opacity=1"]
    for suffix in ("", "Intense", "Faint"):
        values = [bg, "#df4a60", "#16ad75", "#dda128", p["accent"], "#af68e0", "#12acb9", fg]
        for key, color in [("Background", bg), ("Foreground", fg)] + list(
                (f"Color{i}", readable(c, bg, 3.1)) for i,c in enumerate(values)):
            data.extend(["", f"[{key}{suffix}]", "Color="+triplet(color)])
    return "\n".join(data)+"\n"


def export_kit(path: Path, p):
    def mapped(keys):
        return {key:p[value] for key,value in keys.items()}
    gtk = mapped(dict(theme_bg_color="window",theme_fg_color="text",
                      theme_base_color="view",theme_text_color="text",
                      theme_selected_bg_color="selection",accent_color="link",
                      accent_bg_color="accent",window_bg_color="window",
                      window_fg_color="text",view_bg_color="view",view_fg_color="text"))
    gtk.update(theme_selected_fg_color=ink(p["selection"]), accent_fg_color=ink(p["accent"]))
    firefox = mapped(dict(frame="header",tab_background_text="text",toolbar="window",
                          toolbar_text="text",toolbar_field="view",toolbar_field_text="text",
                          popup="window",popup_text="text",icons="accent",tab_line="accent"))
    chrome = mapped(dict(frame="header",toolbar="window",tab_text="text",ntp_background="view",
                         ntp_text="text",ntp_link="link",bookmark_text="text"))
    with ZipFile(path,"w") as z:
        z.writestr("Luma.colors", scheme(p, "Luma"))
        z.writestr("Luma.colorscheme", konsole(p, "Luma"))
        z.writestr("gtk.css", "".join(f"@define-color {key} {c};\n" for key,c in gtk.items()))
        for folder, colors in [("Firefox",firefox), ("Chromium",{k:rgb(v) for k,v in chrome.items()})]:
            z.writestr(folder+"/manifest.json", json.dumps({
                "manifest_version": 2, "name":"Luma", "version":"1.0",
                "theme":{"colors":colors}}, indent=2))


def folder_svg(color):
    light = mix(color,"#ffffff",.44)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">
    <defs><linearGradient id="g" x2="0" y2="1">
    <stop stop-color="{light}"/><stop offset="1" stop-color="{color}"/>
    </linearGradient></defs>
    <path d="M3 15 Q3 9 9 9 H25 L32 15 H55 Q61 15 61 21 V48 Q61 54 55 54 H9 Q3 54 3 48Z" fill="{color}"/>
    <rect x="7" y="19" width="50" height="30" rx="3" fill="white"/>
    <rect x="2" y="23" width="60" height="33" rx="5" fill="url(#g)"/>
    </svg>"""
