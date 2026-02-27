<!-- Generated: 2026-02-27 | Files scanned: 1 | Token estimate: ~350 -->

# External Dependencies

Source: `requirements.txt`

| Package | Version | Used In | Purpose |
|---------|---------|---------|---------|
| `playwright` | >=1.44.0 | `browser/`, `amazon/`, `capture/`, `extraction/` | Browser automation — persistent Chromium context, page navigation, element interaction, screenshots |
| `openpyxl` | >=3.1.0 | `output/excel_writer.py` | Excel file creation with styled headers, hyperlinks, and embedded images |
| `Pillow` | >=10.0.0 | `output/excel_writer.py` | Screenshot thumbnail resizing before Excel embed |
| `pandas` | >=2.0.0 | `cli.py:read_questions()` | CSV/Excel input file reading via `read_csv()`/`read_excel()` |
| `pyyaml` | >=6.0 | `utils/config_loader.py` | YAML config parsing via `yaml.safe_load()` |
| `click` | >=8.1.0 | `cli.py` | CLI framework — options (`--config`, `--input`, `--headless`, `--start-from`) |

## Stdlib Notable Usage
| Module | Used In | Purpose |
|--------|---------|---------|
| `asyncio` | `cli.py`, `amazon/`, `utils/delays.py` | Async event loop (`asyncio.run()`) and sleep |
| `dataclasses` | `output/models.py`, `utils/config_loader.py` | Frozen/mutable data models, `replace()` for immutable updates |
| `logging` | All modules | Structured logging via `utils/logger.py` |
| `pathlib` | `cli.py`, `capture/`, `output/` | File path handling |

## Runtime Requirements
- **Python 3.12+** (uses `type[X] | None` syntax, `Self` type)
- **Chromium browser** installed via `playwright install chromium`
- **Chrome channel** preferred (set in config: `browser.channel: "chrome"`)
