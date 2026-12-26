# Prayer Focus (Windows)

A Windows desktop focus companion designed to help users step away from the
computer during scheduled prayer times. It includes configurable prayer
schedules, multi-monitor focus overlays, manual focus sessions, and a local
Salah history tracker.

> **Status:** Release candidate / community testing. Please test on Windows 10
> and Windows 11 before relying on it. The focus overlay is not a hardened
> kiosk and can be bypassed by Windows security screens, forced restarts,
> or administrative actions.

## Download and run

A packaged Windows executable will be published under the repository's
**Releases** section after a successful Windows build and testing.
The executable is intended to run without a separate Python installation.

## Build from source

Requirements:
- Windows 10 or Windows 11
- Python 3.10 or newer
- Tkinter (included with the standard Windows Python installer)

Steps:
1. Download or clone this repository.
2. Keep `prayer_focus.py` and `quran_reflections_en.json` in the same folder.
3. Run `build_windows.bat`.
4. When the build finishes, launch `dist\\PrayerFocus.exe`.

The app uses Python's standard library at runtime. PyInstaller is installed
by the build script only to package the app.

## Local data and privacy

The app stores its settings and Salah history locally under the current
Windows user's `%APPDATA%\\PrayerFocus` folder. The app does not require
an online account or cloud service for its core functions.

Back up this folder before reinstalling Windows or moving to another PC.
Do not share your local database publicly; it may contain personal prayer
history and notes.

## Quran reflection content

The included English reflections are concise meanings/interpretations with
references, not verbatim quotations from a named published translation.
Before a public release, review every reference and meaning against a
trusted English Quran translation and check any applicable content
permissions.

## Contributing

Bug reports, feature suggestions, and tested pull requests are welcome.
See [CONTRIBUTING.md](CONTRIBUTING.md).
Please include Windows version, steps to reproduce, and relevant screenshots
while removing any personal Salah history or private notes.

## License

This project is released under the MIT License. See [LICENSE](LICENSE).
Replace the `[Your Name or GitHub Username]` placeholder with the public
copyright holder name before publishing the repository.
