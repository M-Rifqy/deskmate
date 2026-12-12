<p align="center">
  <img src="sprites/icon.png" width="120" alt="Deskmate">
</p>

<h1 align="center">Deskmate</h1>

<p align="center">
  <b>A tiny cat that lives on top of your taskbar.</b><br>
  She walks, runs, sits, dozes off, and loves a good pet.
</p>

<p align="center">
  <a href="https://github.com/M-Rifqy/deskmate/releases/latest/download/Deskmate-Setup.exe"><b>⬇️ Download for Windows</b></a>
  &nbsp;·&nbsp;
  <a href="#how-to-use">How to use</a>
  &nbsp;·&nbsp;
  <a href="#faq">FAQ</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Windows-10%20%7C%2011-0078D4?logo=windows&logoColor=white" alt="Windows 10 | 11">
  <img src="https://img.shields.io/github/v/release/M-Rifqy/deskmate?label=version&color=a8876f" alt="Version">
  <img src="https://img.shields.io/badge/free-no%20ads-7cb87c" alt="Free, no ads">
</p>

<p align="center">
  <img src="docs/demo.gif" alt="Deskmate cat walking on the taskbar" width="720">
</p>

---

## What is Deskmate?

Deskmate is a **desktop pet**: a pixel-art Ragdoll cat that lives on your screen.
She strolls along your taskbar while you work, without getting in the way of your windows.
Sometimes she runs, sometimes she sits and looks around, and when she gets tired, she lies down for a nap.

Perfect company for work, study, or just making your desktop feel a little more alive. 🐾

## Meet the cat

<p align="center">
  <img src="docs/poses.png" alt="Deskmate cat poses" width="860">
</p>

| When | What she does |
|---|---|
| 🐾 On her own | Strolls around, runs now and then, sits, looks around, jumps, and turns around when she reaches the edge |
| 😺 Feeling playful | Chases her own tail, pounces, swats the air, meows, or grooms her paws |
| 😴 Getting tired | Yawns, lies down, naps with a "zzz", then wakes up with a big stretch |
| 💕 You click her | She leans into the pet and hearts pop up |
| 🥰 You keep petting her | She rolls onto her back, then happily kneads ("makes biscuits") |
| ❓ You click her while she's asleep | She wakes up confused |
| ❗ You pick her up | She dangles with her legs swinging. Hold her too long and she gets grumpy 💢 |
| 🪂 You let go | She falls, paws flailing, and lands back on the taskbar |

## Features

- **Always on top, never in the way**: she stays above your windows, but only takes up the space of her own body.
- **Interactive**: click to pet her, drag to move her.
- **Tray icon**: every setting lives in one menu, no hidden tricks to learn.
- **Adjustable speed**: Slow, Normal, or Fast.
- **Start with Windows**: turn it on or off anytime.
- **Lightweight & offline**: no internet needed, no data collected.
- **Easy to install and remove**: a regular installer, no admin rights required.

## Install

1. **[Download `Deskmate-Setup.exe`](https://github.com/M-Rifqy/deskmate/releases/latest/download/Deskmate-Setup.exe)**
2. Open the file and follow the setup steps.
3. Done! Your cat will appear on top of the taskbar.

> [!NOTE]
> Windows may show **"Windows protected your PC"**. Click **More info → Run anyway**.
> This appears because Deskmate doesn't have a (paid) code-signing certificate yet, not because it's harmful.
> The full source code is open in this repo for anyone to review.

## How to use

| Action | Result |
|---|---|
| **Click** the cat | Pet her 💕 |
| **Click 3 times** quickly | She rolls over for belly rubs |
| **Click + drag** the cat | Pick her up and move her |
| **Right-click** the cat | Open the menu |
| **Click** the cat icon in the tray | Show / hide the cat |
| **Right-click** the tray icon | Open the menu |

**Menu options:**

- **Hide / Show**: give the cat a break
- **Speed**: Slow · Normal · Fast
- **Start with Windows**
- **Quit**

> [!TIP]
> The tray icon is sometimes hidden behind the **^** arrow in the bottom-right corner.
> Drag the cat icon onto the taskbar to keep it always visible.

## FAQ

<details>
<summary><b>Is Deskmate safe?</b></summary>

Yes. Deskmate doesn't use the internet, doesn't collect any data, and doesn't need admin rights.
The only thing it saves is your settings, in `%APPDATA%\Deskmate\config.json`.
All of its source code is in this repo.
</details>

<details>
<summary><b>My antivirus flags Deskmate as a virus.</b></summary>

This is a fairly common *false positive* for Python apps bundled into an `.exe`.
You can add Deskmate to your antivirus exceptions, or run it straight from the source code
(see [For developers](#for-developers)).
</details>

<details>
<summary><b>How do I close Deskmate?</b></summary>

Right-click the cat or the tray icon, then choose **Quit**.
</details>

<details>
<summary><b>How do I uninstall it?</b></summary>

Open **Settings → Apps**, find **Deskmate**, and click **Uninstall**.
The "start with Windows" setting is cleaned up too.
</details>

<details>
<summary><b>Why doesn't the cat show up on my second monitor?</b></summary>

For now, Deskmate only walks on the taskbar of your main monitor.
</details>

<details>
<summary><b>Is it available for Mac or Linux?</b></summary>

Not yet. Deskmate currently supports Windows 10 and 11 only.
</details>

---

## For developers

<details>
<summary><b>Run from source</b></summary>

Requires Python 3.10+.

```powershell
pip install -r requirements.txt
pythonw desktop_pet.py
```
</details>

<details>
<summary><b>Build the app & installer</b></summary>

Building the installer requires [Inno Setup 6](https://jrsoftware.org/isinfo.php).

```powershell
powershell -ExecutionPolicy Bypass -File build.ps1
```

Output:
- `dist\Deskmate\Deskmate.exe`: the app
- `dist\Deskmate-Setup.exe`: the installer
</details>

<details>
<summary><b>Replacing or updating the sprites</b></summary>

The cat images in `sprites/` are cut automatically from the sprite sheets in `assets/`.
Run both scripts, in this order:

```powershell
python tools/slice_sprites.py --debug
python tools/slice_v2.py
```

- `slice_sprites.py` cuts the original sheet (`assets/spritesheet.webp`). With `--debug`,
  it saves the detected boxes to `build/slice_debug.png`.
- `slice_v2.py` cuts the newer sheets in `assets/v2/`. It finds each labelled row,
  separates frames that touch, and scales every sheet so the cat is the same size everywhere.
  The `SELECT` table at the top picks which sheet each animation comes from.

Both scripts strip out the text labels and flip the images to face right.

Files the app uses:

| File | Purpose |
|---|---|
| `idle_*`, `walk_*`, `run_*`, `sit_*`, `look_*` | Everyday movement |
| `turn_*` | Turning around |
| `yawn_*`, `lie_*`, `sleep_*`, `stretch_*` | Nap routine (`lie_*` also plays in reverse when waking up) |
| `groom_*`, `tailchase_*`, `meow_*`, `swat_*`, `pounce_ready_*`, `pounce_*` | Playful idle activities |
| `petted_*`, `belly_*`, `knead_*` | Petting reactions |
| `held_*`, `fall_*`, `land_*` | Being picked up, dropped, and landing |
| `jump_0` … `jump_3` | Jumping on her own: crouch, rise, fall, land |
| `happy_0`, `scratch_0`, `confused_0`, `angry_0` | Single poses |
| `icon.png` | Tray & app icon |

After changing the sprites, regenerate the README images with:

```powershell
python tools/make_readme_media.py
```
</details>

<details>
<summary><b>Project structure</b></summary>

```
desktop_pet.py              main app
sprites/                    cat animation frames (sliced)
assets/spritesheet.webp     original sprite sheet
assets/v2/                  extra sprite sheets (more animations, props)
tools/slice_sprites.py      slicer for the original sheet
tools/slice_v2.py           slicer for the extra sheets
tools/sheetlib.py           shared sprite detection helpers
tools/make_readme_media.py  README image generator
docs/                       README images
build.ps1                   builds the exe + installer
installer.iss               installer script (Inno Setup)
```
</details>

---

<p align="center">Made with 🤍 by <a href="https://github.com/M-Rifqy">M-Rifqy</a></p>
