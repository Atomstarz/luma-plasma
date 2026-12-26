"""Execute the exact desktop scripts on a mock Plasma API in a JS engine."""
from pathlib import Path
import json
import shutil
import subprocess
import unittest
from unittest.mock import patch

from luma import plasma as k

MOCK = """
const data = [{"id":1, "screen":0, "wallpaperPlugin":"org.kde.image",
               "paths":{"org.kde.image":"file:///old1"}},
              {"id":5, "screen":1, "wallpaperPlugin":"org.kde.slideshow",
               "paths":{"org.kde.image":"file:///old2"}}];
const bars = [{id:8,location:'top',height:48,floating:true,opacity:'adaptive'}];
function desktops() {return data;}
function panels() {return bars;}
function print(s) {console.log(s);}
for (const d of data) {
    d.readConfig=function(key,def) {return this.paths[this.currentConfigGroup[1]] || def;};
    d.writeConfig=function(key,val) {this.paths[this.currentConfigGroup[1]]=val;};
}
"""


@unittest.skipUnless(shutil.which("node"),"Node is an optional test dependency")
class Scripts(unittest.TestCase):
    def test_change_and_restore(self):
        def simulate(js):
            return subprocess.check_output(["node","-e",js],text=True).splitlines()
        old=simulate(MOCK+k.READ)[0]
        uri='file:///Quote\"and space.jpg'
        desired={"walls":{"*":{"plugin":k.IMAGE,k.IMAGE:uri}},
                 "panels":{"*":{"height":32,"floating":False,"opacity":"opaque"}}}
        with patch.object(k,"shell",return_value=old):
            before,target=k.snapshot(desired)
        scripts=[]
        def record(s):
            scripts.append(s)
            return "3"
        with patch.object(k,"shell",side_effect=record):
            k.apply_values(target)
            k.apply_values(before)
        lines=simulate(MOCK+scripts[0]+k.READ+scripts[1]+k.READ)
        after=json.loads(lines[1])
        self.assertEqual(after["walls"]["5"][k.IMAGE],uri)
        self.assertEqual(after["panels"]["8"]["floating"],False)
        self.assertEqual(after["panels"]["8"]["location"],"top")
        self.assertEqual(json.loads(old),json.loads(lines[3]))
