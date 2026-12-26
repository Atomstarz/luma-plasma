"""Original scalable wallpaper designs drawn by Qt."""
from functools import lru_cache

from PyQt5.QtCore import QRectF
from PyQt5.QtGui import QImage, QPainter, QColor, QPainterPath, QLinearGradient, QRadialGradient

WALLS = {
    "iris": "4540bf 9586fc ffaccb ffe0af d265ce 8141d4 27219d 11135c",
    "fjord": "12296d 408cea 8be2ff f3ffe7 43bed5 1373b4 163e94 0c164d",
    "peach": "ef636d ffab95 ffd59c fff1c7 ff846b e24266 97215d 431647",
    "pine": "114848 4ea990 b3eab2 fff9bd 21ada4 017c7b 07505d 05253c",
    "night": "060924 241650 6145b2 e79bea 554ab8 342878 0d164a 080c2a",
    "sand": "6e5d60 b5917c edc895 fff0cd d68058 a8503f 6d3741 291d32"
}


@lru_cache(maxsize=10)
def render(key, width=1280):
    c = [QColor("#"+v) for v in WALLS[key].split()]
    img = QImage(width, round(width * 9 / 16), QImage.Format_RGB32)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(width / 1600, img.height() / 900)
    sky = QLinearGradient(380, -30, 1060, 770)
    for t,i in ((0,0),(.32,1),(.64,2),(.82,3),(1,4)):
        sky.setColorAt(t, c[i])
    p.fillRect(0,0,1600,900,sky)
    glow = QRadialGradient(1200,385,470)
    glow.setColorAt(0,c[3])
    clear = QColor(c[3])
    clear.setAlpha(0)
    glow.setColorAt(1,clear)
    p.fillRect(0,0,1600,900,glow)
    if key in ("pine","night","sand"):
        p.setPen(QColor(0,0,0,0))
        p.setBrush(c[3])
        p.drawEllipse(QRectF(1130,284,138,138))

    def wave(y, points, gradient, stops):
        path = QPainterPath()
        path.moveTo(-2, y)
        for i in range(0,len(points),6):
            path.cubicTo(*points[i:i+6])
        path.lineTo(1601,902)
        path.lineTo(-2,902)
        path.closeSubpath()
        g = QLinearGradient(*gradient)
        for t,idx in stops:
            g.setColorAt(t, c[idx])
        p.fillPath(path,g)

    wave(230,[450,170,660,890,1100,540,1320,375,1410,478,1601,240],
         (250,250,560,780), [(0,2),(.43,4),(.85,5),(1,6)])
    wave(510,[480,180,560,950,1070,590,1290,430,1370,360,1601,334],
         (1250,350,1460,790), [(0,3),(.22,2),(.49,4),(.76,5),(1,6)])
    wave(332,[390,270,500,680,820,645,1110,630,1190,460,1601,559],
         (260,288,80,725), [(0,2),(.13,1),(.46,5),(.88,6),(1,7)])
    wave(537,[440,338,555,795,928,674,1190,582,1330,431,1601,447],
         (1160,475,1310,870), [(0,2),(.18,1),(.53,6),(1,7)])
    wave(676,[380,379,670,823,1000,771,1250,734,1420,600,1601,652],
         (660,605,594,911), [(0,1),(.26,0),(.77,6),(1,7)])
    p.end()
    return img
