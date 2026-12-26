<div align="center">

<img src="assets/prayer_focus_logo.svg" alt="Prayer Focus logo" width="150">

# Prayer Focus

**Make room for Salah. Step away from the screen.**

A Windows desktop app that helps you pause computer use during scheduled prayer times, run manual focus sessions, and keep a private local Salah history.

[Download Windows Installer](../../actions) · [Report a Bug](../../issues/new) · [Contribute](CONTRIBUTING.md)

</div>

---

## Features

- Configure Fajr, Dhuhr, Asr, Maghrib, and Isha schedules.
- Full-screen focus overlays across active monitors.
- Advance reminders before scheduled focus sessions.
- Start a custom manual focus session.
- Minimize to the Windows notification area (system tray) and keep scheduled reminders running.
- Open the app, start a custom focus session, or fully exit from the tray menu.
- Optionally start automatically when you sign in to Windows.
- Record Salah responses, including Jamaat or Alone, with optional notes.
- View daily and monthly Salah statistics.
- Store settings and Salah history locally on your computer.
- No online account or cloud service required for core functionality.

## Windows download and installation

1. Open the repository's [Actions page](../../actions).
2. Select the latest successful **Build and Release Prayer Focus for Windows** run.
3. Under **Artifacts**, download **PrayerFocus-Setup**.
4. Extract the ZIP file and run `PrayerFocus-Setup.exe`.
5. Follow the installer. You can optionally create a desktop shortcut.

The installer creates Start Menu entries and an uninstaller. The portable executable is also available as the **PrayerFocus-Windows-Portable** artifact.

> GitHub Actions artifacts are temporary downloads and expire after the retention period. Stable, permanent downloads will be published in the repository's [Releases](../../releases) section.

## Screenshots and demo

Screenshots and a short demo video will be added here as the project moves through community testing.

## Requirements

- Windows 10 or Windows 11
- No separate Python installation is needed when using the packaged Windows build.

## Build from source

Requirements:
- Windows 10 or Windows 11
- Python 3.10 or newer
- Tkinter (included with the standard Windows Python installer)

Steps:
1. Clone or download this repository.
2. Keep `prayer_focus.py` and `quran_reflections_en.json` in the project folder.
3. Run `build_windows.bat`.
4. Launch `dist\\PrayerFocus.exe`.

The GitHub Actions workflow builds the Windows executable and Inno Setup installer. It generates PNG and ICO variants from the SVG logo during the build.

## Background operation and startup

Clicking the window close (X) button hides Prayer Focus to the system tray; it does not exit the app. Look for the Prayer Focus icon in the notification area near the Windows clock (click the hidden-icons arrow if needed). Right-click it to open the dashboard, start a custom focus session, or choose **Exit Prayer Focus** to fully quit. Enable **Start Prayer Focus automatically with Windows** in Settings if you want it to launch when you sign in. If the app is fully exited or Windows is shut down, scheduled reminders will not run until Prayer Focus is started again.

## Local data and privacy

Settings and Salah history are stored locally under:

`%APPDATA%\\PrayerFocus`

The app does not require an online account or cloud service for its core functions. Back up this folder before reinstalling Windows or moving to another PC. Do not share your local database publicly; it may contain personal prayer history and private notes.

## Important limitations

Prayer Focus is a focus aid, not a hardened kiosk or security lock. Windows security screens, forced restarts, administrative actions, or other system-level actions can bypass a focus overlay. Please test it on your own Windows setup before relying on it.

## Quran reflection content

The included English reflections are concise meanings/interpretations with references, not verbatim quotations from a named published translation. Review every reference and meaning against a trusted English Quran translation and check applicable content permissions before redistribution.

## Contributing

Bug reports, feature suggestions, and tested pull requests are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md). When reporting a problem, include your Windows version, steps to reproduce, and relevant screenshots. Remove any personal Salah history or private notes from screenshots and logs.

## License

Released under the MIT License. See [LICENSE](LICENSE).
