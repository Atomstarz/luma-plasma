"""Non-destructive diagnostics. Never print wallpaper paths or the user's name."""
import shutil
import sys
import json
from PyQt5.QtCore import QT_VERSION_STR, QCoreApplication
from . import plasma, VERSION


def diagnose():
    app=QCoreApplication(sys.argv)
    print("Luma",VERSION,"/ Python",sys.version.split()[0],"/ Qt",QT_VERSION_STR)
    for name in ("kreadconfig6","kwriteconfig6","kcmshell6",*(v[0] for v in plasma.TOOLS.values())):
        print(name, "OK" if shutil.which(name) else "missing")
    if not plasma.ready():
        print("Plasma session unavailable")
        return 1
    try:
        info=json.loads(plasma.shell(plasma.READ))
        print("Plasma desktops",len(info["walls"]),"/ panels",len(info["panels"]))
        print("KConfig", "OK" if plasma.get("scheme") else "default")
    except Exception as exc:
        print("Plasma",type(exc).__name__)
        return 1
    return 0
