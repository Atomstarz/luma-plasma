"""Versioned portable profiles. Image references are never arbitrary paths."""
import base64
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path

from PyQt5.QtCore import QBuffer, QIODevice, QByteArray
from PyQt5.QtGui import QImageReader
from .art import WALLS, render
from .colors import ROLES, STYLES, palette

DATA = Path(os.getenv("XDG_DATA_HOME") or Path.home()/".local/share").absolute()
CONFIG = Path(os.getenv("XDG_CONFIG_HOME") or Path.home()/".config").absolute()
HOME = DATA / "luma-plasma"
LIMIT = 32 * 1024 * 1024
OPTIONS = {
    "location": ("", "top","bottom","left","right"),
    "floating": ("", "on","off"),
    "opacity": ("", "adaptive","opaque","translucent"),
    "height": ("", "32","40","48","56","64"),
    "blur": ("","on","off"),
    "speed": ("","0","0.5","1","1.5","2"),
}
NAMES = ("icons", "cursor", "plasma", "font", "sound")
FLAGS = ("colors", "wallpaper", "motion", "lock", "terminal", "folders")


def atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as stream:
            stream.write(data if isinstance(data,bytes) else data.encode())
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp,path)
    finally:
        Path(tmp).unlink(missing_ok=True)


def save(path, doc):
    atomic(path, json.dumps(doc,ensure_ascii=False,indent=2))


def read(path, fallback=None):
    if not path.exists():
        return fallback
    if path.stat().st_size > LIMIT*2:
        raise ValueError("File too large")
    return json.loads(path.read_text(encoding="utf-8"))


def initial():
    return dict(version=1, wall="iris", style="natural", seed="#6752dc", dark=False,
                tint=24, overrides={}, colors=True, wallpaper=True, motion=False,
                lock=False, terminal=False, folders=False, **{key:"" for key in (*OPTIONS,*NAMES)})


def colors(theme):
    return palette(theme["seed"],theme["style"],theme["dark"],theme["tint"]) | theme["overrides"]


def check(ok):
    if not ok:
        raise ValueError("Invalid Luma profile or image")


def validate(t):
    check(type(t) is dict and t.keys() == initial().keys() and t["version"] == 1)
    check(all(type(t[k]) is bool for k in (*FLAGS,"dark")))
    check(t["style"] in STYLES and type(t["tint"]) is int and 0 <= t["tint"] <= 100)
    check(type(t["wall"]) is str and (t["wall"] in WALLS or re.fullmatch("[a-f0-9]{64}",t["wall"])))
    check(type(t["overrides"]) is dict and set(t["overrides"]).issubset(ROLES))
    for value in [t["seed"], *t["overrides"].values()]:
        check(isinstance(value,str) and re.fullmatch("#[0-9a-fA-F]{6}",value))
    for k,options in OPTIONS.items():
        check(t[k] in options)
    for k in NAMES:
        check(isinstance(t[k],str) and (not t[k] or re.fullmatch(r"[\w][\w .+()-]{0,100}",t[k])))
    return t


def decode(data):
    check(0 < len(data) <= LIMIT)
    buf = QBuffer()
    buf.setData(QByteArray(data))
    buf.open(QIODevice.ReadOnly)
    reader = QImageReader(buf)
    reader.setAutoTransform(True)
    check(bytes(reader.format()) in (b"png",b"jpeg",b"webp"))
    size = reader.size()
    check(0 < size.width() <= 12000 and 0 < size.height() <= 12000
          and size.width()*size.height() <= 36000000)
    img = reader.read()
    check(not img.isNull())
    return img


def encode(img):
    buf = QBuffer()
    buf.open(QIODevice.WriteOnly)
    check(img.save(buf, "JPG", 96))
    return bytes(buf.data())


def image_path(key):
    check(key in WALLS or re.fullmatch("[a-f0-9]{64}",key))
    return HOME/"walls"/(key+".jpg")


def add_image(data):
    # Re-encode user images to drop metadata and exclude executable formats.
    content = encode(decode(data))
    check(len(content) <= LIMIT)
    key = hashlib.sha256(content).hexdigest()
    atomic(image_path(key),content)
    return key


def picture(key):
    if key in WALLS:
        return render(key)
    return decode(image_path(key).read_bytes())


def materialize(key):
    path = image_path(key)
    if key in WALLS and not path.exists():
        atomic(path,encode(render(key,3200)))
        render.cache_clear()
    check(path.is_file())
    return path


def portable(t):
    doc = {"theme":validate(t)}
    if t["wall"] not in WALLS:
        doc["image"] = base64.b64encode(materialize(t["wall"]).read_bytes()).decode()
    return doc


def unpack(doc):
    check(type(doc) is dict)
    t = validate(doc.get("theme"))
    if t["wall"] not in WALLS:
        check(isinstance(doc.get("image"),str))
        data = base64.b64decode(doc["image"],validate=True)
        check(hashlib.sha256(data).hexdigest() == t["wall"])
        t["wall"] = add_image(data)
    # Only the visual palette and wallpaper are enabled automatically on import.
    for k in (*OPTIONS,*NAMES,"motion","lock","terminal","folders"):
        t[k] = initial()[k]
    return t


def period(now, day, night):
    inside = day <= now < night if day < night else now >= day or now < night
    return "day" if inside else "night"
