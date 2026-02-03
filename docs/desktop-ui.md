# Desktop UI

This project includes a lightweight desktop UI built with Python + Tkinter.
It mirrors the CLI workflow (today, WHAT, extracted notes, weekly review, tags).

## Requirements

- Python 3
- Tkinter

Install Tkinter on Ubuntu/Debian:

```bash
sudo apt install python3-tk
```

## Launch from the repo

```bash
python3 metabolic_ui.py
```

## Install a launcher

```bash
make ui
metabolic-ui
```

The launcher installs to:

- Script: `~/.local/bin/metabolic-ui`
- UI code: `~/.local/share/metabolic-notes/ui/metabolic_ui.py`

## Notes directory

The UI uses the same notes directory as the CLI. Set `NOTES_DIR` to override:

```bash
export NOTES_DIR="$HOME/notes"
```

## Environment overrides (optional)

- `PYTHON_BIN`: Override Python executable for the launcher.
- `METABOLIC_UI_PATH`: Run a custom path to `metabolic_ui.py`.
- `UI_DIR`: Override UI install directory (default:
  `~/.local/share/metabolic-notes/ui`).
