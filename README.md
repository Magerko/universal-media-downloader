# Universal Media Downloader

<p align="center">
  <img src="assets/icon.png" alt="Logo" width="128" height="128">
</p>

<p align="center">
  <b>English</b> ·
  <a href="README.ru.md">Русский</a> ·
  <a href="README.uk.md">Українська</a> ·
  <a href="README.zh.md">简体中文</a>
</p>

<p align="center">
  A desktop app for downloading video and audio from popular sites. Built on yt-dlp and PyQt6.
</p>

<p align="center">
  <a href="https://github.com/Magerko/universal-media-downloader/stargazers"><img alt="Stars" src="https://img.shields.io/github/stars/Magerko/universal-media-downloader?style=for-the-badge&amp;label=Stars&amp;labelColor=1f2430&amp;logo=github&amp;color=f5b301"></a>
  <a href="https://github.com/Magerko/universal-media-downloader/releases"><img alt="Downloads" src="https://img.shields.io/github/downloads/Magerko/universal-media-downloader/total?style=for-the-badge&amp;label=Downloads&amp;labelColor=1f2430&amp;color=2ea44f"></a>
  <a href="https://github.com/Magerko/universal-media-downloader/releases/latest"><img alt="Release" src="https://img.shields.io/github/v/release/Magerko/universal-media-downloader?style=for-the-badge&amp;label=Release&amp;labelColor=1f2430&amp;color=3b82f6"></a>
  <a href="https://github.com/Magerko/universal-media-downloader/actions/workflows/build.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/Magerko/universal-media-downloader/build.yml?branch=main&amp;style=for-the-badge&amp;label=CI&amp;labelColor=1f2430&amp;logo=githubactions&amp;logoColor=white"></a>
  <br>
  <a href="https://github.com/Magerko/universal-media-downloader/forks"><img alt="Forks" src="https://img.shields.io/github/forks/Magerko/universal-media-downloader?style=for-the-badge&amp;label=Forks&amp;labelColor=1f2430&amp;color=8b5cf6"></a>
  <a href="https://github.com/Magerko/universal-media-downloader/commits/main"><img alt="Last commit" src="https://img.shields.io/github/last-commit/Magerko/universal-media-downloader/main?style=for-the-badge&amp;label=Last%20commit&amp;labelColor=1f2430&amp;color=0ea5e9"></a>
  <a href="https://github.com/Magerko/universal-media-downloader/releases/latest"><img alt="Platform" src="https://img.shields.io/badge/Platform-Windows-64748b?style=for-the-badge&amp;label=Platform&amp;labelColor=1f2430&amp;color=64748b"></a>
  <a href="https://github.com/Magerko/universal-media-downloader/blob/main/LICENSE"><img alt="License" src="https://img.shields.io/github/license/Magerko/universal-media-downloader?style=for-the-badge&amp;label=License&amp;labelColor=1f2430&amp;color=64748b"></a>
</p>

## Download for Windows

**[Download the latest release](https://github.com/Magerko/universal-media-downloader/releases/latest)** and run `UniversalMediaDownloader-<version>-setup.exe`.

- No Python, FFmpeg or administrator rights needed: FFmpeg is bundled and the app installs into your user profile.
- Prefer no installer? The same release has a portable `UniversalMediaDownloader-windows-x64.zip`.
- The installer is not code-signed, so Windows SmartScreen may show a warning the first time. Choose "More info", then "Run anyway".
- The app checks for new releases at startup and offers a download link. Every release ships with the newest yt-dlp, so updating also fixes sites that stopped working.

## Features

- **Many sites**: YouTube, TikTok, Instagram, VK, RuTube, Twitch, Kick, Kinopoisk and everything else yt-dlp supports
- **Quality**: a default per site, or pick a specific format for a single video
- **Playlists**: add a whole playlist or only the video you linked
- **Trim by time**: download just the part you need
- **Audio**: extract to MP3 (192 kbps)
- **Parallel downloads** with an optional speed limit, and "Retry all failed"
- **Subtitles** in the languages you choose
- **Network**: proxy support; certificate checks stay on unless you turn them off
- **Cookies** from a file or a browser
- **History** of downloads
- **Drag and drop** for links and `.txt` files
- **Themes**: dark and light
- **Interface languages**: English, Russian, Ukrainian, Simplified Chinese, plus French and Spanish. The system language is used by default, English otherwise.

## Running from source

Requires Python 3.10+.

```bash
git clone https://github.com/Magerko/universal-media-downloader.git
cd universal-media-downloader
```

With [uv](https://docs.astral.sh/uv/#installation):

```bash
uv run main.py
```

Or with pip:

```bash
python -m venv .venv
# Windows:      .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

Run the tests with `pip install pytest` and `python -m pytest`.

### FFmpeg

FFmpeg merges video and audio streams, converts formats and extracts audio. The Windows release already contains it. From source the app uses the first one it finds in this order: next to the app (`ffmpeg/`, `assets/ffmpeg/bin/`), then your `PATH`. The repository itself does not ship FFmpeg binaries; the release workflow downloads them at build time. Without FFmpeg the app still starts and downloads files that need no merging.

```powershell
winget install FFmpeg          # Windows
```
```bash
brew install ffmpeg            # macOS
sudo apt install ffmpeg        # Debian/Ubuntu
sudo dnf install ffmpeg        # Fedora
sudo pacman -S ffmpeg          # Arch
```

**macOS: "FFmpeg was not found" even though it is installed.** Apps started outside a terminal do not always inherit the `PATH` that Homebrew sets up. Start the app from a terminal, or copy the binary next to the project:

```bash
mkdir -p assets/ffmpeg/bin
cp "$(which ffmpeg)" assets/ffmpeg/bin/ffmpeg
chmod +x assets/ffmpeg/bin/ffmpeg
```

### Deno (for YouTube)

YouTube hands out some formats only to programs that can run JavaScript. Downloading works without Deno, but the quality list may lack the highest resolutions. The About tab shows whether Deno was found and offers the install command.

```powershell
irm https://deno.land/install.ps1 | iex      # Windows
```
```bash
curl -fsSL https://deno.land/install.sh | sh  # macOS / Linux
```

When running from source, "Check for updates" in the About tab can update yt-dlp itself through pip.

## Usage

1. Paste a link and press Enter or the "+" button.
2. Adjust quality, network and subtitle options in Settings (optional).
3. Press "Download all".

You can also drop links or a `.txt` file onto the window, or use the "Paste" button.

## Screenshots

<p align="center">
  <img src="screenshots/main.PNG" alt="Main screen" width="600">
</p>

<p align="center">
  <img src="screenshots/settings.PNG" alt="Settings" width="600">
</p>

## Project layout

```
├── app/                    # application code
│   ├── main_window.py      # main window
│   ├── download_manager.py # download queue
│   ├── download_task.py    # task model
│   ├── threads.py          # workers (info, download, thumbnails)
│   ├── ydl_options.py      # yt-dlp options built from settings
│   ├── settings_tab.py     # settings page
│   ├── history_tab.py      # history page
│   ├── update_checker.py   # yt-dlp and app release checks
│   ├── translation.py      # localization
│   └── version.py          # the app version
├── assets/                 # icons, logos and the translations (en, ru, uk, zh, fr, es)
├── tests/                  # pytest
├── main.py                 # entry point
├── requirements.txt        # Python dependencies
└── UniversalMediaDownloader.spec, installer.iss  # Windows build (see .github/workflows)
```

## Known issues

**YouTube fails with "Signature solving failed".** yt-dlp needs a JavaScript runtime for YouTube. Install Deno (see above) and restart the app.

**A VK video fails because of subtitles.** Some VK subtitle formats cannot be saved by yt-dlp ([yt-dlp#17321](https://github.com/yt-dlp/yt-dlp/issues/17321)). The app then retries without subtitles and marks the download with a note.

## Feedback

Found a bug or want a feature? [Open an issue](https://github.com/Magerko/universal-media-downloader/issues). For a bug, please include the app version (About tab), the link that failed if it is public, and the end of the log (the "Open logs" button; set `UMD_DEBUG=1` for a detailed one). News and updates: [Telegram](https://t.me/magerdev1). Pull requests are welcome.

## Author

**Magerko** · [Telegram](https://t.me/magerdev1) · Support the project: [DonatePay](https://donatepay.eu/don/34347) · [in UAH](https://donatello.to/magerdev1)

Thanks to everyone who contributed ideas and translations: Iliya Glazunov, Sagah123, iShawyha, Elerphore.

## License

MIT, see [LICENSE](LICENSE).
