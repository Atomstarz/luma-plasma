import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")

from PyQt5.QtCore import QTimer
from PyQt5.QtWidgets import QApplication,QSlider,QMessageBox
from luma import model as m,plasma
from luma.ui import Studio,NAV,LANGS
from luma.widgets import Tile


class Ui(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])
        cls.app.setStyle("Fusion")

    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        mock=patch.multiple(m,DATA=Path(tmp.name),HOME=Path(tmp.name)/"luma")
        mock.start()
        self.addCleanup(mock.stop)
        self.win=Studio()
        self.win.resize(980,710)
        self.win.show()
        self.app.processEvents()
        self.addCleanup(self.win.close)

    def test_language_matrix(self):
        for lang in LANGS:
            self.win.lang=lang
            for page in NAV:
                self.win.go(page)
                self.app.processEvents()
                self.assertFalse(self.win.grab().isNull())
                self.assertEqual(self.win.scroll.horizontalScrollBar().maximum(),0,(lang,page))

    def test_draft(self):
        win=self.win
        win.go("walls")
        win.scroll.findChildren(Tile)[1].click()
        self.assertEqual(win.theme["wall"],"fjord")
        win.go("palette")
        win.scroll.findChild(QSlider).setValue(45)
        self.assertEqual(win.theme["tint"],45)
        self.assertFalse(win.store.data["history"])
        win.persist()
        self.assertEqual(m.read(win.state_path)["draft"],win.theme)

    def test_modal_undo(self):
        with patch.object(plasma,"ready",return_value=True),patch.object(plasma,"get",return_value="1"), \
             patch.object(plasma,"put") as put,patch.object(plasma,"bus"):
            QTimer.singleShot(60,lambda:self.app.activeModalWidget().reject())
            self.win.perform({"speed":"2"})
            self.assertEqual(put.call_args.args,("speed","1"))
            self.assertFalse(self.win.store.data["history"])

    def test_schedule(self):
        a,b=m.initial(),m.initial()|dict(wall="peach")
        self.win.data["themes"]={"A":a,"B":b}
        self.win.data["clock"].update(active=True,day_id="A",night_id="B")
        with patch.object(plasma,"ready",return_value=True),patch.object(plasma,"plan",return_value={"speed":"2"}), \
             patch.object(plasma,"get",return_value="1"),patch.object(plasma,"put") as put, \
             patch.object(plasma,"bus"),patch.object(m,"period",side_effect=["day","day","night"]):
            self.win.tick()
            self.win.tick()
            self.win.tick()
            self.assertEqual(put.call_count,2)
            self.assertEqual(self.win.theme,b)
