<!-- Generated: 2026-02-27 | Files scanned: 14 | Token estimate: ~850 | Updated: 2026-02-27 -->

# Backend — CLI Command Flow & Key Classes

## CLI Options (`cli.py:main`)
| Option | Type | Default | Purpose |
|--------|------|---------|---------|
| `--config` | str | `config/settings.yaml` | Config file path |
| `--input` | str | None | Override input file |
| `--headless` | flag | False | Headless browser mode |
| `--start-from` | int | 0 | Resume from question index (0-based) |

## Per-Question Pipeline
```
cli.py:run_batch()
 │
 ├─ LoginManager.check_login_on_current_page()   session-valid check (no navigation)
 │
 ├─ RufusInteractor.ask(page, question) → str
 │   ├─ _navigate_to_home()       page.goto(amazon.com)
 │   ├─ _open_rufus_panel()       click #nav-rufus-disco, wait for textarea
 │   ├─ _type_question()          human_type() char-by-char with random delays
 │   ├─ _submit_question()        click send button (fallback: Enter key)
 │   └─ _wait_for_response()      text-stability polling + loader hidden check
 │
 ├─ ScreenshotCapture.capture_chat_pane()         last .rufus-papyrus-active-turn
 ├─ ScreenshotCapture.capture_product_card()      per-card element screenshot
 │
 ├─ ProductExtractor.extract_products(page) → List[ProductCard]
 │   └─ _extract_single_card()
 │       ├─ _extract_title()               img alt attribute (untruncated)
 │       ├─ _extract_image_url()           img src attribute
 │       └─ _extract_url_by_navigation()   click → capture URL → go back
 │
 └─ ExcelWriter.write(results, path)              incremental save
```

## Key Classes

### `RufusInteractor` — `amazon/rufus.py` (215 lines)
Core RUFUS chat interaction. Keeps panel open across questions. Built-in retry with exponential backoff on `PlaywrightTimeout`/`TimeoutError`.
- `ask(page, question) → str`
- `_wait_for_response()` — dual-signal: loader hidden + text stable for N polls

### `LoginManager` — `amazon/login.py` (135 lines)
Login state detection via nav bar text. Manual login prompt with polling (no terminal input).
- `is_logged_in(page) → bool` — navigates to amazon.com
- `check_login_on_current_page(page) → bool` — non-navigating check
- `prompt_manual_login(page)` — opens /ap/signin, polls until done

### `BrowserManager` — `browser/context.py` (77 lines)
Async context manager for persistent Chromium context. Uses `stealth.build_launch_args()`.
- `launch() → BrowserContext`
- `new_page() → Page`

### `ProductExtractor` — `extraction/product_extractor.py` (142 lines)
Extracts product data from RUFUS response. URLs captured via click-navigate-back pattern.
- `extract_products(page) → List[ProductCard]`
- `get_card_locators(page) → Locator` — for screenshot capture

### `ExcelWriter` — `output/excel_writer.py` (154 lines)
Writes results to `.xlsx` with embedded thumbnail images (Pillow resize) and hyperlinks.
- `write(results, output_path)` — one row per product card

### `ScreenshotCapture` — `capture/screenshot.py` (212 lines)
Full-content screenshots via style-override technique. Injects JS to expand scrollable ancestors (`overflow:visible`, `maxHeight:none`), takes screenshot, then restores. Retry on failure.
- `capture_chat_pane(page, q_index) → Path | None` — last `.rufus-papyrus-active-turn`
- `capture_product_card(card_locator, q_index, card_index) → Path | None`
- JS helpers: `_JS_EXPAND_ANCESTORS` (expand up to 20 ancestors, skips fixed/sticky), `_JS_RESTORE_ANCESTORS`

### `AppConfig` — `utils/config_loader.py` (187 lines)
Frozen dataclass tree: `AppConfig → {BrowserConfig, AmazonConfig, DelaysConfig, RetryConfig, InputConfig, OutputConfig}`.
- `load_config(path) → AppConfig` — YAML → validated frozen dataclasses

## Utility Functions
| Function | File | Purpose |
|----------|------|---------|
| `random_delay(min_s, max_s)` | `utils/delays.py:13` | Async sleep random duration |
| `human_type(page, selector, text)` | `utils/delays.py:18` | Char-by-char typing with random delays |
| `async_retry(max_attempts, backoff_base)` | `utils/retry.py:11` | Decorator with exponential backoff |
| `setup_logger(name, level, log_file)` | `utils/logger.py:8` | Console + optional file logging |
| `read_questions(file_path, column)` | `cli.py:26` | CSV/Excel → List[str] via pandas |
