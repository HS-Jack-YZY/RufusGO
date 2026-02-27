<!-- Generated: 2026-02-27 | Files scanned: 22 | Token estimate: ~700 | Updated: 2026-02-27 -->

# Architecture Overview

## Project Type
Python 3.12 CLI application — batch Amazon RUFUS AI chat automation via Playwright.

## Entry Point
```
rufusgo/__main__.py → cli.py:main()
```
`main()` is a Click command that loads config, launches the browser, and runs `run_batch()`.

## Execution Flow
```
CLI (Click)
 │
 ├─ load_config()          config/settings.yaml → AppConfig (frozen dataclasses)
 ├─ read_questions()       CSV/Excel → List[str]
 ├─ build_run_dirs()       data/output/run_YYYYMMDD_HHMMSS/
 │
 └─ BrowserManager         persistent Chromium context (async context manager)
     │
     ├─ LoginManager.is_logged_in()        check nav bar text
     │   └─ .prompt_manual_login()         open /ap/signin, poll until logged in
     │
     └─ for question in questions:
         ├─ RufusInteractor.ask()           open panel → type → submit → poll
         ├─ ScreenshotCapture               chat pane + individual product cards
         ├─ ProductExtractor                click "More details" → capture URL → go back
         └─ ExcelWriter.write()             incremental save (openpyxl + Pillow)
```

## Package Map
```
rufusgo/                 1,619 lines across 22 files
├── __main__.py          entry point (5 lines)
├── cli.py               CLI definition + batch orchestration (245 lines)
├── amazon/
│   ├── login.py         login detection & manual login flow (135 lines)
│   └── rufus.py         RUFUS chat interaction + retry (215 lines)
├── browser/
│   ├── context.py       persistent browser lifecycle (77 lines)
│   └── stealth.py       anti-detection launch args (42 lines)
├── capture/
│   └── screenshot.py    chat pane + product card screenshots (212 lines)
├── extraction/
│   ├── product_extractor.py  product card data extraction (142 lines)
│   └── response_parser.py    RUFUS text response parsing (49 lines)
├── output/
│   ├── models.py        ProductCard (frozen), RufusResult (mutable) (29 lines)
│   └── excel_writer.py  Excel export with embedded images (154 lines)
└── utils/
    ├── config_loader.py  YAML → frozen dataclass config (187 lines)
    ├── delays.py         random_delay(), human_type() (32 lines)
    ├── logger.py         structured logging setup (42 lines)
    └── retry.py          async_retry decorator (52 lines)
```

## Key Design Decisions
- **Persistent browser context**: cookies/session survive across runs (no re-login)
- **Frozen dataclasses**: `AppConfig` and `ProductCard` are immutable
- **Incremental Excel saves**: results written after each question (crash-safe)
- **Style-override screenshots**: JS expands scrollable ancestors before capture, restores after (full-content screenshots)
- **Navigation-based URL extraction**: product cards lack `<a href>`, so URLs are captured by clicking "More details" and reading `page.url`
