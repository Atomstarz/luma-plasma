# Contributing to Luma

Start with the Debian build instructions in README.md. For a live test use a disposable
user account under Plasma 6.3. Never commit your home directory, plasma settings, images
from personal profiles or raw history.json.

## Project map

- `luma/model.py` validates profiles, handles pictures and owns atomic storage.
- `luma/colors.py` and `luma/art.py` contain the palette generator, exporters and artwork.
- `luma/ui.py` and `luma/widgets.py` contain the Qt studio and its desktop preview.
- `luma/plasma.py` constructs, snapshots and applies changes. Keep user strings out
  of script source. Serialize data with JSON and pass process arguments as lists.
- `wallpaper/` is the optional Plasma 6 wallpaper package.
- To add a locale, add it to LANGS in `luma/i18n.py`, append one tab-separated
  translation to every row in `luma/strings.tsv` and run the UI test matrix.

## Patch checklist

1. Reproduce the problem and add a focused test.
2. Keep desktop changes opt-in. Test both a failed apply and a failed recovery.
3. Run the tests and package build. For visual changes check a narrow window and both color modes.
4. For a bug report include Debian, Plasma, session type and diagnostic output with private information removed.

## Live verification before a stable release

- Compare the display and saved colors in System Settings after apply, timeout, rejection and restore.
- Try mixed wallpaper plugins and multiple screens. Confirm panel IDs, positions, heights and opacity.
- Test the default and custom accent setting, the lock screen, generic folder icons, a new Konsole window and existing profiles.
- Verify Motion on Wayland, measure GPU impact and switch back to a normal wallpaper before removing the package.
- Test a scheduled switch across midnight and a desktop login following an interrupted apply.
- Check browser manifest compatibility, GTK style inheritance and behavior under non-default XDG directories.

## Upstream references

- [Plasma scripting API](https://develop.kde.org/docs/plasma/scripting/api/)
- [Plasma 6.3.6 scripting interface](https://github.com/KDE/plasma-workspace/blob/v6.3.6/shell/dbus/org.kde.PlasmaShell.xml)
- [Plasma 6.3.6 color tool](https://github.com/KDE/plasma-workspace/blob/v6.3.6/kcms/colors/plasma-apply-colorscheme.cpp)
- [Debian plasma-workspace files](https://packages.debian.org/trixie/amd64/plasma-workspace/filelist)
