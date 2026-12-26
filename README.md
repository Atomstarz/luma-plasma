# Luma for Plasma

A local color and wallpaper studio for Debian 13 and KDE Plasma 6.3 on Wayland.
**0.1.0 · experimental** · [Руководство на русском](docs/ru.md) · [Contributing](CONTRIBUTING.md)

![Luma appearance editor](docs/Luma.png)

Pick an image, choose one of six palettes and adjust eight color roles. The preview
uses a simulated desktop. A change to the editor stays in the draft until you apply it.
No remote service, account or telemetry.

## Install

In the directory containing the package, run

```sh
sudo apt install ./luma-plasma_0.1.0_all.deb
luma-plasma
```

Launch Luma as your ordinary desktop user. The main window uses PyQt5 and Qt Widgets.
The separate optional animated wallpaper uses Plasma 6 and Qt Quick. No pip packages are needed.

Run `luma-plasma --diagnose` for a read-only check of the session, helper programs,
screen and panel counts. Previewing requires no Plasma session. Applying changes requires
KDE tools and the user's session bus. Use a test account or VM for the first live run.
The release has been exercised offscreen with simulated Plasma calls. End-to-end
testing on a running Plasma 6.3.6 session is still needed.

## Behavior

- **Appearance** has light and dark modes, six styles (OLED forces dark) and random colors.
  Click the preview to enlarge it. Changing mode, style, source hue or image clears manual overrides.
- **Wallpapers** includes six original generated scenes and accepts local PNG, JPEG
  and WebP files up to 32 MiB, 36 megapixels and 12,000 pixels per edge. A JPEG copy
  is kept locally. A wallpaper affects all active screens in the current activity.
  The experimental Motion option slowly zooms the image and consumes extra GPU time.
- **Palette** edits the accent, window, content, button, header, text, selection and link.
  KDE applications may override specific roles. Automatic colors target at least 4.5:1
  for body text. The editor blocks manual foreground contrast below 3:1.
- **Desktop** adjusts all panels, installed Plasma, cursor, icon and sound themes,
  optional generic folder tint, the general UI font at 10 pt, animation duration
  and KWin blur. Moving all panels to one edge may overlap them. External modules
  handle window rules, decoration, effects, widgets and SDDM. They have their own
  controls and permissions. Rounding depends on the active decoration.
- **Applications** can set a new default Konsole profile for future sessions. It can
  also export files for GTK, Konsole, KDE and two browser families. Browser manifests
  are source templates. Browser signing, installation and compatibility are separate.
- **My themes** stores local settings and exports the current draft with its wallpaper.
  Review the image before sharing. Import only enables palette and wallpaper settings.
- **Schedule** switches between two saved themes at local times while Luma is running,
  including when minimized. Enabling the schedule applies the current period immediately.
  Automatic changes skip the confirmation prompt. There is no background daemon.
- **History** retains 20 operations. Each entry reverts only its own keys. The original
  setting for each key is recorded when it is first changed. Restoring those keys
  is not a factory reset. Installed theme files are kept so previous schemes can load.

Manual changes require confirmation within 15 seconds. The app attempts rollback
on timeout, errors or rejection and retries unfinished recovery on the next launch.
Keep the same screens and panels connected during recovery. Luma cannot restore
deleted themes, removed panels or third-party settings changed outside the app.
Some settings take effect after reopening applications or signing in again.

## Build and test

```sh
sudo apt install python3 python3-pyqt5 python3-pyqt5.qtsvg qtwayland5 qt5-image-formats-plugins dpkg-dev nodejs desktop-file-utils
QT_QPA_PLATFORM=offscreen /usr/bin/python3 -m unittest discover -s tests -v
./build.sh
sudo apt install ./dist/luma-plasma_0.1.0_all.deb
```

For source development run `/usr/bin/python3 -m luma`. Motion requires the installed wallpaper package.
The CI job builds a Debian package and simulates dependency resolution. Node is used only
for the test of the Plasma JavaScript adapter.

## Storage and removal

Data lives under `${XDG_DATA_HOME:-$HOME/.local/share}` in `luma-plasma/` (profiles,
wallpaper copies and history), `color-schemes/`, `icons/` and `konsole/` (generated
assets whose names start with Luma). KDE stores active settings in its own configuration.
Disable scheduling, restore the original appearance and switch away from Motion
before removing the app with `sudo apt remove luma-plasma`. User files are retained.

## License

GPL-3.0-or-later. See [LICENSE](LICENSE). Independent community project.
