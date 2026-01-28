# CLAUDE.md — Noodle Star Bot

## Quick start

```bash
# Run the bot (requires DISCORD_BOT_TOKEN env var)
set DISCORD_BOT_TOKEN=your-token-here   # Windows
export DISCORD_BOT_TOKEN=your-token-here # Linux/Mac
python main.py

# Run the console tester (no Discord token needed)
python tools/console_test.py

# Docker
docker build -t noodle_bot .
docker run -d --name noodle_bot -e DISCORD_BOT_TOKEN='...' -v /$PWD/:/bot noodle_bot
```

## Project map

| Path | Purpose |
|------|---------|
| `main.py` | Entry point — reads `DISCORD_BOT_TOKEN` from env, creates and runs bot |
| `bot.py` | `NoodleStarBot` class — intents, cog loading, migration runner |
| `config.py` | All magic numbers, item definitions, `SHOP_ITEMS`, `get_item_by_alias()` |
| `cogs/` | Discord command handlers (one file per feature) |
| `services/` | Business logic layer (one file per feature, no Discord imports) |
| `database/repository.py` | `UserRepository` — all SQL operations against `noodle_stars` table |
| `database/models.py` | `User` and `Inventory` dataclasses |
| `database/migrations/versions/` | Numbered migration files (`v001_`, `v002_`, …) auto-discovered on startup |
| `utils/checks.py` | `is_moderator()` permission check |
| `utils/formatters.py` | `format_time_remaining()`, `format_stars_balance()` |
| `tools/console_test.py` | Offline console tester with mock Discord objects |
| `tools/db_backup.py` | Standalone SQLite backup utility (not imported by bot) |

## Architecture

```
User command
  → Cog (cogs/*.py)        # parses args, formats embeds, sends messages
    → Service (services/*.py)  # game logic, state machines, returns dataclass results
      → Repository (database/repository.py)  # reads/writes SQLite
```

- **Cogs** handle Discord I/O only. They call service methods and format responses.
- **Services** contain all business logic. They return typed dataclass results (`success`, `message`, etc.). They never import `discord`.
- **Repository** is a single `UserRepository` class. All DB access goes through it.
- **Config** holds every tunable number. Services import constants from `config.py`.

### Adding a new feature

1. Create `services/<feature>.py` — dataclasses + service class with `UserRepository` injection.
2. Create `cogs/<feature>.py` — cog class with `async def setup(bot)` at bottom.
3. Add the cog to `bot.py` `cog_list` and both `__init__.py` barrel files.
4. Add commands to `tools/console_test.py`.
5. If new DB columns are needed, add a migration in `database/migrations/versions/`.

### Patterns to follow

- Services use `@dataclass` for all result types with `success: bool` + `message: str`.
- Async callbacks for deferred notifications (see `FishingService.set_bite_callback`, `TradeService.set_trade_callback`).
- Async tasks via `asyncio.create_task()` for timers/state machines, cleaned up on cancel.
- Items resolved by alias via `config.get_item_by_alias()` — supports multi-word names.
- `UserRepository` auto-creates users on first access via `get_user(user_id, username)`.

## Secrets and environment

- **`DISCORD_BOT_TOKEN`** — required env var. Never commit it.
- `.gitignore` covers `*.db`, `__pycache__/`, `*.pyc`. No `.env` file is used; the token is passed directly as an env var or via Docker `-e`.
- The SQLite database (`noodle_stars.db`) is created at the project root at runtime and is gitignored.

## Common tasks

```bash
# Smoke-test all imports (catches syntax errors and missing deps)
python -c "from services import *; from cogs import *; print('OK')"

# Syntax-check a specific file
python -c "import py_compile; py_compile.compile('services/trading.py', doraise=True)"

# Console test (interactive, tests all commands without Discord)
python tools/console_test.py

# Back up the database
python tools/db_backup.py --tier daily
python tools/db_backup.py --tier hourly
python tools/db_backup.py --tier 15m
```

## Testing

No formal test framework (pytest/unittest) is configured. Validation is done via:

1. **Console tester** — `python tools/console_test.py` exercises all services with mock Discord objects. Use `switch user2` to test multi-user flows (duels, trades).
2. **Import check** — `python -c "from services import *; from cogs import *"` catches import/syntax errors.
3. **Inline integration tests** — for complex logic, write a short `python -c "..."` script that creates services, calls methods, and asserts results.

## Database migrations

- Migrations live in `database/migrations/versions/` as `v<NNN>_<description>.py`.
- Each file exports `DESCRIPTION`, `upgrade(cursor)`, and `downgrade(cursor)`.
- `MigrationManager` auto-discovers and runs pending migrations on bot startup.
- To add a migration: create the next numbered file (e.g. `v004_...py`) following existing examples.
- See `v002_example_future_migration.py.example` for a template.

## Code style

- No linter or formatter is configured. Code follows PEP 8 naturally.
- Use `@dataclass` for data structures, `Enum` for state machines.
- Docstrings on public classes and methods (Google style with `Args:` / `Returns:` sections).
- Type hints on function signatures.
- Section separators: `# ===...===` for major sections, `# ---...---` for subsections within a class.

## Workflow / PR etiquette

- **Default branch:** `main`
- **Branch naming:** PascalCase feature names (e.g. `FishBankingFixTradeAdded`, `MultiBackups2`).
- **Commits:** Short imperative descriptions. No conventional-commits prefix required.
- **Merge strategy:** Feature branches merged to `main` via GitHub PRs.
- **Remote:** `origin` → `https://github.com/Rhen150/noodle-star-bot.git`

## Things to watch out for

- **`config.py` is the source of truth** for all balance/economy numbers. Don't hardcode values in services.
- **`update_user_inventory` uses string column names** (line in repository.py) — make sure the column name matches a real DB column or it will silently fail.
- **Fishing and trading use in-memory sessions** (`_sessions` dicts on the service). These are lost on bot restart. This is intentional — no persistence needed for active sessions.
- **The Dockerfile CMD runs `bot.py` directly**, not `main.py`. The Docker image won't work correctly unless updated. If deploying via Docker, change the CMD to `python3 main.py` or ensure `DISCORD_BOT_TOKEN` is set.
- **`bot_original.py`** is the pre-refactor monolithic bot kept for reference. Don't modify it.
- **Gambling minimum bet** is 10% of total value (wallet + bank), enforced in `services/gambling.py` for both `gamble()` and `coinflip()`.
- **Trade triple-validation**: offers are checked at proposal, at accept, and again at execution (after the 10s countdown). Don't remove any of these checks.
