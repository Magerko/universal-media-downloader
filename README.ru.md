# Universal Media Downloader

<p align="center">
  <img src="assets/icon.png" alt="Logo" width="128" height="128">
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <b>Русский</b> ·
  <a href="README.uk.md">Українська</a> ·
  <a href="README.zh.md">简体中文</a>
</p>

<p align="center">
  Десктопное приложение для скачивания видео и аудио с популярных сайтов. Работает на yt-dlp и PyQt6.
</p>

<p align="center">
  <a href="https://github.com/Magerko/universal-media-downloader/stargazers"><img alt="Звёзды" src="https://img.shields.io/github/stars/Magerko/universal-media-downloader?style=for-the-badge&amp;label=%D0%97%D0%B2%D1%91%D0%B7%D0%B4%D1%8B&amp;labelColor=1f2430&amp;logo=github&amp;color=f5b301"></a>
  <a href="https://github.com/Magerko/universal-media-downloader/releases"><img alt="Загрузки" src="https://img.shields.io/github/downloads/Magerko/universal-media-downloader/total?style=for-the-badge&amp;label=%D0%97%D0%B0%D0%B3%D1%80%D1%83%D0%B7%D0%BA%D0%B8&amp;labelColor=1f2430&amp;color=2ea44f"></a>
  <a href="https://github.com/Magerko/universal-media-downloader/releases/latest"><img alt="Версия" src="https://img.shields.io/github/v/release/Magerko/universal-media-downloader?style=for-the-badge&amp;label=%D0%92%D0%B5%D1%80%D1%81%D0%B8%D1%8F&amp;labelColor=1f2430&amp;color=3b82f6"></a>
  <a href="https://github.com/Magerko/universal-media-downloader/actions/workflows/build.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/Magerko/universal-media-downloader/build.yml?branch=main&amp;style=for-the-badge&amp;label=CI&amp;labelColor=1f2430&amp;logo=githubactions&amp;logoColor=white"></a>
  <br>
  <a href="https://github.com/Magerko/universal-media-downloader/forks"><img alt="Форки" src="https://img.shields.io/github/forks/Magerko/universal-media-downloader?style=for-the-badge&amp;label=%D0%A4%D0%BE%D1%80%D0%BA%D0%B8&amp;labelColor=1f2430&amp;color=8b5cf6"></a>
  <a href="https://github.com/Magerko/universal-media-downloader/commits/main"><img alt="Обновлено" src="https://img.shields.io/github/last-commit/Magerko/universal-media-downloader/main?style=for-the-badge&amp;label=%D0%9E%D0%B1%D0%BD%D0%BE%D0%B2%D0%BB%D0%B5%D0%BD%D0%BE&amp;labelColor=1f2430&amp;color=0ea5e9"></a>
  <a href="https://github.com/Magerko/universal-media-downloader/releases/latest"><img alt="Платформа" src="https://img.shields.io/badge/%D0%9F%D0%BB%D0%B0%D1%82%D1%84%D0%BE%D1%80%D0%BC%D0%B0-Windows-64748b?style=for-the-badge&amp;label=%D0%9F%D0%BB%D0%B0%D1%82%D1%84%D0%BE%D1%80%D0%BC%D0%B0&amp;labelColor=1f2430&amp;color=64748b"></a>
  <a href="https://github.com/Magerko/universal-media-downloader/blob/main/LICENSE"><img alt="Лицензия" src="https://img.shields.io/github/license/Magerko/universal-media-downloader?style=for-the-badge&amp;label=%D0%9B%D0%B8%D1%86%D0%B5%D0%BD%D0%B7%D0%B8%D1%8F&amp;labelColor=1f2430&amp;color=64748b"></a>
</p>

## Скачать для Windows

**[Скачать последнюю версию](https://github.com/Magerko/universal-media-downloader/releases/latest)** и запустить `UniversalMediaDownloader-<версия>-setup.exe`.

- Python, FFmpeg и права администратора не нужны: FFmpeg уже внутри, установка идёт в профиль пользователя.
- Не хотите установщик? В том же релизе есть портативный архив `UniversalMediaDownloader-windows-x64.zip`.
- Установщик не подписан цифровой подписью, поэтому при первом запуске Windows SmartScreen может показать предупреждение. Нажмите «Подробнее», затем «Выполнить в любом случае».
- При запуске приложение проверяет новые релизы и предлагает ссылку на скачивание. В каждый релиз входит свежий yt-dlp, поэтому обновление заодно чинит сайты, которые перестали работать.

## Возможности

- **Много сайтов**: YouTube, TikTok, Instagram, VK, RuTube, Twitch, Kick, Кинопоиск и всё, что поддерживает yt-dlp
- **Качество**: по умолчанию для каждого сайта или конкретный формат для одного видео
- **Плейлисты**: добавить весь плейлист или только видео из ссылки
- **Обрезка по времени**: скачать только нужный отрезок
- **Аудио**: извлечение в MP3 (192 кбит/с)
- **Параллельные загрузки** с ограничением скорости и кнопкой «Повторить все ошибочные»
- **Субтитры** на выбранных языках
- **Сеть**: прокси; проверка сертификатов включена, пока вы сами её не отключите
- **Cookies** из файла или браузера
- **История** загрузок
- **Drag & Drop** для ссылок и `.txt` файлов
- **Темы**: тёмная и светлая
- **Языки интерфейса**: английский, русский, украинский, упрощённый китайский, а также французский и испанский. По умолчанию язык системы, иначе английский.

## Запуск из исходников

Нужен Python 3.10+.

```bash
git clone https://github.com/Magerko/universal-media-downloader.git
cd universal-media-downloader
```

С [uv](https://docs.astral.sh/uv/#installation):

```bash
uv run main.py
```

Или с pip:

```bash
python -m venv .venv
# Windows:      .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

Тесты: `pip install pytest` и `python -m pytest`.

### FFmpeg

FFmpeg объединяет видео и аудио, конвертирует форматы и извлекает звук. В релизе для Windows он уже есть. При запуске из исходников приложение берёт первый найденный: рядом с приложением (`ffmpeg/`, `assets/ffmpeg/bin/`), затем из `PATH`. Бинарники FFmpeg в репозитории не хранятся: их скачивает сборочный workflow. Без FFmpeg приложение всё равно запускается и скачивает файлы, которым не нужно объединение.

```powershell
winget install FFmpeg          # Windows
```
```bash
brew install ffmpeg            # macOS
sudo apt install ffmpeg        # Debian/Ubuntu
sudo dnf install ffmpeg        # Fedora
sudo pacman -S ffmpeg          # Arch
```

**macOS: «FFmpeg не найден», хотя он установлен.** Приложения, запущенные не из терминала, не всегда получают `PATH`, который настраивает Homebrew. Запустите приложение из терминала или положите бинарник рядом с проектом:

```bash
mkdir -p assets/ffmpeg/bin
cp "$(which ffmpeg)" assets/ffmpeg/bin/ffmpeg
chmod +x assets/ffmpeg/bin/ffmpeg
```

### Deno (для YouTube)

YouTube выдаёт часть форматов только программам, которые умеют выполнять JavaScript. Без Deno загрузка работает, но в списке качеств могут отсутствовать самые высокие разрешения. Вкладка «О программе» показывает, найден ли Deno, и предлагает команду установки.

```powershell
irm https://deno.land/install.ps1 | iex      # Windows
```
```bash
curl -fsSL https://deno.land/install.sh | sh  # macOS / Linux
```

При запуске из исходников кнопка «Проверить обновления» на вкладке «О программе» может обновить сам yt-dlp через pip.

## Использование

1. Вставьте ссылку и нажмите Enter или кнопку «+».
2. При желании настройте качество, сеть и субтитры в разделе «Настройки».
3. Нажмите «Скачать все».

Ссылки или `.txt` файл можно также перетащить в окно или воспользоваться кнопкой «Вставить».

## Скриншоты

<p align="center">
  <img src="screenshots/main.PNG" alt="Главный экран" width="600">
</p>

<p align="center">
  <img src="screenshots/settings.PNG" alt="Настройки" width="600">
</p>

## Структура проекта

```
├── app/                    # код приложения
│   ├── main_window.py      # главное окно
│   ├── download_manager.py # очередь загрузок
│   ├── download_task.py    # модель задачи
│   ├── threads.py          # воркеры (сведения, загрузка, обложки)
│   ├── ydl_options.py      # параметры yt-dlp из настроек
│   ├── settings_tab.py     # страница настроек
│   ├── history_tab.py      # страница истории
│   ├── update_checker.py   # проверка yt-dlp и релизов приложения
│   ├── translation.py      # локализация
│   └── version.py          # версия приложения
├── assets/                 # иконки, логотипы и переводы (en, ru, uk, zh, fr, es)
├── tests/                  # pytest
├── main.py                 # точка входа
├── requirements.txt        # зависимости Python
└── UniversalMediaDownloader.spec, installer.iss  # сборка для Windows (см. .github/workflows)
```

## Известные проблемы

**YouTube не работает, ошибка «Signature solving failed».** Для YouTube yt-dlp нужен движок JavaScript. Установите Deno (см. выше) и перезапустите приложение.

**Видео с VK не скачивается из-за субтитров.** Некоторые форматы субтитров VK yt-dlp сохранить не может ([yt-dlp#17321](https://github.com/yt-dlp/yt-dlp/issues/17321)). Тогда приложение повторяет загрузку без субтитров и помечает карточку.

## Обратная связь

Нашли ошибку или хотите новую функцию? [Создайте issue](https://github.com/Magerko/universal-media-downloader/issues). Для ошибки укажите версию приложения (вкладка «О программе»), ссылку, на которой оно сломалось, если она публичная, и конец журнала (кнопка «Открыть логи»; для подробного журнала задайте `UMD_DEBUG=1`). Новости и обновления: [Telegram](https://t.me/magerdev1). Pull request'ы приветствуются.

## Автор

**Magerko** · [Telegram](https://t.me/magerdev1) · Поддержать проект: [DonatePay](https://donatepay.eu/don/34347) · [в гривнах](https://donatello.to/magerdev1)

Спасибо всем, кто вложил идеи и переводы: Iliya Glazunov, Sagah123, iShawyha, Elerphore.

## Лицензия

MIT, см. [LICENSE](LICENSE).
