<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.png"><img src="assets/logo-light.png" alt="Ripcord" width="420"></picture></p>
<p align="center"><b>Say it, and Claude does it on your Windows PC, with a glass cursor of its own.</b></p>
<p align="center">No screenshots &nbsp;·&nbsp; No API key &nbsp;·&nbsp; One-file setup &nbsp;·&nbsp; MIT</p>
<p align="center"><img src="assets/demo.gif" alt="Ripcord's glass cursor searches a game library and opens a game while an order is typed" width="760"></p>

## Set it up

<p align="center"><a href="https://github.com/Adyanullah-Khan/ripcord/releases/latest/download/Install-Ripcord.cmd"><img src="assets/download.png" alt="Download for Windows" width="300"></a></p>

**1. Double-click the file you downloaded.** It gets Python and Claude Code if you don't have them, installs Ripcord, connects it to Claude Code and opens it. It may ask you to sign in to Claude.

**2. Press <kbd>Ctrl</kbd> + <kbd>Alt</kbd> + <kbd>R</kbd>** anywhere.

**3. Say what you want.** Type it, or press the keys again and talk. It goes when you stop talking.

> open Steam, go to my library and open Terraria's page
>
> go on YouTube, search for lofi and open the first video
>
> open calculator and work out 12 times 34

It uses the Claude plan you already have. You need Windows 10 or 11.

<details><summary><b>Windows blocked the file?</b></summary>

The installer isn't signed, so Windows may warn you, and Smart App Control blocks it completely. [Read what it does](install.ps1) first if you like. Then open PowerShell from the Start menu and paste this instead. It does the same thing:

```powershell
irm https://raw.githubusercontent.com/Adyanullah-Khan/ripcord/main/install.ps1 | iex
```

</details>

## Connect it to Claude Code

The installer already did this. To do it by hand:

```powershell
python -m ripcord connect
```

Then ask Claude Code for something on your PC, such as *"open the docs in Chrome and find the install page"*, and it hands the job to Ripcord. In any other app that takes MCP servers:

```json
{ "mcpServers": { "ripcord": { "command": "python", "args": ["-m", "ripcord", "mcp"] } } }
```

<img src="assets/hero.png" alt="Say it. Claude does it. A second cursor for your Windows PC. Yours stays yours.">

## How it works

<img src="assets/how-it-works.png" alt="You give an order. Windows hands over the button names of one window as text. Claude answers in short commands. Ripcord's own cursor presses the buttons, then it reads the window again until it is done. Simple orders skip Claude.">

Tools that control a PC usually send the AI picture after picture. Ripcord asks Windows for the names of the controls, the way a screen reader does, and sends those as a short list. Claude's answer is carried out line by line, while it is still being written.

Some apps, like Steam, don't name their buttons. For those, Windows' own text reader finds the words in the window, on your PC, and Ripcord can click the words. It needs a real click for these, so it borrows your mouse for an instant.

Times from one PC, one run each, on a Claude plan with Sonnet:

| Order | Time |
|---|---|
| Open Calculator (no AI needed) | 0.2 s |
| Click a button by its name (no AI needed) | 0.5 s |
| Steam: open a game's page | 4.5 s |
| Calculator: work out 12 × 34 | 6 s |
| YouTube: search, then open the first video | 9 s |

## The cursor

<img src="assets/states.png" alt="The cursor's edge glow: beating orange while thinking, steady orange while working, slow amber while waiting, green when done, red when stopped">

It is liquid glass: it bends whatever is behind it as it moves. Only its edge glows, and the glow tells you what it is doing.

## Talking to it

Press <kbd>Ctrl</kbd> + <kbd>Alt</kbd> + <kbd>R</kbd> twice, or the microphone, and talk. There is no Enter to press. If you say *"open Steam and ..."*, Steam starts opening while you are still talking.

That works best with Windows' **Online speech recognition** on (right-click the box, then **Speech setting**). With it off, Ripcord uses Windows' voice typing instead, and starts once you stop.

## Practice mode

Right-click the box and tick **Practice mode**, or run `python -m ripcord practice`. It moves its cursor to what it would press and tells you the steps, but presses, types and opens nothing. It shows the first few steps only, because the next window never opens.

## You stay in charge

<img src="assets/you-stay-in-charge.png" alt="Your mouse stays yours. It leaves send, buy, delete, install and sign in to you. Hold Esc to stop.">

- **It looks at button names to decide what is risky.** That catches the usual ones, but a button with an odd name could get past it. Watch it the first few times.
- **It stays out of** terminals, password managers, Windows Security and Claude's own windows.
- **It never types into password boxes.**
- **A few things need your real mouse or keyboard.** Then it waits for you to pause, borrows them for a moment and puts them back.
- **It stops by itself** after a minute.

## What leaves your computer

- **Sent to Claude:** your order, and the text of the window it is working in. That can include an email or a message if one is open there.
- **Not sent:** pictures of your screen. Two things look at the screen on your PC: the glass effect reads the patch under the cursor so that it can bend it, and the text reader reads a window whose buttons have no names. Both happen in memory. The pictures are never saved or sent, only the words.
- **Ripcord itself** has no account, no server and no tracking. When you talk to it, Windows turns your voice into text, and Microsoft may process the sound online to do that. The microphone is only open while the button is lit or voice typing is showing.

## Commands

| | |
|---|---|
| `python -m ripcord` | The box. Ctrl + Alt + R brings it back |
| `python -m ripcord "open Notepad"` | One order |
| `python -m ripcord practice "open Notepad"` | Says what it would do. Does nothing |
| `python -m ripcord check` | What is ready and what is missing |
| `python -m ripcord demo` | Shows the cursor. Presses nothing |
| `python -m ripcord connect` | Adds it to Claude Code |

Set `RIPCORD_MODEL` to use another Claude model, for example `haiku` or `opus`.

## What it can't do yet

- Play games or draw.
- Understand pictures or icons with no words on them. It can only press what has a name or shows a word.
- Read every word right. In apps that don't name their buttons, some words get missed or misread, so watch it there.
- Run on Mac or Linux.
- Show its cursor in screenshots or screen recordings. It hides from them so that it doesn't see itself through the glass. The animation at the top is drawn with the same glass, not recorded.

## Remove it

```powershell
claude mcp remove --scope user ripcord; python -m pip uninstall -y ripcord-pc; Remove-Item "$([Environment]::GetFolderPath('Programs'))\Ripcord.lnk"
```

## Under the hood

[`engine.py`](ripcord/engine.py) decides what to do, [`hands.ps1`](ripcord/hands.ps1) presses the buttons and draws the cursor, [`box.py`](ripcord/box.py) is the box, [`ears.ps1`](ripcord/ears.ps1) listens and [`mcp.py`](ripcord/mcp.py) is the server. The pictures here come from [`design/pictures.py`](design/pictures.py). Run the tests with `python -m unittest discover tests`.

Inspired by [Freefall](https://github.com/walidboulanouar/freefall) and OpenAI's Skydive. Ripcord shares no code with either. It is an unofficial project, not made or endorsed by Anthropic. Claude is a trademark of Anthropic.

[MIT licence](LICENSE)
