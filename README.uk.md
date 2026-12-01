# Universal Media Downloader

<p align="center">
  <img src="assets/icon.png" alt="Logo" width="128" height="128">
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.ru.md">Русский</a> ·
  <b>Українська</b> ·
  <a href="README.zh.md">简体中文</a>
</p>

<p align="center">
  Десктопний застосунок для завантаження відео та аудіо з популярних сайтів. Працює на yt-dlp і PyQt6.
</p>

<p align="center">
  <a href="https://github.com/Magerko/universal-media-downloader/stargazers"><img alt="Зірки" src="https://img.shields.io/github/stars/Magerko/universal-media-downloader?style=for-the-badge&amp;label=%D0%97%D1%96%D1%80%D0%BA%D0%B8&amp;labelColor=1f2430&amp;logo=github&amp;color=f5b301"></a>
  <a href="https://github.com/Magerko/universal-media-downloader/releases"><img alt="Завантаження" src="https://img.shields.io/github/downloads/Magerko/universal-media-downloader/total?style=for-the-badge&amp;label=%D0%97%D0%B0%D0%B2%D0%B0%D0%BD%D1%82%D0%B0%D0%B6%D0%B5%D0%BD%D0%BD%D1%8F&amp;labelColor=1f2430&amp;color=2ea44f"></a>
  <a href="https://github.com/Magerko/universal-media-downloader/releases/latest"><img alt="Версія" src="https://img.shields.io/github/v/release/Magerko/universal-media-downloader?style=for-the-badge&amp;label=%D0%92%D0%B5%D1%80%D1%81%D1%96%D1%8F&amp;labelColor=1f2430&amp;color=3b82f6"></a>
  <a href="https://github.com/Magerko/universal-media-downloader/actions/workflows/build.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/Magerko/universal-media-downloader/build.yml?branch=main&amp;style=for-the-badge&amp;label=CI&amp;labelColor=1f2430&amp;logo=githubactions&amp;logoColor=white"></a>
  <br>
  <a href="https://github.com/Magerko/universal-media-downloader/forks"><img alt="Форки" src="https://img.shields.io/github/forks/Magerko/universal-media-downloader?style=for-the-badge&amp;label=%D0%A4%D0%BE%D1%80%D0%BA%D0%B8&amp;labelColor=1f2430&amp;color=8b5cf6"></a>
  <a href="https://github.com/Magerko/universal-media-downloader/commits/main"><img alt="Оновлено" src="https://img.shields.io/github/last-commit/Magerko/universal-media-downloader/main?style=for-the-badge&amp;label=%D0%9E%D0%BD%D0%BE%D0%B2%D0%BB%D0%B5%D0%BD%D0%BE&amp;labelColor=1f2430&amp;color=0ea5e9"></a>
  <a href="https://github.com/Magerko/universal-media-downloader/releases/latest"><img alt="Платформа" src="https://img.shields.io/badge/%D0%9F%D0%BB%D0%B0%D1%82%D1%84%D0%BE%D1%80%D0%BC%D0%B0-Windows-64748b?style=for-the-badge&amp;label=%D0%9F%D0%BB%D0%B0%D1%82%D1%84%D0%BE%D1%80%D0%BC%D0%B0&amp;labelColor=1f2430&amp;color=64748b"></a>
  <a href="https://github.com/Magerko/universal-media-downloader/blob/main/LICENSE"><img alt="Ліцензія" src="https://img.shields.io/github/license/Magerko/universal-media-downloader?style=for-the-badge&amp;label=%D0%9B%D1%96%D1%86%D0%B5%D0%BD%D0%B7%D1%96%D1%8F&amp;labelColor=1f2430&amp;color=64748b"></a>
</p>

## Завантажити для Windows

**[Завантажити останню версію](https://github.com/Magerko/universal-media-downloader/releases/latest)** і запустити `UniversalMediaDownloader-<версія>-setup.exe`.

- Python, FFmpeg і права адміністратора не потрібні: FFmpeg уже всередині, установлення йде в профіль користувача.
- Не хочете інсталятор? У тому самому релізі є портативний архів `UniversalMediaDownloader-windows-x64.zip`.
- Інсталятор не підписано цифровим підписом, тому під час першого запуску Windows SmartScreen може показати попередження. Натисніть «Докладніше», потім «Усе одно виконати».
- Під час запуску застосунок перевіряє нові релізи й пропонує посилання на завантаження. У кожен реліз входить свіжий yt-dlp, тож оновлення заодно лагодить сайти, які перестали працювати.

## Можливості

- **Багато сайтів**: YouTube, TikTok, Instagram, VK, RuTube, Twitch, Kick, Кінопошук і все, що підтримує yt-dlp
- **Якість**: типова для кожного сайту або конкретний формат для одного відео
- **Плейлисти**: додати весь плейлист або лише відео з посилання
- **Обрізання за часом**: завантажити тільки потрібний уривок
- **Аудіо**: видобування в MP3 (192 кбіт/с)
- **Паралельні завантаження** з обмеженням швидкості та кнопкою «Повторити всі помилкові»
- **Субтитри** вибраними мовами
- **Мережа**: проксі; перевірка сертифікатів увімкнена, доки ви самі її не вимкнете
- **Cookies** з файлу або браузера
- **Історія** завантажень
- **Drag & Drop** для посилань і `.txt` файлів
- **Теми**: темна та світла
- **Мови інтерфейсу**: англійська, російська, українська, спрощена китайська, а також французька та іспанська. За замовчуванням мова системи, інакше англійська.

## Запуск із вихідного коду

Потрібен Python 3.10+.

```bash
git clone https://github.com/Magerko/universal-media-downloader.git
cd universal-media-downloader
```

З [uv](https://docs.astral.sh/uv/#installation):

```bash
uv run main.py
```

Або з pip:

```bash
python -m venv .venv
# Windows:      .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

Тести: `pip install pytest` і `python -m pytest`.

### FFmpeg

FFmpeg об'єднує відео й аудіо, конвертує формати та видобуває звук. У релізі для Windows він уже є. Під час запуску з вихідного коду застосунок бере перший знайдений: поруч із застосунком (`ffmpeg/`, `assets/ffmpeg/bin/`), потім із `PATH`. Бінарні файли FFmpeg у репозиторії не зберігаються: їх завантажує складальний workflow. Без FFmpeg застосунок усе одно запускається й завантажує файли, яким не потрібне об'єднання.

```powershell
winget install FFmpeg          # Windows
```
```bash
brew install ffmpeg            # macOS
sudo apt install ffmpeg        # Debian/Ubuntu
sudo dnf install ffmpeg        # Fedora
sudo pacman -S ffmpeg          # Arch
```

**macOS: «FFmpeg не знайдено», хоча він установлений.** Застосунки, запущені не з термінала, не завжди отримують `PATH`, який налаштовує Homebrew. Запустіть застосунок із термінала або покладіть бінарний файл поруч із проєктом:

```bash
mkdir -p assets/ffmpeg/bin
cp "$(which ffmpeg)" assets/ffmpeg/bin/ffmpeg
chmod +x assets/ffmpeg/bin/ffmpeg
```

### Deno (для YouTube)

YouTube видає частину форматів лише програмам, які вміють виконувати JavaScript. Без Deno завантаження працює, але в списку якостей можуть бракувати найвищих роздільностей. Вкладка «Про програму» показує, чи знайдено Deno, і пропонує команду встановлення.

```powershell
irm https://deno.land/install.ps1 | iex      # Windows
```
```bash
curl -fsSL https://deno.land/install.sh | sh  # macOS / Linux
```

Під час запуску з вихідного коду кнопка «Перевірити оновлення» на вкладці «Про програму» може оновити сам yt-dlp через pip.

## Використання

1. Вставте посилання й натисніть Enter або кнопку «+».
2. За бажання налаштуйте якість, мережу та субтитри в розділі «Налаштування».
3. Натисніть «Завантажити все».

Посилання або `.txt` файл можна також перетягнути у вікно або скористатися кнопкою «Вставити».

## Знімки екрана

<p align="center">
  <img src="screenshots/main.PNG" alt="Головний екран" width="600">
</p>

<p align="center">
  <img src="screenshots/settings.PNG" alt="Налаштування" width="600">
</p>

## Структура проєкту

```
├── app/                    # код застосунку
│   ├── main_window.py      # головне вікно
│   ├── download_manager.py # черга завантажень
│   ├── download_task.py    # модель завдання
│   ├── threads.py          # воркери (відомості, завантаження, обкладинки)
│   ├── ydl_options.py      # параметри yt-dlp з налаштувань
│   ├── settings_tab.py     # сторінка налаштувань
│   ├── history_tab.py      # сторінка історії
│   ├── update_checker.py   # перевірка yt-dlp і релізів застосунку
│   ├── translation.py      # локалізація
│   └── version.py          # версія застосунку
├── assets/                 # іконки, логотипи та переклади (en, ru, uk, zh, fr, es)
├── tests/                  # pytest
├── main.py                 # точка входу
├── requirements.txt        # залежності Python
└── UniversalMediaDownloader.spec, installer.iss  # збірка для Windows (див. .github/workflows)
```

## Відомі проблеми

**YouTube не працює, помилка «Signature solving failed».** Для YouTube yt-dlp потрібен рушій JavaScript. Установіть Deno (див. вище) і перезапустіть застосунок.

**Відео з VK не завантажується через субтитри.** Деякі формати субтитрів VK yt-dlp зберегти не може ([yt-dlp#17321](https://github.com/yt-dlp/yt-dlp/issues/17321)). Тоді застосунок повторює завантаження без субтитрів і позначає картку.

## Зворотний зв'язок

Знайшли помилку чи хочете нову функцію? [Створіть issue](https://github.com/Magerko/universal-media-downloader/issues). Для помилки вкажіть версію застосунку (вкладка «Про програму»), посилання, на якому воно зламалося, якщо воно публічне, і кінець журналу (кнопка «Відкрити логи»; для докладного журналу задайте `UMD_DEBUG=1`). Новини й оновлення: [Telegram](https://t.me/magerdev1). Pull request'и вітаються.

## Автор

**Magerko** · [Telegram](https://t.me/magerdev1) · Підтримати проєкт: [DonatePay](https://donatepay.eu/don/34347) · [у гривнях](https://donatello.to/magerdev1)

Дякуємо всім, хто вніс ідеї та переклади: Iliya Glazunov, Sagah123, iShawyha, Elerphore.

## Ліцензія

MIT, див. [LICENSE](LICENSE).
