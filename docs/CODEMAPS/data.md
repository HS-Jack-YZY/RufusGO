<!-- Generated: 2026-02-27 | Files scanned: 6 | Token estimate: ~600 | Updated: 2026-02-27 -->

# Data Layer

## Data Models (`output/models.py`)

### `ProductCard` (frozen dataclass)
```
rank: int                        # 1-based position in RUFUS response
title: str                       # from img alt attribute
url: str                         # captured via navigation
image_url: str                   # img src attribute
screenshot_path: Optional[str]   # path to card screenshot PNG
```

### `RufusResult` (mutable dataclass)
```
question_index: int              # 1-based question number
question_text: str               # original question
rufus_text_response: str         # extracted text from RUFUS
products: List[ProductCard]      # default []
chat_screenshot_path: Optional[str]
timestamp: datetime              # default datetime.now()
error: Optional[str]             # error message if failed
```

## Input
```
data/input/questions.csv         # default path (configurable)
├── Column: "question"           # configurable via input.question_column
└── Formats: .csv, .xlsx, .xls   # read via pandas
```

## Output Structure
```
data/output/
└── run_20260226_173440/         # timestamped per-run directory
    ├── rufus_results.xlsx       # main results file
    └── screenshots/
        ├── q001_chat.png        # chat pane screenshot
        ├── q001_card_001.png    # product card screenshot
        ├── q001_card_001_thumb.png  # Pillow-resized for Excel embed
        └── ...
```

Excel columns: `Question #`, `Question`, `RUFUS Response`, `Product Rank`, `Product Title`, `Product URL`, `Product Screenshot`, `Chat Screenshot`, `Timestamp`, `Error`

## Browser State
```
browser_profile/                 # persistent Chromium user data dir
├── Cookies, localStorage, IndexedDB
└── Survives across runs (no re-login needed)
```

## Configuration (`config/settings.yaml`)

| Section | Key Fields | Purpose |
|---------|------------|---------|
| `browser` | headless, channel, user_data_dir, viewport, locale, timezone_id | Browser launch params |
| `amazon` | base_url, CSS selectors (15 selectors), more_details_text | DOM interaction targets |
| `delays` | typing (80-200ms/char), streaming (500ms poll, 60s timeout, 3 stable), between questions (5-15s), login (300s timeout) | Human-like timing |
| `retry` | max_attempts: 3, backoff_base_s: 2.0 | Exponential backoff |
| `input` | file_path, question_column | Input file location |
| `output` | dir, screenshots_subdir, excel_filename_prefix, screenshot dimensions, row_height_pt, screenshot_retry_attempts (default 2) | Output formatting |

All config sections map to frozen dataclasses in `utils/config_loader.py`.
