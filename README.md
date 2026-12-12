# Daily Dhamma

Shows a verse from the *Dhammapada* on your Windows desktop every day, as a frosted-glass widget drawn over your own wallpaper. It updates by itself when you log in and every time your laptop wakes from sleep.

![Preview]("assets\wallpapers\wallpaper_2026-12-12.png")

## Features

- **One verse per day.** The same verse shows all day, however many times your laptop wakes up.
- **No repeats for 414 days.** Verses are walked through in a fixed shuffled order, so every verse is shown once before any comes back.
- **Glass-style widget** drawn on your own wallpaper, with a blurred panel, soft shadow and attribution (verse number and chapter).
- **Fully automatic.** A Windows scheduled task runs it at log-on and after every wake-up. Nothing stays running in the background.
- **Offline.** The whole book is stored in a local JSON file.

## Requirements

- Windows 10 or 11
- [uv](https://docs.astral.sh/uv/) (installs Python and the dependencies for you)
- Git (only if you clone the repository)

## Setup

**1. Get the project and install the dependencies**

```powershell
git clone https://github.com/<your-username>/daily-dhamma.git
cd daily-dhamma
uv sync
```

**2. Add your wallpaper**

Copy the image you currently use as your desktop wallpaper into the `assets` folder and name it `background.png` (`.jpg`, `.jpeg`, `.webp` and `.bmp` also work). Create the `assets` folder if it doesn't exist.

The widget is always drawn on a fresh copy of this image, so your original is never modified. Do not point it at your current desktop wallpaper after the first run, because that file will contain yesterday's widget.

**3. Try it once**

```powershell
uv run core/set_widget.py
```

Your wallpaper should change straight away.

**4. Make it run automatically**

```powershell
powershell -ExecutionPolicy Bypass -File .\install_task.ps1
```

This creates a scheduled task called `DailyDhamma` that runs at log-on and after every wake-up from sleep or hibernate. A normal PowerShell window is usually enough. If you get "Access is denied", open PowerShell as Administrator, `cd` into the project folder and run it again.

Test the task:

```powershell
Start-ScheduledTask -TaskName DailyDhamma
Get-ScheduledTaskInfo -TaskName DailyDhamma | Select-Object LastRunTime, LastTaskResult
```

A `LastTaskResult` of `0` means success.

To remove it:

```powershell
Unregister-ScheduledTask -TaskName DailyDhamma -Confirm:$false
```

## Customising

Open `core/set_widget.py` and edit the settings near the top:

| Setting | What it does |
|---|---|
| `POSITION` | `top-left`, `top-right`, `bottom-left`, `bottom-right` or `center` |
| `TEXT_COLOR`, `ACCENT_COLOR` | Colours of the verse and the small text |
| `GLASS_TINT`, `GLASS_STRENGTH` | Colour and darkness of the glass panel |
| `BLUR_RADIUS` | How frosted the glass looks |
| `QUOTE_FONTS`, `SMALL_FONTS` | Fonts, tried in order (Windows fonts in `C:\Windows\Fonts`) |

To use a new wallpaper, replace `assets/background.png`.

## Project structure

```
daily-dhamma/
├── core/
│   ├── parse_quotes.py    # turns the book's text file into data/quotes.json
│   ├── daily_quotes.py    # picks today's verse
│   └── set_widget.py      # draws the widget and sets the wallpaper
├── data/
│   ├── the_dhammapada.txt # the book, as plain text
│   └── quotes.json        # the verses, grouped by chapter
├── assets/
│   ├── background.png     # your wallpaper (not committed)
│   └── wallpapers/        # generated daily images (not committed)
├── install_task.ps1       # registers the scheduled task
├── pyproject.toml
└── uv.lock
```

## Rebuilding the verse list (optional)

`data/quotes.json` is included, so you don't need this. To regenerate it from the text file:

```powershell
uv run core/parse_quotes.py
```

The script expects `data/the_dhammapada.txt` and checks that it finds all 423 verses. Verses that the book prints together (for example 58 and 59) are stored as one entry, with a `verse_label` like `"58-59"`.

The JSON looks like this:

```json
{
  "book": "The Dhammapada",
  "translation": "F. Max Müller (1881)",
  "chapters": [
    {
      "chapter_number": 1,
      "title": "The Twin-Verses",
      "verses": [
        { "verse_number": 1, "verse_label": "1", "text": "All that we are is..." }
      ]
    }
  ]
}
```

## Troubleshooting

**The wallpaper is a plain dark colour.** `assets/background.*` is missing. Add your wallpaper image and run again.

**The task ran (result `0`) but nothing changed.** The task runs with `pythonw.exe`, which hides error messages. Run the script by hand to see the real error:

```powershell
.\.venv\Scripts\python.exe core\set_widget.py
```

**It stopped working after I moved the folder or recreated `.venv`.** Run `install_task.ps1` again so the task points to the new paths.

**Nothing happens after waking the laptop.** Check that `LastRunTime` changes after a wake-up. The task uses the Windows power event "resume from sleep", and some laptops with Modern Standby report it differently. The log-on trigger still works after a restart.

**Limits.** The widget is part of the wallpaper image, so it updates once per run, can't be clicked or dragged, and desktop icons appear on top of it. It sizes the image for your main display. It changes the desktop wallpaper only, not the lock screen.

## Credits

The text is *Dhammapada, a Collection of Verses*, translated from Pali by F. Max Müller (1881, *Sacred Books of the East*, vol. 10), from [Project Gutenberg](https://www.gutenberg.org/ebooks/2017). The translation is in the public domain.

## License

The code is released under the MIT License (see `LICENSE`).
