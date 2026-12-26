import os
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QImage
from luma import colors as c, model as m, plasma as k
from luma.i18n import LANGS, TEXT


class Sandbox(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.fake=patch.multiple(m,DATA=self.root,HOME=self.root/"luma")
        self.fake.start()
        self.addCleanup(self.fake.stop)


class Design(Sandbox):
    def test_colors(self):
        for style in c.STYLES:
            for dark in (True,False):
                for i in range(24):
                    p=c.palette(c.hsl(i/24,1,.5),style,dark,100)
                    for key in ("window","view","button","header"):
                        self.assertGreaterEqual(c.contrast(p[key],p["text"]),4.5)
                    self.assertGreaterEqual(c.contrast(p["link"],p["view"]),4.5)
                    self.assertGreaterEqual(c.contrast(p["selection"],c.ink(p["selection"])),4.5)

    def test_extract(self):
        img=QImage(100,100,QImage.Format_RGB32)
        img.fill(Qt.red)
        self.assertEqual(c.extract(img),["#ff0000"])
        img.fill(Qt.gray)
        self.assertEqual(len(c.extract(img)),1)
        for key in m.WALLS:
            self.assertTrue(c.extract(m.picture(key)))

    def test_portable(self):
        wall=m.add_image(m.encode(m.picture("pine")))
        t=m.initial()|dict(wall=wall,terminal=True,icons="breeze",overrides={"window":"#acacaf"})
        doc=m.portable(t)
        self.assertNotIn(str(self.root),json.dumps(doc))
        m.image_path(wall).unlink()
        loaded=m.unpack(doc)
        self.assertEqual(loaded["overrides"],t["overrides"])
        self.assertFalse(loaded["icons"])
        self.assertFalse(loaded["terminal"])
        self.assertTrue(m.image_path(loaded["wall"]).exists())

    def test_bad_input(self):
        for field in [dict(wall="../../foo"),dict(font="foo\n[Group]"),dict(icons="--help"),
                      dict(tint=-1),dict(height="0"),dict(seed="red"),dict(overrides={"text":"#ffaabz"}),
                      dict(dark=1),dict(motion="False"),dict(extra=1)]:
            with self.assertRaises(ValueError):
                m.validate(m.initial()|field)
        with self.assertRaises(ValueError):
            m.add_image(b'<svg width="64" height="64"/>')
        with self.assertRaises(ValueError):
            m.unpack({"theme":m.initial()|{"wall":"0"*64},"image":"YQ=="})

    def test_clock(self):
        self.assertEqual(m.period("08:00","08:00","22:00"),"day")
        self.assertEqual(m.period("22:00","08:00","22:00"),"night")
        self.assertEqual(m.period("01:00","19:00","05:00"),"day")
        self.assertEqual(m.period("12:00","19:00","05:00"),"night")

    def test_catalog(self):
        self.assertTrue(all(set(t)==set(LANGS) and all(t.values()) for t in TEXT.values()))

    def test_exports(self):
        p=m.colors(m.initial())
        path=self.root/"kit.zip"
        c.export_kit(path,p)
        with ZipFile(path) as z:
            self.assertIn(b"[Colors:Selection]",z.read("Luma.colors"))
            self.assertIn(b"[Background]",z.read("Luma.colorscheme"))
            self.assertIn(b"@define-color",z.read("gtk.css"))
            for name in ("Firefox","Chromium"):
                manifest=json.loads(z.read(name+"/manifest.json"))
                self.assertIn("toolbar",manifest["theme"]["colors"])


class Plasma(Sandbox):
    def test_plan(self):
        t=m.initial()|dict(icons="",terminal=True,lock=True,floating="off",opacity="translucent",
                           height="48",blur="on",speed="0.5")
        plan=k.plan(t)
        self.assertIn("file:///",plan["walls"]["*"][k.IMAGE])
        self.assertEqual(plan["lockImage"],plan["walls"]["*"][k.IMAGE])
        self.assertFalse(plan["panels"]["*"]["floating"])
        self.assertEqual(plan["panels"]["*"]["height"],48)
        self.assertEqual(plan["blur"],"true")
        self.assertTrue((m.DATA/"konsole"/plan["terminal"]).is_file())
        self.assertTrue((m.DATA/"color-schemes"/(plan["scheme"]+".colors")).is_file())

    def test_disabled(self):
        self.assertEqual(k.plan(m.initial()|dict(colors=False,wallpaper=False)),{})

    def test_guard_contrast(self):
        with self.assertRaisesRegex(ValueError,"contrast"):
            k.plan(m.initial()|dict(overrides={"text":"#ffffff"}))

    def test_folders(self):
        parent=k.install_folders("breeze","#6789ab")
        name=k.install_folders(parent,"#11aaff")
        self.assertIn("Inherits=breeze",(m.DATA/"icons"/name/"index.theme").read_text())

    def test_two_monitors(self):
        state={"walls":{"1":{"plugin":k.IMAGE,k.IMAGE:"file:///a"},
                        "2":{"plugin":"org.kde.color",k.IMAGE:"file:///b"}},
               "panels":{"4":{"height":36,"location":"top"},"5":{"height":46,"location":"left"}}}
        with patch.object(k,"shell",return_value=json.dumps(state)):
            old,target=k.snapshot({"walls":{"*":{"plugin":k.IMAGE,k.IMAGE:"file:///c"}},
                                   "panels":{"*":{"height":42}}})
        self.assertEqual(old["walls"],state["walls"])
        self.assertEqual(old["panels"]["5"],{"height":46})
        self.assertEqual(target["walls"]["1"],target["walls"]["2"])
        self.assertEqual(target["panels"]["4"],{"height":42})

    def test_argv(self):
        with patch.object(k,"run") as run:
            k.put("lockImage","file:///One%20Two")
            self.assertEqual(run.call_args.args[-1],"file:///One%20Two")
            self.assertEqual(run.call_args.args.count("--group"),4)
            k.put("accent",None)
            self.assertIn("--delete",run.call_args.args)

    def test_roundtrip(self):
        state={"blur":"false","speed":None}
        def change(key,val):
            state[key]=val
        with patch.object(k,"ready",return_value=True),patch.object(k,"bus"), \
             patch.object(k,"get",side_effect=state.get),patch.object(k,"put",side_effect=change):
            h=k.History()
            h.begin({"blur":"true"})
            k.History().revert()
            self.assertEqual(state["blur"],"false")
            h=k.History()
            h.begin({"blur":"true"})
            h.commit()
            h.begin({"speed":"2","blur":"false"})
            h.commit()
            self.assertEqual(h.data["original"],dict(speed=None,blur="false"))
            h.begin(h.data["history"][0]["before"])
            h.commit()
            self.assertEqual(state,dict(blur="true",speed=None))
            h.begin(h.data["original"])
            h.commit()
            self.assertEqual(state,dict(blur="false",speed=None))

    def test_failure_after_partial_write(self):
        state={"blur":"false","speed":"1"}
        def change(key,val):
            if key=="blur" and val=="true":
                raise RuntimeError("simulation")
            state[key]=val
        with patch.object(k,"ready",return_value=True),patch.object(k,"bus"), \
             patch.object(k,"get",side_effect=state.get),patch.object(k,"put",side_effect=change):
            h=k.History()
            with self.assertRaisesRegex(RuntimeError,"simulation"):
                h.begin({"speed":"2","blur":"true"})
            self.assertEqual(state,{"blur":"false","speed":"1"})
            self.assertIsNone(k.History().data["pending"])

    def test_failed_rollback_retained(self):
        with patch.object(k,"ready",return_value=True),patch.object(k,"get",return_value=None), \
             patch.object(k,"put",side_effect=RuntimeError("write error")):
            with self.assertRaises(RuntimeError):
                k.History().begin({"font":"Noto Sans"})
            self.assertEqual(k.History().data["pending"]["before"],{"font":None})
