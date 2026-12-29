<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.png"><img src="assets/logo-light.png" alt="Ripcord" width="420"></picture></p>
<p align="center"><b>Say it, and Claude does it on your computer, with a glass cursor of its own.</b></p>
<p align="center">No screenshots &nbsp;·&nbsp; No API key &nbsp;·&nbsp; One-file setup &nbsp;·&nbsp; Windows, with a Mac preview &nbsp;·&nbsp; MIT</p>
<p align="center"><img src="assets/demo.gif" alt="Ripcord's glass cursor searches a game library and opens a game while an order is typed" width="760"></p>

## Set it up

<p align="center"><a href="https://github.com/Adyanullah-Khan/ripcord/releases/latest/download/Install-Ripcord.cmd"><img src="assets/download.png" alt="Download for Windows" width="300"></a> &nbsp; <a href="https://github.com/Adyanullah-Khan/ripcord/releases/latest/download/Install-Ripcord-Mac.zip"><img src="assets/download-mac.png" alt="Download for Mac (preview)" width="300"></a></p>

### On Windows

**1. Double-click the file you downloaded.** It gets Python and Claude Code if you don't have them, installs Ripcord, connects it to Claude Code and opens it. It may ask you to sign in to Claude.

**2. Press <kbd>Ctrl</kbd> + <kbd>Alt</kbd> + <kbd>R</kbd>** anywhere.

**3. Talk.** It is already listening, and it goes when you stop. Or just type.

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

### On a Mac

**This is an early preview that hasn't been tried on a real Mac yet**, so expect rough edges.

**1. Download it with the Mac button above, then double-click Install Ripcord.** If it arrives as a zip, double-click that first. It gets everything, connects it to Claude Code and opens Ripcord. It may ask you to sign in to Claude.

**2. Turn on Terminal** in the Accessibility list it opens. Setup carries on by itself.

**3. Press <kbd>Control</kbd> + <kbd>Option</kbd> + <kbd>R</kbd>** anywhere, type what you want and press Return. Hold <kbd>Esc</kbd> to stop it.

<details><summary><b>Your Mac blocked the file?</b></summary>

It isn't signed with Apple, so your Mac will block it the first time. [Read what it does](install-mac.sh) first if you like. Then either open **System Settings > Privacy & Security**, scroll down and choose **Open Anyway**, or open Terminal and paste this instead. It does the same thing:

```bash
curl -fsSL https://raw.githubusercontent.com/Adyanullah-Khan/ripcord/main/install-mac.sh | bash
```

</details>

Voice isn't in the Mac version yet. [What works, what doesn't and what that permission allows](MAC.md).

## Connect it to Claude Code

The installer already did this, on both. To do it by hand on Windows:

```powershell
python -m ripcord connect
```

Then ask Claude Code for something on your PC, such as *"open the docs in Chrome and find the install page"*, and it hands the job to Ripcord. In any other app that takes MCP servers:

```json
{ "mcpServers": { "ripcord": { "command": "python", "args": ["-m", "ripcord", "mcp"] } } }
```

<img src="assets/hero.png" alt="Say it. Claude does it. A second cursor for your Windows PC. Yours stays yours.">

## Five things to try

### Cursor swarm

<img src="assets/swarm.gif" alt="An animated example: three glass cursors read three shop windows at the same time, then one answer says which is cheapest" width="900">

> compare the price of a Raspberry Pi 5 on The Pi Hut, Pimoroni and Amazon

Claude splits the job, and up to four cursors work at once, each with its own window and its own Claude. You get one answer, and the last page each one used stays open so that you can check it. That order took 34 seconds here. It works on anything whose parts don't depend on each other: start with *"compare"* or *"swarm"*. It uses your Claude allowance faster, and some shops block it. The animation is drawn, not recorded.

### Teach it once

<img src="assets/teach.png" alt="Do it once, say remember that as start revision, then just say start revision. First time 7.1 seconds, from memory 3.2 seconds.">

After an order works, say *"remember that as start revision"*. From then on, *"start revision"* runs the same steps without Claude. If a button has gone, Claude takes over and saves the new way. *"My routines"* lists them and *"forget start revision"* removes one. It repeats the steps, but doesn't check the result the way Claude does.

### Claude tests what it builds

<img src="assets/test.png" alt="Ripcord uses a packing list app, finds that Delete does not work, and Claude fixes it">

In Claude Code, run `/mcp__ripcord__test-my-app`, or ask it to test your app with Ripcord. It clicks through your app like a person, reports what passed and failed, and Claude fixes the code and tries again. Without Claude Code:

```powershell
python -m ripcord test http://localhost:3000 "adding Milk shows Milk in the list" "Delete Milk removes it"
```

On pages served from your own PC (`localhost`) it may press any button, Submit and Delete included, so use test data. It reads words, so it can't judge colours or layout.

### When this, do that

<img src="assets/when.png" alt="When my download finishes, open it. Tell me when this page says in stock. When this closes, open Spotify.">

Claude reads your sentence once, then the watching happens on your PC. It can wait for words to appear or go, a download to finish, or a window to close. It does the order once, watches up to five things for up to 12 hours, and only while Ripcord is open. It opens documents, pictures and media by itself, and leaves programs to you.

### Rewind

<img src="assets/rewind.png" alt="Undo that: typed text put back, tick box unticked, window closed, and scrolling listed as not undone">

Say *"undo that"*, or right-click the box. It closes what it opened, puts text back and unticks boxes, last step first, then says what it couldn't undo. Most button presses can't be undone. **What it did**, in the same menu, shows the history.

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

Press <kbd>Ctrl</kbd> + <kbd>Alt</kbd> + <kbd>R</kbd> and talk. There is no second button and no Enter: it goes when you stop, and waits if you stop on "and". If you say *"open Steam and ..."*, Steam starts opening while you are still talking.

Two small [Whisper](https://github.com/SYSTRAN/faster-whisper) models on your PC do the listening, so it works the same for everyone and your voice isn't sent anywhere. They know the names of your games and apps. Claude gets the words, plus anything else they might have been, and works out what you meant: *"geometry desk"* becomes Geometry Dash. If it can't tell, it asks instead of guessing. English only for now.

It answers out loud, and the answer stays on screen until you close it or it has been there a while. If it asks you something, it listens for your reply. By default it uses the voice Windows comes with. If you run a better text-to-speech server on your PC, name it in `~/.ripcord/settings.json` ([how](ripcord/voice.py)). To turn speaking off, right-click the box.

## Practice mode

Right-click the box and tick **Practice mode**, or run `python -m ripcord practice`. It moves its cursor to what it would press and tells you the steps, but presses, types and opens nothing. It shows the first few steps only, because the next window never opens.

## You stay in charge

<img src="assets/you-stay-in-charge.png" alt="Your mouse stays yours. It leaves send, buy, delete, install and sign in to you. Hold Esc to stop.">

- **It looks at button names to decide what is risky.** That catches the usual ones, but a button with an odd name could get past it. Watch it the first few times.
- **It stays out of** terminals, password managers, Windows Security and Claude's own windows.
- **It never types into password boxes.**
- **A few things need your real mouse or keyboard.** Then it waits for you to pause, borrows them for a moment and puts them back.
- **It stops by itself** after a minute, or about two for a swarm.

## What leaves your computer

- **Sent to Claude:** your order, and the text of the window it is working in. That can include an email or a message if one is open there.
- **Not sent:** pictures of your screen. Two things look at the screen on your PC: the glass effect reads the patch under the cursor so that it can bend it, and the text reader reads a window whose buttons have no names. Both happen in memory. The pictures are never saved or sent, only the words.
- **Kept on your PC,** in the `.ripcord` folder in your user folder: your last 300 orders with their steps, and your routines. The history leaves out what it typed, but keeps your order as you said it. **Routines do keep the text they type**, so don't teach it anything secret. Set `RIPCORD_HISTORY=0` to keep no history.
- **Ripcord itself** has no account, no server and no tracking. When you talk to it, your voice is turned into text on your PC and the sound is not kept. Claude gets the words. The microphone is only open while the bars are moving.

## Commands

| | |
|---|---|
| `python -m ripcord` | The box. Ctrl + Alt + R brings it back |
| `python -m ripcord "open Notepad"` | One order |
| `python -m ripcord practice "open Notepad"` | Says what it would do. Does nothing |
| `python -m ripcord swarm "compare ..."` | Several cursors, one answer |
| `python -m ripcord teach "name" "the order"` | Does it and remembers how |
| `python -m ripcord when "my download finishes, open it"` | Waits, then does it |
| `python -m ripcord test URL "a check" "another"` | Tests an app |
| `python -m ripcord routines` or `history` | What it was taught, what it did |
| `python -m ripcord check` | What is ready and what is missing |
| `python -m ripcord demo` | Shows the cursor. Presses nothing |
| `python -m ripcord connect` | Adds it to Claude Code |

Set `RIPCORD_MODEL` to use another Claude model, for example `haiku` or `opus`.

## What it can't do yet

- Play games or draw.
- Understand pictures or icons with no words on them. It can only press what has a name or shows a word.
- Read every word right. In apps that don't name their buttons, some words get missed or misread, so watch it there.
- Run on Linux. The [Mac version](MAC.md) is an untested preview.
- Show its cursor in screenshots or screen recordings. It hides from them so that it doesn't see itself through the glass. The animation at the top is drawn with the same glass, not recorded.

## Remove it

```powershell
claude mcp remove --scope user ripcord; python -m pip uninstall -y ripcord-pc; Remove-Item -Recurse "$HOME\.ripcord" -ErrorAction SilentlyContinue; Remove-Item "$([Environment]::GetFolderPath('Programs'))\Ripcord.lnk"
```

## Under the hood

[`engine.py`](ripcord/engine.py) decides what to do, [`tricks.py`](ripcord/tricks.py) is the five things above, [`hands.ps1`](ripcord/hands.ps1) presses the buttons and draws the cursor, [`box.py`](ripcord/box.py) is the box, [`ears.py`](ripcord/ears.py) listens and [`mcp.py`](ripcord/mcp.py) is the server. The pictures here come from [`design/pictures.py`](design/pictures.py). Run the tests with `python -m unittest discover tests`.

Inspired by [Freefall](https://github.com/walidboulanouar/freefall) and OpenAI's Skydive. Ripcord shares no code with either. It is an unofficial project, not made or endorsed by Anthropic. Claude is a trademark of Anthropic.

[MIT licence](LICENSE)
