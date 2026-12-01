# Universal Media Downloader

<p align="center">
  <img src="assets/icon.png" alt="Logo" width="128" height="128">
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.ru.md">Русский</a> ·
  <a href="README.uk.md">Українська</a> ·
  <b>简体中文</b>
</p>

<p align="center">
  一款桌面应用，用于从热门网站下载视频和音频。基于 yt-dlp 和 PyQt6。
</p>

<p align="center">
  <a href="https://github.com/Magerko/universal-media-downloader/stargazers"><img alt="星标" src="https://img.shields.io/github/stars/Magerko/universal-media-downloader?style=for-the-badge&amp;label=%E6%98%9F%E6%A0%87&amp;labelColor=1f2430&amp;logo=github&amp;color=f5b301"></a>
  <a href="https://github.com/Magerko/universal-media-downloader/releases"><img alt="下载" src="https://img.shields.io/github/downloads/Magerko/universal-media-downloader/total?style=for-the-badge&amp;label=%E4%B8%8B%E8%BD%BD&amp;labelColor=1f2430&amp;color=2ea44f"></a>
  <a href="https://github.com/Magerko/universal-media-downloader/releases/latest"><img alt="版本" src="https://img.shields.io/github/v/release/Magerko/universal-media-downloader?style=for-the-badge&amp;label=%E7%89%88%E6%9C%AC&amp;labelColor=1f2430&amp;color=3b82f6"></a>
  <a href="https://github.com/Magerko/universal-media-downloader/actions/workflows/build.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/Magerko/universal-media-downloader/build.yml?branch=main&amp;style=for-the-badge&amp;label=CI&amp;labelColor=1f2430&amp;logo=githubactions&amp;logoColor=white"></a>
  <br>
  <a href="https://github.com/Magerko/universal-media-downloader/forks"><img alt="复刻" src="https://img.shields.io/github/forks/Magerko/universal-media-downloader?style=for-the-badge&amp;label=%E5%A4%8D%E5%88%BB&amp;labelColor=1f2430&amp;color=8b5cf6"></a>
  <a href="https://github.com/Magerko/universal-media-downloader/commits/main"><img alt="最近更新" src="https://img.shields.io/github/last-commit/Magerko/universal-media-downloader/main?style=for-the-badge&amp;label=%E6%9C%80%E8%BF%91%E6%9B%B4%E6%96%B0&amp;labelColor=1f2430&amp;color=0ea5e9"></a>
  <a href="https://github.com/Magerko/universal-media-downloader/releases/latest"><img alt="平台" src="https://img.shields.io/badge/%E5%B9%B3%E5%8F%B0-Windows-64748b?style=for-the-badge&amp;label=%E5%B9%B3%E5%8F%B0&amp;labelColor=1f2430&amp;color=64748b"></a>
  <a href="https://github.com/Magerko/universal-media-downloader/blob/main/LICENSE"><img alt="许可证" src="https://img.shields.io/github/license/Magerko/universal-media-downloader?style=for-the-badge&amp;label=%E8%AE%B8%E5%8F%AF%E8%AF%81&amp;labelColor=1f2430&amp;color=64748b"></a>
</p>

## 下载 Windows 版

**[下载最新版本](https://github.com/Magerko/universal-media-downloader/releases/latest)**，然后运行 `UniversalMediaDownloader-<版本>-setup.exe`。

- 无需 Python、FFmpeg 或管理员权限：FFmpeg 已内置，应用安装到你的用户目录。
- 不想用安装程序？同一发布页中还有便携版压缩包 `UniversalMediaDownloader-windows-x64.zip`。
- 安装程序没有代码签名，因此首次运行时 Windows SmartScreen 可能会弹出警告。请点击“更多信息”，再点击“仍要运行”。
- 应用启动时会检查新版本并提供下载链接。每个版本都附带最新的 yt-dlp，因此更新也能修复已失效的网站。

## 功能

- **支持众多网站**：YouTube、TikTok、Instagram、VK、RuTube、Twitch、Kick、Kinopoisk，以及 yt-dlp 支持的所有网站
- **画质**：可为每个网站设置默认画质，也可为单个视频选择具体格式
- **播放列表**：添加整个播放列表，或只添加链接指向的那一个视频
- **按时间裁剪**：只下载需要的片段
- **音频**：提取为 MP3（192 kbps）
- **并行下载**，可限制速度，并提供“重试所有失败项”
- **字幕**：可选择语言
- **网络**：支持代理；证书验证默认开启，除非你自己关闭
- **Cookie**：来自文件或浏览器
- **下载历史**
- **拖放**链接和 `.txt` 文件
- **主题**：深色和浅色
- **界面语言**：英语、俄语、乌克兰语、简体中文，另有法语和西班牙语。默认使用系统语言，否则使用英语。

## 从源码运行

需要 Python 3.10+。

```bash
git clone https://github.com/Magerko/universal-media-downloader.git
cd universal-media-downloader
```

使用 [uv](https://docs.astral.sh/uv/#installation)：

```bash
uv run main.py
```

或使用 pip：

```bash
python -m venv .venv
# Windows:      .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

运行测试：`pip install pytest`，然后 `python -m pytest`。

### FFmpeg

FFmpeg 用于合并视频和音频、转换格式以及提取音频。Windows 发行版已内置。从源码运行时，应用按以下顺序使用找到的第一个：应用旁边（`ffmpeg/`、`assets/ffmpeg/bin/`），然后是 `PATH`。仓库本身不包含 FFmpeg 二进制文件，它们由发布工作流在构建时下载。没有 FFmpeg 时应用仍可启动，并可下载无需合并的文件。

```powershell
winget install FFmpeg          # Windows
```
```bash
brew install ffmpeg            # macOS
sudo apt install ffmpeg        # Debian/Ubuntu
sudo dnf install ffmpeg        # Fedora
sudo pacman -S ffmpeg          # Arch
```

**macOS：已安装却提示“未找到 FFmpeg”。** 不是从终端启动的应用不一定继承 Homebrew 设置的 `PATH`。请从终端启动应用，或把二进制文件复制到项目旁：

```bash
mkdir -p assets/ffmpeg/bin
cp "$(which ffmpeg)" assets/ffmpeg/bin/ffmpeg
chmod +x assets/ffmpeg/bin/ffmpeg
```

### Deno（用于 YouTube）

YouTube 只向能运行 JavaScript 的程序提供部分格式。没有 Deno 也能下载，但画质列表中可能缺少最高分辨率。“关于”页会显示是否找到 Deno，并提供安装命令。

```powershell
irm https://deno.land/install.ps1 | iex      # Windows
```
```bash
curl -fsSL https://deno.land/install.sh | sh  # macOS / Linux
```

从源码运行时，“关于”页中的“检查更新”可以通过 pip 更新 yt-dlp 本身。

## 使用方法

1. 粘贴链接，然后按回车键或点击“+”按钮。
2. 如有需要，在“设置”中调整画质、网络和字幕选项。
3. 点击“全部下载”。

也可以把链接或 `.txt` 文件拖到窗口中，或使用“粘贴”按钮。

## 截图

<p align="center">
  <img src="screenshots/main.PNG" alt="主界面" width="600">
</p>

<p align="center">
  <img src="screenshots/settings.PNG" alt="设置" width="600">
</p>

## 项目结构

```
├── app/                    # 应用代码
│   ├── main_window.py      # 主窗口
│   ├── download_manager.py # 下载队列
│   ├── download_task.py    # 任务模型
│   ├── threads.py          # 工作线程（信息、下载、缩略图）
│   ├── ydl_options.py      # 由设置生成的 yt-dlp 选项
│   ├── settings_tab.py     # 设置页
│   ├── history_tab.py      # 历史页
│   ├── update_checker.py   # yt-dlp 与应用版本检查
│   ├── translation.py      # 本地化
│   └── version.py          # 应用版本
├── assets/                 # 图标、徽标和翻译（en、ru、uk、zh、fr、es）
├── tests/                  # pytest
├── main.py                 # 入口
├── requirements.txt        # Python 依赖
└── UniversalMediaDownloader.spec, installer.iss  # Windows 构建（见 .github/workflows）
```

## 已知问题

**YouTube 无法使用，提示“Signature solving failed”。** yt-dlp 访问 YouTube 需要 JavaScript 运行时。请安装 Deno（见上文）并重启应用。

**VK 视频因字幕而下载失败。** yt-dlp 无法保存某些 VK 字幕格式（[yt-dlp#17321](https://github.com/yt-dlp/yt-dlp/issues/17321)）。此时应用会在不带字幕的情况下重试，并在下载卡片上加以标注。

## 反馈

发现错误或想要新功能？请[提交 issue](https://github.com/Magerko/universal-media-downloader/issues)。报告错误时，请附上应用版本（“关于”页）、出错的链接（如果是公开的）以及日志末尾（“打开日志”按钮；设置 `UMD_DEBUG=1` 可获得详细日志）。新闻和更新：[Telegram](https://t.me/magerdev1)。欢迎提交 Pull Request。

## 作者

**Magerko** · [Telegram](https://t.me/magerdev1) · 支持项目：[DonatePay](https://donatepay.eu/don/34347) · [乌克兰格里夫纳](https://donatello.to/magerdev1)

感谢所有贡献想法和翻译的人：Iliya Glazunov、Sagah123、iShawyha、Elerphore。

## 许可证

MIT，详见 [LICENSE](LICENSE)。
