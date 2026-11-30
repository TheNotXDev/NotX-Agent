# Termux setup and testing

Install prerequisites:

```sh
pkg update && pkg upgrade -y
pkg install -y python git gh
```

Clone the repository (the private repository requires GitHub authentication):

```sh
cd ~
gh auth login
gh repo clone TheNotXDev/NotX-Agent
cd NotX-Agent
```

Install:

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"\n# Optional Discord interface:\n# python -m pip install -e ".[discord]"
```

Test:

```sh
python -m compileall -q src
pytest -q
notx --help
notx status
notx doctor
notx setup
notx acc
notx acc custom
notx acc --allow-tool terminal
notx terminal -- pwd
notx memory add "NotX is running in Termux"
notx memory list
notx memory search Termux
notx memory delete 1
```

Configure your own provider API key:

```sh
notx model --provider openai --name YOUR_MODEL_NAME
```

Supported provider names: `openai`, `anthropic`, `xai`, `custom`, `local`. Custom requires `--base-url`; local uses an OpenAI-compatible local endpoint. Hosted provider usage may be billed separately.

Run the foreground terminal agent or local API:

```sh
notx run
notx gateway
```

The gateway listens on localhost only and prints a bearer token at startup. Keep it private. Stop it with Ctrl+C.

Emergency stop:

```sh
notx stop
notx status
notx resume
```

Resuming requires two separate confirmations. Do not run NotX as root. Full System does not bypass Android/Linux permission boundaries.


## Optional Discord interface

Install the optional dependency:

```sh
python -m pip install -e ".[discord]"
```

In the Discord Developer Portal, enable the **Message Content Intent** for the bot. Then configure a bot token and at least one trusted Discord user ID:

```sh
notx discord --configure
notx discord
```

In an allowed channel, send `!notx your message`. Leave the channel allowlist blank only if the trusted user IDs should be allowed in every channel the bot can read. Discord chat cannot run terminal commands in this build. Keep the bot token private.
