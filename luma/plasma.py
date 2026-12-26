"""User-session adapter for Plasma 6.3. No shell, sudo or service restarts."""
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

from PyQt5.QtDBus import QDBusConnection, QDBusMessage
from PyQt5.QtGui import QFont

from . import model as m
from .colors import scheme, konsole, contrast, folder_svg

IMAGE = "org.kde.image"
MOTION = "org.luma.motion"
KEYS = {
    "scheme": ("kdeglobals","General","ColorScheme"),
    "accent": ("kdeglobals","General","AccentColor"),
    "derived": ("kdeglobals","General","accentColorFromWallpaper"),
    "icons": ("kdeglobals","Icons","Theme"),
    "font": ("kdeglobals","General","font"),
    "sound": ("kdeglobals","Sounds","Theme"),
    "cursor": ("kcminputrc","Mouse","cursorTheme"),
    "plasma": ("plasmarc","Theme","name"),
    "speed": ("kdeglobals","KDE","AnimationDurationFactor"),
    "blur": ("kwinrc","Plugins","blurEnabled"),
    "lockImage": ("kscreenlockerrc","Greeter","Wallpaper",IMAGE,"General","Image"),
    "lockPlugin": ("kscreenlockerrc","Greeter","WallpaperPlugin"),
    "terminal": ("konsolerc","Desktop Entry","DefaultProfile"),
}
TOOLS = {
    "scheme": ("plasma-apply-colorscheme","BreezeLight"),
    "icons": ("plasma-changeicons","breeze"),
    "cursor": ("plasma-apply-cursortheme","default"),
    "plasma": ("plasma-apply-desktoptheme","default"),
}
PANEL = ("location","floating","opacity","height")
READ = """
var ds = desktops(), ps = panels(), answer = {walls:{},panels:{}};
for (var i=0;i<ds.length;i++) {
    var d = ds[i];
    if (d.screen < 0) continue;
    var state = {plugin:d.wallpaperPlugin};
    var plugins = ['org.kde.image','org.luma.motion'];
    for (var k=0;k<plugins.length;k++) {
        d.currentConfigGroup = ['Wallpaper', plugins[k], 'General'];
        state[plugins[k]] = String(d.readConfig('Image',''));
    }
    answer.walls[String(d.id)] = state;
}
for(var i=0;i<ps.length;i++) {
    var p=ps[i];
    answer.panels[String(p.id)] = {location:p.location,height:p.height,
        floating:p.floating,opacity:p.opacity};
}
print(JSON.stringify(answer));
"""
WRITE = """
var ds=desktops(), ps=panels(), changed=0;
for(var i=0;i<ds.length;i++) {
    var d=ds[i], item=target.walls[String(d.id)];
    if (!item) continue;
    d.wallpaperPlugin=item.plugin;
    var plugins=['org.kde.image','org.luma.motion'];
    for (var k=0;k<plugins.length;k++) {
        if (item[plugins[k]] === undefined) continue;
        d.currentConfigGroup=['Wallpaper',plugins[k],'General'];
        d.writeConfig('Image',item[plugins[k]]);
    }
    changed++;
}
for(var i=0;i<ps.length;i++) {
    var p=ps[i], item=target.panels[String(p.id)];
    if (!item) continue;
    if (item.location !== undefined) p.location=item.location;
    if (item.height !== undefined) p.height=item.height;
    if (item.floating !== undefined) p.floating=item.floating;
    if (item.opacity !== undefined) p.opacity=item.opacity;
    changed++;
}
print(String(changed));
"""


def run(*args):
    out = subprocess.run(args,capture_output=True,encoding="utf-8",errors="replace", timeout=12)
    if out.returncode:
        raise RuntimeError(args[0]+": "+(out.stderr or out.stdout)[-500:])
    return out.stdout.rstrip("\n")


def bus(service,path,interface,method,*args):
    msg = QDBusMessage.createMethodCall(service,path,interface,method)
    msg.setArguments(list(args))
    reply = QDBusConnection.sessionBus().call(msg,timeout=8000)
    if reply.type() == QDBusMessage.ErrorMessage:
        raise RuntimeError(reply.errorMessage())
    return next(iter(reply.arguments()),"")


def shell(script):
    return bus("org.kde.plasmashell","/PlasmaShell","org.kde.PlasmaShell","evaluateScript",script)


def flags(key):
    filename,*groups,name = KEYS[key]
    args = ["--file",filename]
    for group in groups:
        args += ["--group",group]
    return args+["--key",name]


def get(key):
    absent = "__luma_unset__"
    result = run("kreadconfig6",*flags(key),"--default",absent)
    return None if result == absent else result


def put(key, value):
    tail = ["--delete"] if value is None else ["--",str(value)]
    run("kwriteconfig6",*flags(key),"--notify",*tail)


def catalog(key):
    roots = [m.DATA, *map(Path,(os.getenv("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":"))]
    sub,marker = dict(icons=("icons","index.theme"),cursor=("icons","cursors"),
                      plasma=("plasma/desktoptheme","metadata.json"),
                      sound=("sounds","index.theme"))[key]
    dirs = [root/sub for root in roots]
    if sub == "icons":
        dirs.append(Path.home()/".icons")
    return sorted({p.parent.name for folder in dirs for p in folder.glob("*/"+marker)
                   if re.fullmatch(r"[\w][\w .+()-]{0,100}",p.parent.name)
                   and (key != "icons" or not (p.parent/"cursors").exists()
                        or (p.parent/"apps").is_dir())},key=str.casefold)


def ready():
    return (os.geteuid() != 0 and bool(shutil.which("kreadconfig6"))
            and bool(shutil.which("kwriteconfig6"))
            and QDBusConnection.sessionBus().isConnected()
            and QDBusConnection.sessionBus().interface().isServiceRegistered("org.kde.plasmashell").value())


def install_folders(parent, color):
    if re.fullmatch(r"LumaFolders[a-f0-9]{12}",parent):
        file = m.DATA/"icons"/parent/"index.theme"
        if file.is_file():
            parent = next((s[9:] for s in file.read_text().splitlines() if s.startswith("Inherits=")), "breeze")
    m.check(re.fullmatch(r"[\w][\w .+()-]{0,100}",parent))
    name = "LumaFolders"+hashlib.sha256((parent+color).encode()).hexdigest()[:12]
    root = m.DATA/"icons"/name
    m.atomic(root/"index.theme",f"""[Icon Theme]
Name={name}
Inherits={parent}
Directories=scalable/places

[scalable/places]
Context=Places
Size=64
Type=Scalable
MinSize=16
MaxSize=512
""")
    for item in ("folder", "folder-open"):
        m.atomic(root/"scalable/places"/(item+".svg"),folder_svg(color))
    return name


def plan(theme):
    """Build only the requested keys. No writes to live KDE settings."""
    m.validate(theme)
    p = m.colors(theme)
    result = {}
    name = "Luma"+hashlib.sha256(json.dumps(p,sort_keys=True).encode()).hexdigest()[:12]
    if theme["colors"]:
        if min(contrast(p["text"],p[x]) for x in ("view","window","button","header")) < 3:
            raise ValueError("contrast")
        m.atomic(m.DATA/"color-schemes"/(name+".colors"),scheme(p,name))
        result.update(accent=None,derived="false",scheme=name)
    for k in ("icons","cursor","plasma","sound"):
        if theme[k]:
            if theme[k] not in catalog(k):
                raise ValueError(k+" • "+theme[k])
            result[k] = theme[k]
    if theme["folders"]:
        result["icons"] = install_folders(theme["icons"] or get("icons") or "breeze",p["accent"])
    if theme["font"]:
        font = QFont()
        font.setFamily(theme["font"])
        font.setPointSize(10)
        result["font"] = font.toString()
    if theme["terminal"]:
        m.atomic(m.DATA/"konsole"/(name+".colorscheme"),konsole(p,name))
        m.atomic(m.DATA/"konsole"/(name+".profile"),
                 f"[General]\nName={name}\nParent=FALLBACK/\n[Appearance]\nColorScheme={name}\n")
        result["terminal"] = name+".profile"
    if theme["blur"]:
        result["blur"] = "true" if theme["blur"] == "on" else "false"
    if theme["speed"]:
        result["speed"] = theme["speed"]
    if theme["lock"] or theme["wallpaper"]:
        uri = m.materialize(theme["wall"]).as_uri()
        if theme["lock"]:
            result.update(lockImage=uri,lockPlugin=IMAGE)
        if theme["wallpaper"]:
            plugin = MOTION if theme["motion"] else IMAGE
            if theme["motion"] and not any((d/"plasma/wallpapers"/MOTION/"metadata.json").is_file()
                                           for d in (m.DATA,Path("/usr/share"))):
                raise RuntimeError("org.luma.motion • .deb")
            result["walls"] = {"*":{"plugin":plugin, plugin:uri}}
    fields = {k:theme[k] for k in PANEL if theme[k]}
    if "floating" in fields:
        fields["floating"] = fields["floating"] == "on"
    if "height" in fields:
        fields["height"] = int(fields["height"])
    if fields:
        result["panels"] = {"*":fields}
    return result


def snapshot(target):
    """Resolve screen IDs now. Only remember properties the operation touches."""
    before = {}
    actual = {}
    state = json.loads(shell(READ)) if target.keys() & {"walls","panels"} else {}
    for key,value in target.items():
        if key in ("walls","panels"):
            devices = state[key]
            if not devices or ("*" not in value and not value.keys() <= devices.keys()):
                raise RuntimeError(key+" • Plasma ID")
            actual[key] = dict.fromkeys(devices,value["*"]) if "*" in value else value
            before[key] = {i:{k:devices[i][k] for k in changed} for i,changed in actual[key].items()}
        else:
            before[key] = get(key)
            actual[key] = value
    return before,actual


def apply_values(values, best_effort=False):
    errors = []

    def step(fn,*args):
        try:
            fn(*args)
        except Exception as e:
            if not best_effort:
                raise
            errors.append(str(e))

    def setkey(k,v):
        if k not in TOOLS:
            put(k,v)
            return
        command,default = TOOLS[k]
        requested = v or default
        if requested.startswith("-") or "/" in requested:
            raise ValueError(requested)
        run(command,requested)
        # Some Plasma tools exit successfully when a theme is not found.
        selected = get(k)
        if selected != requested and not (selected is None and requested == default):
            raise RuntimeError(f"{command} • {requested}")
        if v is None:
            put(k,None)

    def layout():
        args = {k:values.get(k,{}) for k in ("walls","panels")}
        count = shell("var target="+json.dumps(args,ensure_ascii=True)+";\n"+WRITE)
        if int(count) != sum(map(len,args.values())):
            raise RuntimeError("Plasma ID")

    # Ensure accent overrides are updated before applying the color file.
    for k in ("derived","accent","scheme","plasma","icons","cursor","sound","font",
              "speed","blur","terminal","lockPlugin","lockImage"):
        if k in values:
            step(setkey,k,values[k])
    if values.keys() & {"blur","speed"}:
        step(bus,"org.kde.KWin","/KWin","org.kde.KWin","reconfigure")
    if values.keys() & {"walls","panels"}:
        step(layout)
    if errors:
        raise RuntimeError("\n".join(errors))


def merge_original(base, old):
    for k,v in old.items():
        if k in ("walls","panels"):
            devices = base.setdefault(k,{})
            for id_,fields in v.items():
                entry = devices.setdefault(id_,{})
                for key,prior in fields.items():
                    entry.setdefault(key,prior)
        else:
            base.setdefault(k,v)


class History:
    def __init__(self, path=None):
        self.path = path or m.HOME/"history.json"
        self.data = m.read(self.path, {"history":[],"original":{},"pending":None})

    def begin(self,target):
        if not ready():
            raise RuntimeError("KDE Plasma 6 • D-Bus")
        if self.data["pending"]:
            raise RuntimeError("Pending rollback")
        before,actual = snapshot(target)
        if not actual:
            raise ValueError("∅")
        self.data["pending"] = {"time":datetime.now().isoformat(timespec="seconds"),"before":before}
        m.save(self.path,self.data)
        try:
            apply_values(actual)
        except Exception:
            self.revert()
            raise

    def commit(self):
        record = self.data["pending"]
        if record:
            data = json.loads(json.dumps(self.data))
            merge_original(data["original"],record["before"])
            data["history"] = [record,*data["history"][:19]]
            data["pending"] = None
            m.save(self.path,data)
            self.data = data

    def revert(self):
        if self.data["pending"]:
            apply_values(self.data["pending"]["before"], best_effort=True)
            data = dict(self.data,pending=None)
            m.save(self.path,data)
            self.data = data
