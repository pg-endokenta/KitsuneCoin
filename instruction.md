# Codex 実装指示（MVP・モノリス / Django + DRF + HTMX）

> 目的: ここに書かれた手順・仕様に従って、**最小のWebプロトタイプ**を自動生成する。ユーザー登録（UUID+パスワード）、コイン発行（整数）、発行者アカウント（ISSUER）、ミント→配布（送金）、残高/履歴の閲覧まで。

---

## 0. 技術スタックと原則

* **サーバ**: Django 5 + Django REST Framework（DRF）
* **DB**: PostgreSQL（ローカルはSQLiteでも可。ただし型はBIGINT前提で定義）
* **テンプレート/UI**: Django Template + HTMX（JS最小）
* **認証**: サーバセッション（Cookie, HttpOnly, SameSite=Lax）、ログインIDは **UUID + パスワード**
* **パスワードハッシュ**: **Argon2id** 固定
* **ID**: すべての主キーは **UUID**（`uuid4`）
* **トークン量**: **整数のみ**（小数不可）
* **発行者**: コインごとに **ISSUER アカウント**を自動生成。ミント先は必ずISSUER。
* **権限管理**: `account_members` による **メンバー制**（1人運営=メンバー1人）。MVPではUI/APIでメンバー管理は**実装しない**が、テーブルは作っておく。

---

## 1. リポジトリ構成（生成指示）

```
repo/
  manage.py
  pyproject.toml   # or requirements.txt（どちらでも）
  Dockerfile
  docker-compose.yml
  README.md
  app/
    core/            # settings, utils, middlewares
    accounts/        # users, accounts, account_members, 認可デコレータ
    coins/           # coins（ISSUER自動生成ロジック）
    ledger/          # wallet_balances, transactions, サービス層
    api/             # DRF ViewSet/Serializer（薄い）
    web/             # HTMXテンプレ + View
    templates/
      web/
        base.html
        auth_register.html
        auth_login.html
        home.html
        coin_create.html
        mint.html
        transfer.html
        wallet.html
    static/
  tests/
```

---

## 2. 設定（core/settings.py）

* **UUID主キー**: 既定のAutoFieldを `BigAutoField` ではなく **UUID**を明示。各モデルで `id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)` を使う。
* **Argon2id**:

  ```python
  PASSWORD_HASHERS = [
      'django.contrib.auth.hashers.Argon2PasswordHasher',
  ]
  ```
* **セッション/Cookie**:

  ```python
  SESSION_COOKIE_HTTPONLY = True
  SESSION_COOKIE_SAMESITE = 'Lax'
  CSRF_COOKIE_HTTPONLY = True
  ```
* **INSTALLED\_APPS**: `django.contrib.auth`, `django.contrib.sessions`, `rest_framework`, `app.accounts`, `app.coins`, `app.ledger`, `app.api`, `app.web`

---

## 3. データモデル（Django Models）

### 3.1 users（独自ユーザ）

* `id: UUID, primary_key`
* `password_hash: Text`（Django標準Userを使わず、最小の独自ユーザで良い。パスワードは`set_password`相当のハッシュ化ユーティリティでArgon2idに保存）
* `is_active: bool`
* `created_at: datetime`

### 3.2 accounts（USER/ISSUER）

* `id: UUID`
* `kind: 'USER' | 'ISSUER'`
* `created_at`
* **備考**: 所有は `account_members` で表現するため、`user_id` は持たない。

### 3.3 account\_members

* `id: UUID`
* `account_id -> accounts.id`
* `user_id -> users.id`
* `role: 'owner' | 'manager' | 'operator' | 'viewer'`
* `created_at`
* `UNIQUE(account_id, user_id)`

### 3.4 coins

* `id: UUID`
* `issuer_account_id -> accounts.id`（`kind='ISSUER'`）※ユニーク（1コイン=1発行者）
* `name: Text`
* `ticker: Text UNIQUE`（英大文字3〜8を推奨）
* `decimals: SmallInt = 0`（固定）
* `supply_cap: BigInt NULL`
* `created_at`

### 3.5 wallet\_balances

* `id: UUID`
* `account_id -> accounts.id`
* `coin_id -> coins.id`
* `balance: BigInt default 0`
* `updated_at`
* `UNIQUE(account_id, coin_id)`

### 3.6 transactions

* `id: UUID`
* `coin_id -> coins.id`
* `from_account -> accounts.id NULL`（MINT時はNULL可）
* `to_account -> accounts.id`
* `kind: 'MINT' | 'TRANSFER'`
* `amount: BigInt (>0)`
* `memo: Text NULL`
* `created_at`

**不変条件（サービス層で保証）**

* `MINT` は `to_account == coins.issuer_account_id` のみ。
* `TRANSFER` は `from_account != to_account`。
* `supply_cap` を超える `MINT` は不可。

---

## 4. 認証/登録フロー

### 4.1 登録

* 「ユーザーを作成」ボタンでサーバが **UUIDを生成**→ 画面に表示（コピー可）
* ユーザーは **パスワード**を入力 → 登録
* 登録時に **USERアカウント**を作成し、`account_members(owner)` に自身を登録

### 4.2 ログイン

* フォーム: `uuid, password`
* 成功時はサーバセッションをセット（Cookie）

---

## 5. サービス層（`ledger/services.py` など）

* `create_coin(owner_user_id, name, ticker, supply_cap) -> coin_id`

  * `accounts(kind='ISSUER')` を作成
  * `account_members(account=ISSUER, user=owner, role='owner')` を登録
  * `coins(issuer_account_id=ISSUER.id, ...)` を作成
* `mint(coin_id, actor_user_id, amount)`

  * 認可: `actor_user_id` が `issuer_account_id` の **owner | manager** メンバー
  * `supply_cap` 超過チェック
  * `wallet_balances` の `(issuer_account_id, coin_id)` を **行ロック**（`SELECT ... FOR UPDATE`）
  * `MINT` 取引を記録
* `transfer(coin_id, actor_user_id, from_account, to_account, amount, memo=None)`

  * 認可: `actor_user_id` が `from_account` のメンバーで `role in {owner, manager, operator}`
  * `from_account != to_account` チェック
  * 両方の `wallet_balances` を **同一トランザクション**で行ロック→更新
  * `TRANSFER` 取引を記録

> すべての公開APIからは**このサービス層**を呼ぶこと。モデルにロジックを分散させない（Fat Models禁止）。

---

## 6. API（DRF）

* `POST /api/auth/register` → サーバがUUID生成、パスワード受理、ユーザー作成、USERアカウント作成、メンバー登録

  * Req: `{ "password": "..." }`
  * Res: `201 { "uuid": "..." }`
* `POST /api/auth/login`（uuid, password）
* `GET /api/accounts`（自分がメンバーのアカウント一覧）
* `POST /api/coins`（コイン作成）

  * Req: `{ name, ticker, supply_cap }`
  * Res: `{ coin: {...}, issuer_account: {...} }`
* `POST /api/coins/:id/mint`（ミント）

  * Req: `{ amount }`（整数）
* `POST /api/transfer`

  * Req: `{ coin_id, from_account, to_account, amount, memo? }`
* `GET /api/wallet?account_id=...`（残高一覧）
* `GET /api/transactions?account_id=...&limit=50`（履歴）

※ メンバー管理のAPIは **今は実装しない**（将来用）。

---

## 7. 画面（HTMX）

1. **ユーザー作成**（uuid表示 → パスワード入力 → 作成）
2. **ログイン**（uuid + password）
3. **ホーム/ウォレット**（アカウントセレクター、残高、最近の履歴）
4. **コイン作成**（フォーム）
5. **ミント**（ISSUERアカウント選択時のみ表示）
6. **送金**（from=選択中アカウント → to=UUID入力, amount, memo）

* ヘッダーに **現在のアカウント**を強調表示（誤操作防止）。

---

## 8. バリデーション

* `amount > 0`、`from != to`、`ticker` は英大文字（3〜8）
* 認可は `account_members` に基づく

---

## 9. テスト（pytest）

* 登録→ログイン→USER作成の一連
* コイン作成で ISSUER 生成、`owner` 付与
* `mint` が ISSUER 残高に加算されること
* `transfer` が行ロックで整合性を保つこと（同額同時送信の競合テスト）

---

## 10. 生成後にCodexが行うべきこと

* マイグレーション作成・適用
* 管理画面は不要（MVP）
* `README.md` にセットアップ手順とコマンド例を記載：

  ```bash
  uv venv && uv pip install -r requirements.txt  # or pip/poetry
  python manage.py migrate
  python manage.py runserver
  ```
* サンプルシナリオ用の **管理コマンド**：

  * `python manage.py demo_seed` → ユーザー作成、コイン作成、ミント、送金を一括実行し、画面で確認できる状態にする。

---

## 11. コーディング規約

* 型: `from __future__ import annotations`、可能な範囲で type hints を付与
* Lint: ruff、整形: black（ruff-format）
* サービス層は**副作用を明示**、可能ならトランザクション境界を関数単位で

---

## 12. 受け入れ条件（Doneの定義）

* UUID+パスワードで登録/ログインできる
* コイン作成で ISSUER アカウントが作られる
* ミントは ISSUER 残高に加算され、`TRANSFER` で一般ユーザーへ配布できる
* ウォレット画面に残高/直近履歴が表示される
* すべて**整数**で処理される
* 競合送金テストで整合性が保たれる

---

以上の要件・API・データモデル・手順に従って、コードとテンプレートを自動生成してください。
