<p align="center"><img src="docs/icon.png" width="120" alt="Deskmate"></p>
<h1 align="center">Deskmate</h1>
<p align="center"><b>A little black cat that follows your mouse around the desktop.</b></p>

<p align="center"><img src="docs/poses.png" width="760" alt="Deskmate poses"></p>
<p align="center"><img src="docs/coats.png" width="760" alt="The six coats: black, orange tabby, calico, tuxedo, ragdoll and gray"></p>

Pick her coat in the Deskmate window: black, orange tabby, calico, tuxedo, ragdoll or gray. Then dress her up with a hat, glasses and something around her neck.

- **Feed her**: she gets hungry over about four hours of use and asks for food. Give her fish, kibble or milk from the window or the tray menu. You can switch hunger off.
- **Toys**: a ball of yarn to drag and throw, a laser she chases, and a cardboard box she jumps into. Drag the box and she comes along.
- **Window climbing**: now and then she climbs a window that isn't maximized, sits or naps on top, and rides along when you move it. You can also drop her there yourself.
- **Your own sounds**: pick a WAV or MP3 for greeting, surprise, petting and eating.

## What she does

| You | She |
|---|---|
| Move the mouse | Walks or runs after it, in any direction, and watches it with her eyes |
| Stop just out of reach | Sometimes crouches and pounces |
| Click near her | Jumps in surprise |
| Scroll near her | Spins on the spot |
| Type, or leave the mouse alone | Goes to a corner of the screen, and comes back when the mouse moves |
| Leave the mouse alone a bit longer | Sometimes bites your cursor, trots around with it and puts it back. Move the mouse to take it back |
| Play music or a video | Puts on headphones and vibes to the beat |
| Hold Ctrl and drag her | Dangles from your pointer, gets cross if it takes too long, and lands when you let go |
| Move the pointer gently over her head | Enjoys being petted ♥ |
| Shake the mouse | Gets dizzy |
| Mute Windows | Hugs her head |
| Do nothing | Waves, then curls up and sleeps |

Your clicks go straight through her, and she hides while an app is fullscreen.

## Reminders and Pomodoro

- **Pomodoro**: while you focus she sits in the corner typing on her laptop and leaves your mouse alone. When it's break time she comes back with a sign. The time left is in the tray icon's tooltip and menu.
- **Break and water reminders**: she holds up a sign or drinks a glass of water. Only time you actually use the computer counts, and break reminders pause during a Pomodoro.

All of them are in the Deskmate window and the tray menu, and off until you turn them on.

## Install

1. Download `Deskmate-Setup.exe` from the [latest release](https://github.com/M-Rifqy/deskmate/releases/latest) and run it. No admin rights needed.
2. The Deskmate window opens with a live preview of the cat, a button for each reaction, the Pomodoro timer, reminders and settings. Closing it leaves the cat running; click the cat icon in the tray to open it again.
3. Right-click the tray icon for the quick menu: follow, reactions, Pomodoro, reminders, sounds, outline, size, colour, language, start with Windows, check for updates, quit.

Windows may show **"Windows protected your PC"** because the app isn't code-signed yet. Click **More info → Run anyway**.

**Coming from Deskmate 2?** Version 3 replaces the pixel cat in place and keeps your reminder, Pomodoro, sound, size and language settings. It doesn't have multiple cats.
The pixel version is still in [`classic/`](classic/), and its last installer is [v2.2.1](https://github.com/M-Rifqy/deskmate/releases/tag/v2.2.1).

## Privacy

Deskmate reads the pointer position, whether a mouse button was pressed or the wheel turned, whether something was typed (not which keys), how loud the speakers are (not the sound itself), and whether Windows is muted, how long the computer has been idle, whether Ctrl is held (to pick her up), and where windows are on the screen (to climb them), but not their titles or contents. None of it is recorded or sent.
It goes online only when you click **Check for updates**. Settings are kept in `%APPDATA%\Deskmate`.

## For developers

```
app/         the Windows app (C#, no dependencies): Rig.cs draws, Coats.cs has the colours, Wear.cs the accessories, Sounds.cs your own sounds, Toys.cs the toys, Roofs.cs finds windows to climb, Music.cs notices music, Brain.cs decides, Program.cs is the desktop cat and tray menu, Panel.cs is the Deskmate window, Reminders.cs is the timers, Updates.cs installs updates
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
