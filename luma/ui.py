"""Luma studio. A draft can be edited without a running Plasma session."""
import os
import random
import re
from copy import deepcopy
from functools import partial
from pathlib import Path
from datetime import datetime

from PyQt5.QtCore import Qt, QTime, QTimer, QSize, QProcess
from PyQt5.QtGui import QIcon, QPixmap, QColor, QFontDatabase
from PyQt5.QtWidgets import (QApplication,QWidget,QLabel,QFrame,QPushButton,QScrollArea,
    QVBoxLayout,QHBoxLayout,QGridLayout,QSizePolicy,QComboBox,QCheckBox,QSlider,
    QColorDialog,QFileDialog,QInputDialog,QMessageBox,QTimeEdit,QDialog)
from . import VERSION, model as m, plasma
from .colors import STYLES, ROLES, hsl, mix, readable, lum, ink, extract, palette, export_kit
from .art import WALLS
from .widgets import LOGO, icon, Preview, Tile
from .i18n import LANGS,tr

NAV = ("home","walls","palette","desk","apps","profiles","schedule","history")


def layout(cls=QVBoxLayout, parent=None, gap=12, margin=0):
    lay = cls(parent)
    lay.setContentsMargins(margin,margin,margin,margin)
    lay.setSpacing(gap)
    return lay


def row(*items,gap=10):
    line = layout(QHBoxLayout,gap=gap)
    for item in items:
        if item is None:
            line.addStretch()
        elif isinstance(item,QHBoxLayout):
            line.addLayout(item)
        else:
            line.addWidget(item)
    return line


def text(s,style="",wrap=False):
    lbl=QLabel(s)
    lbl.setTextFormat(Qt.PlainText)
    lbl.setObjectName(style)
    lbl.setWordWrap(wrap)
    return lbl


def pix(image,w,h):
    item=QLabel()
    item.setFixedSize(w,h)
    pm=QPixmap.fromImage(image).scaled(w,h,Qt.KeepAspectRatioByExpanding,Qt.SmoothTransformation)
    item.setPixmap(pm.copy((pm.width()-w)//2,(pm.height()-h)//2,w,h))
    return item


class Studio(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Luma")
        self.setWindowIcon(QIcon(LOGO))
        self.setObjectName("studio")
        area = QApplication.primaryScreen().availableGeometry()
        self.resize(min(1150,area.width()-45),min(790,area.height()-65))
        self.setMinimumSize(780,520)
        self.outer=layout(QVBoxLayout,self,gap=0)
        self.state_path=m.HOME/"studio.json"
        lang=(os.getenv("LC_ALL") or os.getenv("LC_MESSAGES") or os.getenv("LANG","")).lower()[:2]
        self.data=m.read(self.state_path,dict(lang=lang if lang in LANGS else "ru",
                  themes={},clock=dict(day="08:00",night="20:00",day_id="",night_id="",active=False)))
        self.lang=self.data["lang"]
        self.theme=m.validate(self.data.get("draft",m.initial()))
        self.store=plasma.History()
        self.page="home"
        try:
            self.img=m.picture(self.theme["wall"])
        except (OSError,ValueError):
            self.theme.update(wall="iris",wallpaper=False,lock=False)
            self.img=m.picture("iris")
        self.dialog_open=False
        self.redraw()
        self.timer=QTimer(self)
        self.timer.timeout.connect(lambda:self.guard(self.tick))
        self.timer.start(30000)
        QTimer.singleShot(100,self.startup)

    def startup(self):
        if self.dialog_open:
            return
        if self.store.data["pending"]:
            self.data["clock"]["active"]=False
            if plasma.ready():
                self.guard(self.store.revert)
            self.redraw()
        else:
            self.guard(self.tick)

    def persist(self):
        self.data["draft"]=self.theme
        m.save(self.state_path,self.data)

    def closeEvent(self,event):
        if self.dialog_open:
            event.ignore()
        else:
            self.guard(self.persist)
            super().closeEvent(event)

    def t(self,key):
        return tr(key,self.lang)

    def guard(self,fn,*args):
        try:
            return fn(*args)
        except Exception as exc:
            detail=self.t("contrast") if str(exc)=="contrast" else str(exc)
            self.message(self.t("error")+"\n"+detail, True)
            if self.store.data["pending"]:
                self.redraw()

    def message(self,s,error=False):
        msg=QMessageBox(QMessageBox.Warning if error else QMessageBox.Information,"Luma","",parent=self)
        msg.setTextFormat(Qt.PlainText)
        msg.setText(s)
        msg.exec()

    def btn(self,s,fn,style="",sym=None):
        b=QPushButton(s)
        b.setObjectName(style)
        b.setCursor(Qt.PointingHandCursor)
        if sym:
            color=self.on_accent if style=="primary" else self.fg
            b.setIcon(icon(sym,color))
            b.setIconSize(QSize(17,17))
        b.clicked.connect(lambda _:self.guard(fn))
        return b

    def go(self,dest):
        self.page=dest
        self.redraw()

    def language(self,i):
        self.lang=self.data["lang"]=list(LANGS)[i]
        self.persist()
        self.redraw()

    def appearance(self):
        c=m.colors(self.theme)
        dark=lum(c["window"]) < .32
        neutral="#19191f" if dark else "#fafafd"
        self.bg=mix(neutral,c["accent"],.013)
        self.side=mix(self.bg,c["accent"],.064)
        self.card=mix(self.bg,"#ffffff",.055) if dark else "#ffffff"
        self.fg="#f6f6fc" if dark else "#191921"
        self.dim=mix(self.bg,self.fg,.64)
        self.line=mix(self.bg,self.fg,.13)
        self.accent=readable(c["accent"],self.card,3.0)
        self.on_accent=ink(self.accent)
        self.setStyleSheet(f"""
            QWidget {{font-size:14px;color:{self.fg};}}
            QWidget#studio,QDialog,QMessageBox,QWidget#main {{background:{self.bg};}}
            QWidget#side {{background:{self.side};border-right:1px solid {self.line};}}
            QScrollArea,QScrollArea > QWidget > QWidget {{border:0;background:transparent;}}
            QLabel {{background:transparent;border:none;}}
            QLabel#brand {{font-size:24px;font-weight:700;}}
            QLabel#title {{font-size:27px;font-weight:700;}}
            QLabel#section {{font-size:18px;font-weight:600;}}
            QLabel#small {{font-size:12px;color:{self.dim};}}
            QLabel#group {{font-size:12px;font-weight:600;color:{self.dim};padding-left:12px;}}
            QLabel#note {{font-size:13px;color:{self.dim};}}
            QFrame#card,QFrame#segment {{background:{self.card};border:1px solid {self.line};border-radius:14px;}}
            QFrame#segment {{background:{self.side};border:0;border-radius:10px;}}
            QPushButton,QComboBox,QTimeEdit,QLineEdit {{
                background:{self.card};border:1px solid {self.line};border-radius:9px;
                padding:8px 13px;font-weight:500;min-height:18px;}}
            QPushButton:hover,QComboBox:hover {{background:{self.side};border-color:{self.accent};}}
            QPushButton:pressed {{background:{self.line};}}
            QPushButton#nav,QPushButton#chosen {{text-align:left;padding:10px 11px;font-size:14px;
                border:none;border-radius:9px;background:transparent;}}
            QPushButton#chosen,QPushButton#primary {{background:{self.accent};color:{self.on_accent};border:1px solid {self.accent};}}
            QPushButton#primary:hover {{background:{mix(self.accent,self.on_accent,.14)};}}
            QPushButton#nav:hover {{background:{self.line};}}
            QPushButton#seg,QPushButton#current {{font-size:13px;padding:5px 12px;border:0;border-radius:8px;}}
            QPushButton#seg {{background:transparent;color:{self.dim};}}
            QPushButton:focus,QComboBox:focus {{border:1px solid {self.accent};}}
            QComboBox {{padding:7px 12px;}}
            QComboBox::drop-down {{border:0;width:24px;}}
            QAbstractItemView {{background:{self.card};color:{self.fg};selection-background-color:{self.accent};
                selection-color:{self.on_accent};border:1px solid {self.line};padding:4px;}}
            QCheckBox {{spacing:10px;padding:5px 0;}}
            QCheckBox::indicator {{width:17px;height:17px;border-radius:6px;border:1px solid {self.dim};background:{self.card};}}
            QCheckBox::indicator:checked {{background:{self.accent};border:4px solid {mix(self.accent,self.card,.6)};width:11px;height:11px;}}
            QSlider::groove:horizontal {{background:{self.line};height:5px;border-radius:2px;}}
            QSlider::handle:horizontal {{background:{self.accent};width:18px;margin:-7px 0;border-radius:9px;}}
            QSlider::sub-page:horizontal {{background:{self.accent};}}
            QScrollBar:vertical {{background:transparent;width:8px;}}
            QScrollBar::handle:vertical {{background:{self.line};border-radius:4px;min-height:25px;}}
            QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {{height:0;}}
            QToolTip {{background:{self.card};color:{self.fg};}}
        """)

    def redraw(self,keep=False):
        offset=self.scroll.verticalScrollBar().value() if keep and hasattr(self,"scroll") else 0
        if self.outer.count():
            prev=self.outer.takeAt(0).widget()
            prev.hide()
            prev.deleteLater()
        self.appearance()
        wrap=QWidget()
        self.outer.addWidget(wrap)
        split=layout(QHBoxLayout,wrap,0)
        side=QFrame()
        side.setObjectName("side")
        side.setFixedWidth(212 if self.width()>950 else 183)
        split.addWidget(side)
        nav=layout(QVBoxLayout,side,5,14)
        logo=QLabel()
        logo.setPixmap(QIcon(LOGO).pixmap(39,39))
        header=row(logo,text("Luma","brand"),None)
        header.setContentsMargins(8,9,0,14)
        nav.addLayout(header)
        for tag in NAV:
            if tag in ("home","profiles"):
                nav.addSpacing(9)
                nav.addWidget(text(self.t("studio" if tag=="home" else "library"),"group"))
                nav.addSpacing(2)
            here=tag==self.page
            button=self.btn("  "+self.t(tag),partial(self.go,tag),"chosen" if here else "nav")
            button.setIcon(icon(tag,self.on_accent if here else self.fg))
            button.setIconSize(QSize(19,19))
            nav.addWidget(button)
        nav.addStretch()
        lang=QComboBox()
        for name in LANGS.values():
            lang.addItem(icon("globe",self.dim),name)
        lang.setCurrentIndex(list(LANGS).index(self.lang))
        lang.activated.connect(lambda i:self.guard(self.language,i))
        nav.addWidget(lang)
        nav.addWidget(text("   v"+VERSION+"  ·  Plasma 6","small"))
        main=QWidget()
        main.setObjectName("main")
        split.addWidget(main,1)
        body=layout(QVBoxLayout,main,0)
        top=row(text(self.t(self.page),"title"),None,
                self.btn(self.t("save"),self.save_theme,"","save"),
                self.btn(self.t("apply"),self.apply,"primary","apply"))
        pad=32 if self.width()>950 else 18
        top.setContentsMargins(pad,24,pad,20)
        body.addLayout(top)
        if self.store.data["pending"]:
            body.addWidget(self.btn(self.t("undo")+" • "+self.store.data["pending"]["time"],self.recover))
        self.scroll=QScrollArea()
        self.scroll.setWidgetResizable(True)
        body.addWidget(self.scroll,1)
        content=QWidget()
        self.scroll.setWidget(content)
        self.area=layout(QVBoxLayout,content,16)
        self.area.setContentsMargins(pad,1,pad,26)
        getattr(self,"page_"+self.page)()
        if self.page!="home":
            self.area.addStretch()
        wrap.show()
        if offset:
            bar=self.scroll.verticalScrollBar()
            bar.setValue(offset)

    def cardbox(self):
        frame=QFrame()
        frame.setObjectName("card")
        self.area.addWidget(frame)
        return layout(QVBoxLayout,frame,10,16)

    def note(self,key):
        self.area.addWidget(text(self.t(key),"note",True))

    def heading(self,key):
        self.area.addWidget(text(self.t(key),"section"))

    def tile(self,tag,fn,**kwargs):
        return Tile(self.t(tag),lambda _:self.guard(fn),self.fg,self.card,
                    self.line,self.accent,**kwargs)

    def preset(self,key):
        self.theme["style"]=key
        self.theme["overrides"]={}
        if key=="oled":
            self.theme["dark"]=True
        self.redraw(True)

    def mode(self,dark):
        self.theme["dark"]=dark
        if self.theme["style"]=="oled" and not dark:
            self.theme["style"]="natural"
        self.theme["overrides"]={}
        self.redraw(True)

    def shuffle(self):
        self.seed(hsl(random.random(),.78,.53))

    def seed(self,value):
        self.theme.update(seed=value,overrides={})
        self.redraw(True)

    def page_home(self):
        t=self.theme
        preview=Preview(t,self.img,self.lang)
        preview.clicked.connect(self.large)
        self.area.addWidget(preview,1)
        segment=QFrame()
        segment.setObjectName("segment")
        choice=layout(QHBoxLayout,segment,2,3)
        for dark,tag in enumerate(("light","dark")):
            choice.addWidget(self.btn(self.t(tag),partial(self.mode,bool(dark)),
                                      "current" if dark==t["dark"] else "seg",tag))
        self.area.addLayout(row(text(self.t("look"),"section"),None,segment))
        grid=layout(QGridLayout,gap=9)
        for i,tag in enumerate(STYLES):
            c=palette(t["seed"],tag,t["dark"],t["tint"])
            a=c["accent"]
            group=[mix(a,"#ffffff",.58),a,mix(a,"#161133",.47)]
            if tag=="oled":
                group=[a,"#34333a","#08070a"]
            tile=self.tile(tag,partial(self.preset,tag),selected=tag==t["style"],swatches=group)
            tile.setMinimumWidth(84)
            grid.addWidget(tile,0,i)
        self.area.addLayout(grid)
        tools=self.cardbox()
        change=self.btn(self.t("change"),partial(self.go,"walls"))
        info=text(self.t(t["wall"] if t["wall"] in WALLS else "custom"),"note")
        tools.addLayout(row(pix(self.img,66,40),text(self.t("walls")),info,None,change))
        line=QFrame()
        line.setFixedHeight(1)
        line.setStyleSheet("background:"+self.line)
        tools.addWidget(line)
        tools.addLayout(row(self.swatch(m.colors(t)["accent"],partial(self.go,"palette")),
                            text(self.t("accent")),text(m.colors(t)["accent"].upper(),"note"),
                            None,self.btn(self.t("random"),self.shuffle,"","random")))

    def large(self):
        dlg=QDialog(self)
        dlg.setWindowTitle(self.t("preview"))
        preview=Preview(self.theme,self.img,self.lang)
        preview.setMaximumHeight(3000)
        preview.clicked.connect(dlg.accept)
        layout(QVBoxLayout,dlg).addWidget(preview)
        dlg.resize(int(self.width()*.95),int(self.height()*.93))
        dlg.exec()

    def check(self,tag,parent):
        control=QCheckBox(self.t(tag))
        control.setChecked(self.theme[tag])
        control.toggled.connect(lambda v:self.theme.update({tag:v}))
        parent.addWidget(control)
        return control

    def set_wall(self,key):
        self.img=m.picture(key)
        self.theme.update(wall=key,seed=extract(self.img)[0],overrides={},wallpaper=True)
        self.redraw(True)

    def pick(self):
        src=QFileDialog.getOpenFileName(self,self.t("walls"),"","PNG / JPEG / WebP (*.png *.jpg *.jpeg *.webp *.PNG *.JPG *.JPEG *.WEBP)")[0]
        if src:
            m.check(Path(src).stat().st_size <= m.LIMIT)
            self.set_wall(m.add_image(Path(src).read_bytes()))

    def gallery(self,templates=False):
        gallery=layout(QGridLayout,gap=11)
        for i,tag in enumerate(WALLS):
            fn=self.template if templates else self.set_wall
            gallery.addWidget(self.tile(tag,partial(fn,tag),img=m.picture(tag),
                              selected=not templates and tag==self.theme["wall"]),i//3,i%3)
        self.area.addLayout(gallery)

    def page_walls(self):
        self.gallery()
        self.area.addLayout(row(pix(self.img,84,48),text(self.t(self.theme["wall"] if self.theme["wall"] in WALLS else "custom")),
                                None,self.btn(self.t("choose"),self.pick)))
        box=self.cardbox()
        wallpaper=self.check("wallpaper",box)
        motion=self.check("motion",box)
        motion.setEnabled(wallpaper.isChecked())
        wallpaper.toggled.connect(motion.setEnabled)
        self.check("lock",box)

    def swatch(self,color,fn):
        b=self.btn("",fn)
        b.setToolTip(color)
        b.setAccessibleName(color)
        b.setFixedSize(32,32)
        b.setStyleSheet(f"QPushButton{{background:{color};border:1px solid {self.line};border-radius:16px;padding:0}}"
                        f"QPushButton:hover{{border:3px solid {self.dim}}}")
        return b

    def edit(self,role):
        c=QColorDialog.getColor(QColor(m.colors(self.theme)[role]),self,self.t(role))
        if c.isValid():
            self.theme["overrides"][role]=c.name()
            self.redraw(True)

    def page_palette(self):
        preview=Preview(self.theme,self.img,self.lang)
        preview.setFixedHeight(235)
        preview.clicked.connect(self.large)
        self.area.addWidget(preview)
        swatches=[self.swatch(c,partial(self.seed,c)) for c in extract(self.img)[:5]]
        self.area.addLayout(row(text(self.t("source"),"section",True),*swatches,None,
                                self.btn(self.t("auto"),partial(self.seed,self.theme["seed"]))))
        slider=QSlider(Qt.Horizontal)
        slider.setRange(0,100)
        slider.setValue(self.theme["tint"])
        percent=text(str(slider.value())+"%")
        def changed(v):
            self.theme["tint"]=v
            percent.setText(str(v)+"%")
            preview.update()
            for k,btn in role_buttons.items():
                c=m.colors(self.theme)[k]
                btn.setText(c.upper())
                chips[k].setStyleSheet(f"background:{c};border:1px solid {self.line};border-radius:16px;padding:0")
        slider.valueChanged.connect(changed)
        self.area.addLayout(row(text(self.t("tint")),slider,percent))
        box=self.cardbox()
        self.check("colors",box)
        grid=layout(QGridLayout,gap=13)
        role_buttons,chips={},{}
        for i,k in enumerate(ROLES):
            c=m.colors(self.theme)[k]
            btn=self.btn(c.upper(),partial(self.edit,k))
            role_buttons[k]=btn
            chips[k]=self.swatch(c,partial(self.edit,k))
            grid.addLayout(row(chips[k],text(self.t(k),"",True),None,btn),i//2,i%2)
        box.addLayout(grid)

    def combo(self,key,box):
        options=m.OPTIONS.get(key)
        if not options:
            if key=="font":
                items=[s for s in QFontDatabase().families() if re.fullmatch(r"[\w][\w .+()-]{0,100}",s)]
            else:
                items=plasma.catalog(key)
            options=["",*items]
        b=QComboBox()
        b.setFixedWidth(245)
        for item in options:
            title=self.t("keep") if not item else (self.t(item) if key in m.OPTIONS and item.isalpha() else item)
            b.addItem(title,item)
        b.setCurrentIndex(b.findData(self.theme[key]))
        b.activated.connect(lambda _:self.theme.update({key:b.currentData()}))
        box.addLayout(row(text(self.t(key)),None,b))

    def external(self,dest):
        if dest=="launch":
            return plasma.bus("org.kde.plasmashell","/PlasmaShell","org.kde.PlasmaShell","toggleWidgetExplorer")
        if not QProcess.startDetached("kcmshell6",[dest]):
            raise RuntimeError("kcmshell6 • "+dest)

    def page_desk(self):
        self.note("fresh")
        self.heading("panel")
        box=self.cardbox()
        for k in plasma.PANEL:
            self.combo(k,box)
        box=self.cardbox()
        for k in ("plasma","icons","cursor","sound","font","speed","blur"):
            self.combo(k,box)
        self.check("folders",box)
        self.heading("more")
        self.note("external")
        self.area.addLayout(row(*[self.btn(self.t(k),partial(self.external,dest)) for k,dest in
                            [("effects","kcm_kwin_effects"),("decor","kcm_kwindecoration"),("login","kcm_sddm")]],None))

        self.area.addLayout(row(self.btn(self.t("launch"),partial(self.external,"launch")),
                                self.btn(self.t("rules"),partial(self.external,"kcm_kwinrules")),None))

    def page_apps(self):
        self.note("appinfo")
        box=self.cardbox()
        self.check("colors",box)
        self.check("terminal",box)
        self.heading("kit")
        self.note("kitinfo")
        self.area.addLayout(row(self.btn("KDE  ·  GTK  ·  Konsole  ·  Firefox  ·  Chromium    ↓  ZIP",self.kit),None))
        self.heading("more")
        self.note("external")
        self.area.addLayout(row(self.btn("Qt / GTK",partial(self.external,"kcm_style")),
                                self.btn(self.t("icons"),partial(self.external,"kcm_icons")),None))

    def kit(self):
        file=QFileDialog.getSaveFileName(self,self.t("kit"),"Luma.zip","ZIP (*.zip)")[0]
        if file:
            export_kit(Path(file),m.colors(self.theme))

    def save_theme(self):
        name,ok=QInputDialog.getText(self,"Luma",self.t("name"))
        name=name.strip()
        if ok and name:
            m.check(len(name)<=54 and name.isprintable())
            if name in self.data["themes"] and QMessageBox.question(self,"Luma",self.t("save")+"?")!=QMessageBox.Yes:
                return
            self.data["themes"][name]=deepcopy(m.validate(self.theme))
            self.persist()
            self.go("profiles")

    def load(self,t):
        self.img=m.picture(t["wall"])
        self.theme=deepcopy(t)
        self.go("home")

    def template(self,key):
        t=m.initial()
        style=list(STYLES)[list(WALLS).index(key)]
        t.update(wall=key,seed=extract(m.picture(key))[0],style=style,dark=key in ("night","pine"))
        self.load(t)

    def remove(self,name):
        if QMessageBox.question(self,"Luma",self.t("delete")+"?")==QMessageBox.Yes:
            del self.data["themes"][name]
            if name in (self.data["clock"][k+"_id"] for k in ("day","night")):
                self.data["clock"]["active"]=False
            self.persist()
            self.redraw(True)

    def share(self):
        path=QFileDialog.getSaveFileName(self,self.t("export"),"Luma.json","JSON (*.json)")[0]
        if path:
            m.save(Path(path),m.portable(self.theme))

    def receive(self):
        path=QFileDialog.getOpenFileName(self,self.t("import"),"","JSON (*.json)")[0]
        if path:
            self.load(m.unpack(m.read(Path(path))))

    def page_profiles(self):
        self.area.addLayout(row(self.btn(self.t("import"),self.receive),
                                self.btn(self.t("export"),self.share),None))
        self.note("share")
        if not self.data["themes"]:
            self.note("empty")
        for name,t in self.data["themes"].items():
            box=self.cardbox()
            box.addLayout(row(self.swatch(m.colors(t)["accent"],partial(self.load,t)),text(name,"",True),None,
                              self.btn(self.t("load"),partial(self.load,t)),self.btn(self.t("delete"),partial(self.remove,name))))
        self.heading("builtin")
        self.gallery(True)

    def page_schedule(self):
        self.note("timing")
        clock=deepcopy(self.data["clock"])
        box=self.cardbox()
        active=QCheckBox(self.t("active"))
        active.setChecked(clock["active"])
        box.addWidget(active)
        times={}
        profiles={}
        for key in ("day","night"):
            tm=times[key]=QTimeEdit(QTime.fromString(clock[key],"HH:mm"))
            tm.setDisplayFormat("HH:mm")
            combo=profiles[key]=QComboBox()
            combo.addItems(self.data["themes"].keys())
            combo.setFixedWidth(220)
            if clock[key+"_id"] in self.data["themes"]:
                combo.setCurrentText(clock[key+"_id"])
            elif key=="night" and combo.count()>1:
                combo.setCurrentIndex(1)
            box.addLayout(row(text(self.t(key)),None,tm,combo))

        def update():
            clock["active"]=active.isChecked()
            for key in times:
                clock[key]=times[key].time().toString("HH:mm")
                clock[key+"_id"]=profiles[key].currentText()
            if clock["active"]:
                if clock["day"]==clock["night"] or clock["day_id"]==clock["night_id"]:
                    self.message(self.t("need"))
                    return
                if not plasma.ready():
                    self.message(self.t("nokde"))
                    return
            clock.pop("last",None)
            self.data["clock"]=clock
            self.persist()
            self.tick()
            self.message(self.t("done"))
        box.addLayout(row(None,self.btn(self.t("save")+" · "+self.t("schedule"),update,"primary")))

    def tick(self):
        clock=self.data["clock"]
        if not clock["active"] or self.dialog_open or QApplication.activeModalWidget():
            return
        phase=m.period(datetime.now().strftime("%H:%M"),clock["day"],clock["night"])
        if clock.get("last")==phase:
            return
        try:
            t=deepcopy(self.data["themes"][clock[phase+"_id"]])
            img=m.picture(t["wall"])
            if not plasma.ready():
                raise RuntimeError(self.t("nokde"))
            self.store.begin(plasma.plan(t))
            self.store.commit()
            self.theme,self.img=t,img
            clock["last"]=phase
            self.redraw()
        except Exception:
            clock["active"]=False
            self.redraw()
            raise
        finally:
            self.persist()

    def page_history(self):
        self.note("histinfo")
        if self.store.data["original"]:
            self.area.addLayout(row(self.btn(self.t("back"),partial(self.perform,self.store.data["original"])),None))
        for rec in self.store.data["history"]:
            box=self.cardbox()
            box.addLayout(row(text(rec["time"].replace("T","   ")),None,
                              self.btn(self.t("restore"),partial(self.perform,rec["before"]))))

    def recover(self):
        if not plasma.ready():
            self.message(self.t("nokde"))
            return
        self.store.revert()
        self.redraw()

    def apply(self):
        if not plasma.ready():
            self.message(self.t("nokde"))
            return
        self.perform(plasma.plan(self.theme))

    def perform(self,values):
        if self.store.data["pending"]:
            self.recover()
            return
        if not plasma.ready():
            self.message(self.t("nokde"))
            return
        self.dialog_open=True
        try:
            self.store.begin(values)
            dlg=QMessageBox(self)
            dlg.setWindowTitle("Luma")
            yes=dlg.addButton(self.t("yes"),QMessageBox.AcceptRole)
            no=dlg.addButton(self.t("undo"),QMessageBox.RejectRole)
            dlg.setDefaultButton(no)
            dlg.setEscapeButton(no)
            remaining=15
            def count():
                nonlocal remaining
                dlg.setText(self.t("confirm")+f"  {remaining}")
                if remaining<=0:
                    dlg.reject()
                remaining-=1
            timer=QTimer(dlg)
            timer.setTimerType(Qt.PreciseTimer)
            timer.timeout.connect(count)
            count()
            timer.start(1000)
            dlg.exec()
            timer.stop()
            if dlg.clickedButton()==yes:
                self.store.commit()
                self.persist()
        finally:
            self.dialog_open=False
            if self.store.data["pending"]:
                self.store.revert()
            self.redraw(True)
