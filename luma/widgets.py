"""Small, resolution-independent Qt controls used by the editor."""
from pathlib import Path
from PyQt5.QtCore import Qt, QRectF, QSize, QTime
from PyQt5.QtGui import (QColor, QFont, QIcon, QPainter, QPainterPath, QPen,
                         QPixmap, QLinearGradient)
from PyQt5.QtWidgets import QAbstractButton, QSizePolicy
from PyQt5.QtSvg import QSvgRenderer
from .colors import mix, ink, palette, lum
from .i18n import tr
from .model import colors

LOGO = str(Path(__file__).with_name("luma-plasma.svg"))
PATHS = {
    "home":"M4 19V5Q4 3 6 3H18Q20 3 20 5V19Q20 21 18 21H6Q4 21 4 19 M4 10H20M11 10V21",
    "walls":"M3 6Q3 4 5 4H19Q21 4 21 6V18Q21 20 19 20H5Q3 20 3 18ZM3 17L9 11L13 15L16 12L21 17M15 8a1 1 0 1 0 2 0a1 1 0 1 0-2 0",
    "palette":"M12 3a9 9 0 0 0 0 18q3 0 2-3t3-3Q21 15 21 11Q21 3 12 3ZM7 13h.8M9 8h.8M14 7h.8M17 11h.8",
    "desk":"M2 5Q2 3 4 3H20Q22 3 22 5V15Q22 17 20 17H4Q2 17 2 15ZM12 17V21M8 21H16",
    "apps":"M3 4Q3 3 4 3H9Q10 3 10 4V9Q10 10 9 10H4Q3 10 3 9ZM14 3H21V10H14ZM3 14H10V21H3ZM14 14H21V21H14Z",
    "profiles":"M12 2L22 7L12 12L2 7ZM2 12L12 17L22 12M2 17L12 22L22 17",
    "schedule":"M3 12a9 9 0 1 1 18 0a9 9 0 1 1-18 0M12 7V12L16 14",
    "history":"M3 4V10H9M3 10A9 9 0 1 1 5 18M12 7V12L9 15",
    "save":"M5 5Q5 3 7 3H17Q19 3 19 5V21L12 16L5 21Z",
    "apply":"M4 12L9 17L20 6",
    "light":"M7 12a5 5 0 1 1 10 0a5 5 0 1 1-10 0M12 1V3M12 21V23M1 12H3M21 12H23M4 4L5.5 5.5M18.5 18.5L20 20M4 20L5.5 18.5M18.5 5.5L20 4",
    "dark":"M20 15A9 9 0 0 1 9 4A9 9 0 1 0 20 15Z",
    "random":"M3 6H5C11 6 12 18 18 18H21L18 15M21 18L18 21M3 18H5Q7 18 9 15M15 9Q16 6 18 6H21L18 3M21 6L18 9",
    "arrow":"M9 5L16 12L9 19",
    "globe":"M2 12a10 10 0 1 1 20 0a10 10 0 1 1-20 0M2 12H22M12 2Q3 12 12 22Q21 12 12 2",
    "folder":"M2 6Q2 4 4 4H9L12 7H20Q22 7 22 9V18Q22 20 20 20H4Q2 20 2 18Z",
    "search":"M3 10a7 7 0 1 1 14 0a7 7 0 1 1-14 0M15 15L21 21",
    "signal":"M2 8Q12 -1 22 8M5 12Q12 6 19 12M8 16Q12 13 16 16M12 20h.1",
}


def icon(key, color, size=20):
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
           f'<path d="{PATHS[key]}" stroke="{color}" fill="none" stroke-width="1.85" '
           'stroke-linecap="round" stroke-linejoin="round"/></svg>')
    px = QPixmap(size*2,size*2)
    px.fill(Qt.transparent)
    qp = QPainter(px)
    QSvgRenderer(svg.encode()).render(qp)
    qp.end()
    px.setDevicePixelRatio(2)
    return QIcon(px)


def crop(p, img, rect, radius):
    p.save()
    path = QPainterPath()
    path.addRoundedRect(rect,radius,radius)
    p.setClipPath(path)
    scale = max(rect.width()/img.width(),rect.height()/img.height())
    w,h = rect.width()/scale,rect.height()/scale
    p.drawImage(rect,img,QRectF((img.width()-w)/2,(img.height()-h)/2,w,h))
    p.restore()


def painter(widget):
    p = QPainter(widget)
    p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
    p.setPen(Qt.NoPen)
    return p


def box(p,x,y,w,h,r,c):
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(c))
    p.drawRoundedRect(QRectF(x,y,w,h),r,r)


def label(p, text, x,y,w,h, size, color, bold=False, align=Qt.AlignCenter):
    f = QFont(p.font())
    f.setPixelSize(size)
    f.setWeight(QFont.DemiBold if bold else QFont.Normal)
    p.setFont(f)
    p.setPen(QColor(color))
    p.drawText(QRectF(x,y,w,h),align,text)


class Tile(QAbstractButton):
    def __init__(self,title, callback, fg, bg, line, accent, selected=False, img=None, swatches=None):
        super().__init__()
        self.setText(title)
        self.setAccessibleName(title)
        self.setCursor(Qt.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Fixed)
        self.setFixedHeight(144 if img else 91)
        self.clicked.connect(callback)
        self.fg,self.bg,self.line,self.accent = fg,bg,line,accent
        self.img,self.swatches,self.selected = img,swatches,selected

    def paintEvent(self,event):
        p = painter(self)
        w,h = self.width(),self.height()
        edge = self.accent if self.selected or self.underMouse() or self.hasFocus() else self.line
        p.setPen(QPen(QColor(edge),2 if self.selected else 1))
        p.setBrush(QColor(mix(self.bg,self.accent,.07) if self.selected else self.bg))
        p.drawRoundedRect(QRectF(1,1,w-2,h-2),14,14)
        if self.img:
            crop(p,self.img,QRectF(6,6,w-12,h-43),10)
        else:
            d = min(32,(w-20)/2.6)
            for i,c in enumerate(self.swatches):
                x = (w-2.5*d)/2+i*d*.75
                box(p,x-1,31-d/2-1,d+2,d+2,d,c if not i else self.bg)
                box(p,x,31-d/2,d,d,d/2,c)
        if self.selected:
            box(p,w-24,7,17,17,9,self.accent)
            icon("apply",ink(self.accent)).paint(p,w-22,9,13,13)
        label(p,self.text(),3,h-36,w-6,29,12 if w<119 else 13,self.fg,self.selected)
        p.end()


class Preview(QAbstractButton):
    """A model of a workspace. It never screenshots user windows."""
    def __init__(self,theme,img,lang):
        super().__init__()
        self.theme,self.img,self.lang=theme,img,lang
        self.setAccessibleName(tr("preview",lang))
        self.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Expanding)
        self.setMinimumHeight(232)
        self.setMaximumHeight(455)
        self.setCursor(Qt.PointingHandCursor)

    def paintEvent(self,event):
        p = painter(self)
        t=self.theme
        c=colors(t)
        w,h=self.width(),self.height()
        crop(p,self.img,QRectF(0,0,w,h),18)
        # Simulated file manager with a soft ambient shadow.
        s = min((h-58)/190,w/650,1.42)
        p.save()
        p.translate((w-360*s)/2, (h-190*s)/2 + (16 if t["location"]=="top" else -14))
        p.scale(s,s)
        for i in range(17,0,-1):
            box(p,-i,7-i,360+i*2,190+i*2,11+i,QColor(20,10,49,4))
        box(p,0,0,360,190,11,c["window"])
        box(p,0,0,360,38,11,c["header"])
        box(p,0,23,360,15,0,c["header"])
        box(p,108,38,252,152,11,c["view"])
        box(p,108,38,252,116,0,c["view"])
        box(p,108,120,100,70,0,c["view"])
        fg=c["text"]
        for i,col in enumerate(("#ff625d","#ffbf42","#28c944")):
            box(p,14+i*15,14,9,9,5,col)
        label(p,tr("files",self.lang),90,0,180,38,12,fg,True)
        icon("search",fg).paint(p,328,11,15,15)
        box(p,8,49,92,25,6,c["selection"])
        for i,(tag,sym) in enumerate([("main","home"),("docs","folder"),("photos","walls"),("music","apps")]):
            col=fg if i else ink(c["selection"])
            icon(sym,col).paint(p,16,55+31*i,13,13)
            label(p,tr(tag,self.lang),34,49+i*31,70,25,10,col,False,Qt.AlignVCenter|Qt.AlignLeft)
        for i,tag in enumerate(("docs","photos","music")):
            x=126+i*78
            a=c["accent"]
            box(p,x+2,78,24,16,4,a)
            box(p,x+2,83,56,35,5,a)
            box(p,x+5,86,50,21,3,"#ffffff")
            g=QLinearGradient(0,88,0,121)
            g.setColorAt(0,QColor(mix(a,"#ffffff",.4)))
            g.setColorAt(1,QColor(a))
            p.setBrush(g)
            p.drawRoundedRect(QRectF(x,89,60,33),5,5)
            label(p,tr(tag,self.lang),x-9,127,78,25,10,fg)
        p.restore()
        # Panel position and opacity follow the draft.
        side=t["location"] in ("left","right")
        pad=0 if t["floating"]=="off" else 10
        ph=int(t["height"] or 44)*.67
        bg=QColor(c["window"])
        bg.setAlpha({"opaque":255,"translucent":158}.get(t["opacity"],220))
        if side:
            p.translate(w-ph-pad if t["location"]=="right" else pad,pad)
            box(p,0,0,ph,h-2*pad,9,bg)
        else:
            p.translate(pad,pad if t["location"]=="top" else h-pad-ph)
            box(p,0,0,w-2*pad,ph,9 if pad else 0,bg)
        for i,(sym,col) in enumerate([("apps",c["accent"]),("folder","#389cf5"),("globe","#246bf0"),
                                      ("walls","#ec7986"),("desk","#45425c")]):
            x,y = ((ph-18)/2,10+27*i) if side else (10+27*i,(ph-18)/2)
            box(p,x,y,18,18,5,col)
            icon(sym,ink(col)).paint(p,int(x)+2,int(y)+2,14,14)
        if not side:
            icon("signal",fg).paint(p,int(w-2*pad-79),int((ph-16)/2),16,16)
            label(p,QTime.currentTime().toString("HH:mm"),w-2*pad-64,0,60,ph,12,fg,True)
        p.end()
