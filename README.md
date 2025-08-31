KitsuneCoin (MVP)
=================

Minimal Django 5 + DRF + HTMX prototype implementing UUID+password auth, coin issuance with ISSUER account, minting, transfer, and wallet/transactions.

Quickstart (uv)
---------------

- Python 3.10+
- Install uv: https://docs.astral.sh/uv/getting-started/installation/

```
uv sync                 # create venv and install deps from pyproject
uv run python manage.py makemigrations
uv run python manage.py migrate
uv run python manage.py runserver
```

Open http://127.0.0.1:8000

Alternative (pip)
-----------------

```
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python manage.py makemigrations
python manage.py migrate
python manage.py runserver
```

Demo data
---------

```
uv run python manage.py demo_seed
```

Outputs a demo UUID and password you can use to login, creates a coin, mints supply, and performs a transfer.

API endpoints
-------------

- POST `/api/auth/register` { password } -> 201 { uuid }
- POST `/api/auth/login` { uuid, password }
- GET `/api/accounts`
- POST `/api/coins` { name, ticker }
- POST `/api/coins/:id/mint` { amount }
- POST `/api/transfer` { coin_id, from_account, to_account, amount, memo? }
- GET `/api/wallet?account_id=...`
- GET `/api/transactions?account_id=...&limit=50`

Notes
-----

- All primary keys are UUID.
- Argon2id is enabled via Django's `Argon2PasswordHasher`.
- Integers only for token amounts (no decimals).
- Authorization is based on `account_members` roles.
- Supply cap is not set by issuers in the API/UI; it is reserved for admin configuration.
  - By default, newly created coins have a supply cap of 1,000,000.

Testing
-------

With dev dependencies:

```
uv sync --dev
uv run python -m pytest -q
```

Internationalization (i18n)
---------------------------

This project uses Django's gettext-based i18n. To extract or compile messages, install GNU gettext tools so `msguniq`, `msgfmt`, etc. are available.

- Ubuntu/Debian: `sudo apt-get install gettext`
- macOS (Homebrew): `brew install gettext && brew link --force gettext` (or add to PATH)
- Fedora: `sudo dnf install gettext`
- Alpine: `apk add gettext`
- Windows: use MSYS2 (`pacman -S mingw-w64-x86_64-gettext`) or install gettext via Chocolatey.

Then:

```
make i18n-extract   # updates .po files (e.g., app/locale/ja/LC_MESSAGES/django.po)
make i18n-compile   # compiles .mo files
```

Alternatively, run inside Docker (gettext preinstalled in the image):

```
docker compose up --build -d
make i18n-extract-docker
make i18n-compile-docker
```
