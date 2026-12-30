<p align="center"><img src="docs/icon.png" width="120" alt="Deskmate"></p>
<h1 align="center">Deskmate</h1>
<p align="center"><b>A little black cat that follows your mouse around the desktop.</b></p>

<p align="center"><img src="docs/poses.png" width="760" alt="Deskmate poses"></p>

## What she does

| You | She |
|---|---|
| Move the mouse | Walks or runs after it, in any direction, and watches it with her eyes |
| Stop just out of reach | Sometimes crouches and pounces |
| Click near her | Jumps in surprise |
| Scroll near her | Chases her tail |
| Move the pointer gently over her head | Enjoys being petted ♥ |
| Shake the mouse | Gets dizzy |
| Mute Windows | Hugs her head |
| Do nothing | Waves, then curls up and sleeps |

Your clicks go straight through her, and she hides while an app is fullscreen.

## Install

1. Download `Deskmate-Setup.exe` from the [latest release](https://github.com/M-Rifqy/deskmate/releases/latest) and run it. No admin rights needed.
2. Right-click the cat icon in the tray for the menu: follow, reactions, sounds, white outline, size, language, start with Windows, check for updates, quit.

Windows may show **"Windows protected your PC"** because the app isn't code-signed yet. Click **More info → Run anyway**.

**Coming from Deskmate 2?** Version 3 replaces the pixel cat in place. It doesn't have her Pomodoro timer, reminders, feeding, window climbing or multiple cats.
The pixel version is still in [`classic/`](classic/), and its last installer is [v2.2.1](https://github.com/M-Rifqy/deskmate/releases/tag/v2.2.1).

## Privacy

Deskmate reads the pointer position, whether a mouse button was pressed or the wheel turned, and whether Windows is muted. None of it is recorded or sent.
It goes online only when you click **Check for updates**. Settings are kept in `%APPDATA%\Deskmate`.

## For developers

```
app/         the Windows app (C#, no dependencies): Rig.cs draws, Brain.cs decides, Program.cs is the window and tray menu, Updates.cs installs updates
sounds/      cat sounds, built into the exe
prototype/   the browser version the app was ported from, and the pose sheets
classic/     Deskmate 1 and 2, the pixel cat (Python)
```

Build with the compiler that ships with Windows (the installer also needs [Inno Setup 6](https://jrsoftware.org/isinfo.php)):

```powershell
powershell -ExecutionPolicy Bypass -File build.ps1 -Test
```

`-Test` plays every reaction with a pretend pointer and saves a picture and a report in `build\`.

**Releasing:** change the version in `app/Program.cs`, commit, then push a matching tag such as `v3.0.0`. GitHub Actions builds and publishes it.

## License

[MIT](LICENSE)
