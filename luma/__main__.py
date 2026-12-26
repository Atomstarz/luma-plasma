import os
import sys
import traceback
from PyQt5.QtCore import Qt, QLockFile
from PyQt5.QtGui import QFont, QFontDatabase
from PyQt5.QtWidgets import QApplication,QMessageBox
from . import model
from .ui import Studio


def main():
    if "--diagnose" in sys.argv:
        from .check import diagnose
        return diagnose()
    os.umask(0o077)
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps)
    app=QApplication(sys.argv)
    app.setApplicationName("Luma")
    app.setDesktopFileName("luma-plasma")
    app.setStyle("Fusion")
    fonts=QFontDatabase().families()
    app.setFont(QFont(next((n for n in ("Inter","Noto Sans","DejaVu Sans") if n in fonts),"Sans Serif")))
    model.HOME.mkdir(parents=True,exist_ok=True)
    lock=QLockFile(str(model.HOME/"studio.lock"))
    lock.setStaleLockTime(0)
    if not lock.tryLock(0):
        QMessageBox.information(None,"Luma","Luma • "+str(model.HOME/"studio.lock"))
        return 1
    try:
        win=Studio()
        win.show()
        return app.exec()
    except Exception as exc:
        traceback.print_exc()
        QMessageBox.critical(None,"Luma",str(exc))
        return 1


if __name__=="__main__":
    sys.exit(main())
