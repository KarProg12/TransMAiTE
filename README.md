# TransMAiTE

### SDLXLIFF ↔ JSON / TXT desktop converter

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/)
[![GUI](https://img.shields.io/badge/GUI-tkinter-green.svg)](https://docs.python.org/3/library/tkinter.html)
[![License](https://img.shields.io/badge/License-MIT-lightgrey.svg)](LICENSE)
[![Downloads](https://img.shields.io/badge/Download-Releases-orange.svg)](https://github.com/KarProg12/TransMAiTE/releases)

**TransMAiTE** is a desktop application for exporting translatable text from one or more Trados `.sdlxliff` files and importing translations back into the original files.

It is useful when translations are prepared outside Trados Studio—for example with an AI tool or a text editor—while preserving SDLXLIFF segment structure and internal XML formatting tags.

No third-party Python packages are required when running from source, and no Python installation or dependencies are required when using the released executable.

---

## To-Do
- [ ] Add support for `.mqxliff` files

---

## Table of Contents

- [Key Features](#key-features)
- [Graphical Interface](#graphical-interface)
- [How It Works](#how-it-works)
- [Exported Files](#exported-files)
- [Installation](#installation)
- [Usage](#usage)
- [Supported Translation Behavior](#supported-translation-behavior)
- [Project Structure](#project-structure)
- [Important Notes](#important-notes)
- [License](#license)

---

## Key Features

### Single-file and batch export

- Select one or multiple `.sdlxliff` files.
- Export unique translatable segments into one `export.json` project.
- Create a single editable `source.txt` and `target.txt` for an entire batch.
- Identify repeated source text across selected files.
- Use streaming XML parsing to process large files efficiently.
- Open the export folder directly after creating the project files.

### Import and repopulation

- Synchronize translated lines from `target.txt` into `export.json`.
- Insert translations back into all referenced SDLXLIFF files.
- Preserve internal source tags such as `<g>` and `<x/>`.
- Set imported segment definitions to `Draft`.
- Mark automatically propagated repeated segments with `origin="auto-propagated"`.
- Create a `.bak` copy of every original SDLXLIFF file before the first import.
- Open the project folder directly from the import workflow.

### Segments excluded from export

The exporter skips segments that are:

- locked with `locked="true"`
- `Translated`
- `ApprovedTranslation`
- `ApprovedSignOff`
- `RejectedTranslation`
- `RejectedSignOff`

### Graphical interface

- Redesigned `tkinter` interface with a modern dark theme.
- Green-to-blue fade accents across workflow cards and action buttons.
- Sharp Windows fonts, including file-picker dialogs, with High-DPI awareness.
- Rounded cards, buttons, input fields, status bars, and custom dialogs.
- Automatic project-folder and `export.json` / `target.txt` path suggestions.
- Separate, clearly numbered **1. Export** and **2. Import** workflows.
- Dedicated **Open Folder** buttons for quick access to project files.
- Status bar and dedicated success, warning, and error dialogs.

## Graphical Interface

The latest GUI uses the `tkinter` standard library directly rather than `ttk` widgets:

- The two workflow steps are shown in rounded, dark cards with green-to-blue fading accents.
- File and folder paths can be entered or selected with **Browse...** buttons.
- Batch selections display the number of selected files and suggest a `_TransMAiTE_batch` output folder.
- Large **1. Export** and **2. Import** action buttons use rounded canvases with hover and pressed states.
- **Open Folder** buttons open the export or project folder in Windows File Explorer.
- The application enables Windows DPI awareness when available, so text remains sharp on High-DPI displays and in native file dialogs.
- The window icon is loaded from a PNG or ICO resource, with a fallback search for available ICO files.
- Success and error notifications use custom centered dialogs instead of the system message boxes.

---

## How It Works

```text
Single or multiple .sdlxliff files
              |
              |  1. Export
              v
export.json + source.txt + target.txt
              |
              |  Translate target.txt or edit export.json
              v
Translated target.txt
              |
              |  2. Import TXT → JSON → SDLXLIFF
              v
Original SDLXLIFF files updated in place
Safe .bak copies created for original files
```

### 1. Export

Select one or more SDLXLIFF files and choose an output folder.

The exporter:

1. Parses `<trans-unit>` elements in streaming mode.
2. Reads source segment markers from `seg-source`.
3. Checks segment status and lock state.
4. Removes duplicate source text.
5. Preserves existing target text where available.
6. Writes `export.json`, `source.txt`, and `target.txt`.

After export, use **Open Folder** to open the folder containing `export.json`, `source.txt`, and `target.txt`.

### 2. Translate

Edit `target.txt`, keeping exactly one line for every exported segment.

You can also edit the `target` values directly in `export.json`. If a segment contains a newline, represent it as `\n` in the TXT file.

```text
Source: Good morning.
Target: Dzień dobry.

Target with a newline:
Pierwsza linia\nDruga linia
```

### 3. Import

Select `export.json` and the translated `target.txt`, then start the import.

TransMAiTE:

- updates JSON targets from the TXT lines;
- propagates matching repeated-source translations;
- inserts targets into matching trans-unit and segment IDs;
- updates the segment confirmation status to `Draft`; and
- writes the updated SDLXLIFF files.

In batch mode, one TXT file can update all SDLXLIFF files referenced by `export.json`.

After import, use **Open Folder** to open the folder containing the project files.

---

## Exported Files

### `export.json`

Contains segment metadata, source and target text, repetition information, and source SDLXLIFF paths for batch operations.

```json
{
  "segments": [
    {
      "file": "C:/Projects/document.sdlxliff",
      "trans-unit_id": "123",
      "seg_id": "1",
      "status": "Not Translated",
      "source": "Source text",
      "target": "Translated text"
    }
  ],
  "repetitions": {
    "Repeated source text": [
      ["C:/Projects/document.sdlxliff", "123", "1"],
      ["C:/Projects/document.sdlxliff", "124", "1"]
    ]
  }
}
```

### `source.txt`

Contains the unique source segments, one segment per line:

```text
Source text
Another source segment
```

### `target.txt`

Contains translations in the same order as `source.txt`:

```text
Translated text
Another translated segment
```

Internal newlines are written as `\n` in TXT files and converted back to real newline characters during JSON import.

### Backup files

Before the first import into an SDLXLIFF file, TransMAiTE creates:

```text
original_filename.sdlxliff.bak
```

The backup is stored beside `export.json` and is created only if it does not already exist.

---

## Installation

### Download a release

1. Open the [Releases page](https://github.com/KarProg12/TransMAiTE/releases).
2. Download the latest `.exe` file.
3. Run the executable.

The Windows executable does not require Python or third-party package installation.

### Run from source

Requirements:

- Python 3.11 or newer
- `tkinter`

```bash
git clone https://github.com/KarProg12/TransMAiTE.git
cd TransMAiTE
python transmAIte.py
```

The source project uses the Python standard library only.

---

## Usage

1. Launch **TransMAiTE**.
2. In **STEP 1: Prepare text for translation**, select one or more source `.sdlxliff` files.
3. Select or confirm the output folder.
4. Click **1. Export**.
5. Use **Open Folder** or open `source.txt` and `target.txt` directly.
6. Add translations to `target.txt` in the same order as `source.txt`.
7. In **STEP 2: Put translated text back into Trados .sdlxliff file**, confirm `export.json` and select `target.txt`.
8. Click **2. Import**.
9. Open the updated SDLXLIFF files in Trados Studio.

For multiple files, export creates a `_TransMAiTE_batch` folder beside the first selected file by default.

---

## Supported Translation Behavior

- TXT line count must match the number of exported JSON segments.
- Trailing empty lines are ignored.
- Empty middle lines are preserved as empty translations.
- Existing target text is included in `export.json` during export.
- Repeated source text is deduplicated in the export and propagated during import.
- Translations containing valid inline XML are inserted as XML fragments.
- Invalid XML or plain text falls back to plain text inside the segment marker.
- XML namespaces are registered before the SDLXLIFF file is written.
- Tag mismatches and other development details are printed to the console.

---

## Project Structure

```text
TransMAiTE/
├── transmAIte.py       # tkinter desktop interface
├── converter.py         # SDLXLIFF, JSON, and TXT conversion logic
├── transmAIte_icon.ico  # application icon
├── README.md
├── TODO.md
└── LICENSE
```

### `transmAIte.py`

Provides:

- the redesigned graphical interface;
- Windows High-DPI awareness for sharp application and file-dialog text;
- rounded cards, buttons, inputs, and custom dialogs;
- green-to-blue workflow fades and hover states;
- file and folder selection;
- automatic path synchronization;
- **Open Folder** actions for export and import paths;
- status messages; and
- export and import task execution.

### `converter.py`

Provides:

- SDLXLIFF export to JSON and TXT;
- TXT import and synchronization with JSON;
- JSON import into one or multiple SDLXLIFF files;
- SDLXLIFF XML namespace and formatting-tag handling;
- repeated-source propagation; and
- automatic backup creation.

---

## Important Notes

- Keep backups of important SDLXLIFF projects even though TransMAiTE creates `.bak` files.
- Keep `source.txt` and `target.txt` line-aligned.
- Avoid changing the source segment order in `source.txt`.
- Preserve XML-like formatting tags when translating with AI tools.
- The app updates source SDLXLIFF files in place and writes a `.bak` copy beside `export.json`.
- The backup is created only once; subsequent imports do not replace it.
- Import overwrites matching target markers and changes matching segment definitions to `Draft`.
- The project has no third-party runtime dependencies.
- High-DPI awareness is attempted only on Windows and safely ignored on other platforms.
- Opening a folder uses Windows `os.startfile`; it is available on Windows releases.

---

## License

Copyright (c) 2026 Karol Stanek. All rights reserved.

This repository and its source code are made publicly available solely for viewing and portfolio evaluation purposes. Copying, modifying, distributing, or using any part of this code in personal or commercial projects is not permitted without explicit written permission.
