# Video Summary for Firefox

Is this YouTube video worth your time? Click a button and get a verdict, the core
content, the key points and the parts worth watching, before you press play.

<img src="screenshot.png" alt="Summary panel on a YouTube page" width="440">

- **On a video page:** click the toolbar button or press `Alt+Shift+S`.
- **Without opening the video:** right-click its thumbnail or title on YouTube and
  choose *Summarise this video*.
- Click a timestamp to jump there. `Esc` closes the panel.

## How it works

The extension passes the video's address to a small helper script on your computer.
The helper downloads the subtitles with [yt-dlp](https://github.com/yt-dlp/yt-dlp)
and asks a language model to summarise them: Claude, any model on OpenRouter, or one
running on your own computer. Summaries are saved, so reopening one is instant.

The extension does nothing without the helper, so you need both.

## Requirements

- Linux. macOS and Windows support is experimental: automated tests run there, but
  nobody has reported using it yet.
- Firefox 142 or newer
- Python 3.10 or newer
- A language model: [Claude Code](https://code.claude.com/) (the default), an API key, or
  a local model. See [Choosing a model](#choosing-a-model).

## Install

1. Get the code and set up the helper. Keep the folder: Firefox runs the helper from it.

   ```bash
   git clone https://github.com/pitkanentuukka/video-summary.git
   cd video-summary
   ./install.sh
   ```

   On Windows, install [Python](https://www.python.org/downloads/) first, then run this in
   PowerShell in place of `./install.sh`:

   ```powershell
   powershell -ExecutionPolicy Bypass -File install.ps1
   ```

2. If you have Claude Code installed and logged in, skip this step. Otherwise create the
   config file and [choose a model](#choosing-a-model) in it:

   ```bash
   mkdir -p ~/.config/video-summary
   install -m 600 config.example.json ~/.config/video-summary/config.json
   ```

   On Windows:

   ```powershell
   mkdir -Force ~\.config\video-summary
   copy config.example.json ~\.config\video-summary\config.json
   ```

3. Install the extension. `install.sh` builds an unsigned `video-summary.xpi`:

   - **Firefox ESR, Developer Edition or Nightly:** set `xpinstall.signatures.required`
     to `false` in `about:config`, then choose `about:addons` → gear → *Install Add-on
     From File…*. This setting allows any unsigned add-on, so only install ones you trust.
   - **Regular Firefox:** it only accepts signed add-ons. You can load this one until the
     next restart from `about:debugging` → *This Firefox* → *Load Temporary Add-on…*.

## Choosing a model

Edit `~/.config/video-summary/config.json` (`~` is your user folder on Windows too). Changes apply to the next summary.

**OpenRouter**

```json
{ "provider": "openrouter", "model": "anthropic/claude-haiku-5.5", "api_key": "sk-or-..." }
```

**Ollama**

```json
{ "provider": "ollama", "model": "your-model", "timeout": 900 }
```

**llama.cpp, LM Studio or anything else with an OpenAI-compatible API**

```json
{ "provider": "custom", "base_url": "http://localhost:8080/v1", "model": "your-model", "timeout": 900 }
```

Local models need a context window that fits the whole transcript, roughly 15,000 tokens
per hour of English speech and more in many other languages. Default windows are often
smaller. Without a GPU, a long video can take many minutes.

| Key | Default | Meaning |
|---|---|---|
| `provider` | `claude-code` | `claude-code`, `anthropic`, `openrouter`, `openai`, `ollama` or `custom` |
| `model` | `claude-haiku-5-5` | Model name as the provider spells it. Required except for the two Claude providers. |
| `api_key` | `""` | Key for the provider. Not used by `claude-code`, usually not needed locally. |
| `base_url` | set by provider | API address up to and including `/v1`. Required for `custom`. |
| `timeout` | `180` | Seconds to wait for the model |
| `languages` | `["English"]` | Languages you want summaries in. A video in one of them is summarised in its own language, any other in the first one. |

## Privacy and cost

- The video's title, channel, description, chapters and subtitles are sent to the
  provider you choose. With a local model they stay on your computer.
  Subtitles are downloaded from YouTube by your own computer. There is no other server
  and no tracking.
- The extension can only read a page when you use it there.
- Usage is billed by your provider, or counts towards your Claude plan with Claude Code.
  With Claude Haiku 5.5 through an API, a typical video costs well under one US cent.
- Saved summaries are in `~/.cache/video-summary/`. Delete a file to get a fresh
  summary; changing the model also does that.

## Problems

- **No subtitles:** videos without any, even automatic ones, can't be summarised.
- **Subtitles stopped working:** YouTube changes often. Run the installer again to
  update yt-dlp.
- **Something else:** `./run-host --cli "https://youtu.be/VIDEO_ID"` runs the helper
  in a terminal and shows the error (`run-host.bat` on Windows).

Summaries are written by an AI from often automatic subtitles, so they can be wrong.

## Development

`python3 -m unittest` runs the tests and `npx web-ext lint --source-dir extension`
checks the extension. `python3 browser_test.py` tries it in a headless Firefox. Run `./install.sh` after changing `extension/`, then install the
`.xpi` again. Changes to `host.py` apply immediately.

## Uninstall

Remove the extension, this folder, `~/.config/video-summary`, `~/.cache/video-summary` and
`~/.mozilla/native-messaging-hosts/video_summary.json` (on macOS:
`~/Library/Application Support/Mozilla/NativeMessagingHosts/video_summary.json`; on
Windows the registry key `HKCU\Software\Mozilla\NativeMessagingHosts\video_summary`).

## Licence

[MIT](LICENSE). Not affiliated with YouTube, Mozilla or any model provider.
