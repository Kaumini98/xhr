# XHR - web HR assistant

XHR is an HR assistant that workers use in a web browser. The web app (React) talks to
a REST API (FastAPI), which uses PostgreSQL and Valkey.

Valkey is the open-source version of Redis. It works the same way, so some names still say
`redis`: the Docker service, `REDIS_URL`, `REDIS_HOST_PORT` and the `/health` answer.

**Today (Phase 1, in review):** you can register, set a PIN, log in and chat. XHR
remembers the last 10 turns for 30 minutes. There are no HR answers yet.

This project is company confidential. Use synthetic (made-up) data only.

## What you need

- **Windows:** WSL2 with Ubuntu, and Docker Desktop with WSL integration turned on.
  Run every command below inside the Ubuntu terminal, not PowerShell.
- **Linux:** Docker Engine with the Compose plugin.

Install these too (inside Ubuntu on Windows):

| Tool | Version | Check it |
| --- | --- | --- |
| git and make | any recent | `git --version`, `make --version` |
| [uv](https://docs.astral.sh/uv/) (it installs Python 3.12 for you) | any recent | `uv --version` |
| [Node.js](https://nodejs.org/) | 22.12 or newer | `node --version` |
| Docker Compose | v2 | `docker compose version` |

## Set up from a clean machine

```bash
git clone https://github.com/Kaumini98/xhr.git
cd xhr
cp .env.example .env    # your own settings; git ignores this file
make install            # Python and web packages, and the pre-commit hook
make up                 # builds and starts everything, waits until healthy
```

The repository is private, so git asks you to sign in to GitHub when you clone.

**Port 5432 already in use?** This happens when PostgreSQL is also installed on your
computer (for example on Windows). Use 5433 instead. Change two lines in `.env`, then
run `make up` again:

1. Set `POSTGRES_HOST_PORT` to `5433`.
2. In `DATABASE_URL` and `OWNER_DATABASE_URL`, change `localhost:5432` to `localhost:5433`.

## Open it

| What | Address |
| --- | --- |
| Web app | <http://localhost:5173> |
| API docs (try requests in the browser) | <http://localhost:8000/docs> |
| Health of the API, PostgreSQL and Valkey | <http://localhost:8000/health> |

The chat needs a login: first add the fake employees and register (see the next section). Then
type `hello`. Without an `LLM_API_KEY` in `.env`, XHR repeats your message. With a key, the real
model answers. It follows XHR's rules (`app/prompts/`), but it can still make mistakes. Type `help` to see what
XHR can do, or `reset` to make it forget the conversation.

`make down` stops everything and keeps the database data.

## Database tables and fake data

```bash
make up         # starts everything; also creates or updates the tables
make seed       # adds 50 fake employees; safe to run twice
make generate   # 2,000 fake employees with 6 months of HR data; replaces time, leave and pay data
```

`make generate` makes data that fits today: payslips for the last 6 full months, attendance up to
yesterday and a roster for the next 2 weeks. Run it again on the day of a demo. For the same data every
time, choose the day: `make generate AS_OF=2026-12-17`.

`make migrate` updates the tables without restarting the API.

To try registration, open the web page, press **Register** and use `EMP0001` with the phone
number `0000000001` (up to `EMP0050` with `0000000050`). Then choose a PIN and log in.

Admin commands, while the stack is running:

```bash
make unlock ID=EMP0001       # unlock an account after 3 wrong PINs
make reset-pin ID=EMP0001    # remove a forgotten PIN; the worker then sets a new one
```

To read the audit log (who did what with an account, and when):

```bash
docker compose exec postgres psql -U xhr -d xhr -c "SELECT * FROM audit_log ORDER BY id"
```

Rows can be added but never changed or removed
([decision 0008](docs/decisions/0008-audit-log.md)).

## Check your code

```bash
make lint           # style, formatting and types (Python and web)
make e2e-install    # once only: downloads the browser used by the browser test
make up             # P0-I1 and P0-E1 need the running stack
make seed           # P0-E1 logs in as fake employee EMP0050
make test           # all tests: web, Python and browser
```

- Without `make up`, tests P0-I1 and P0-E1 are **skipped**, not failed. CI does not
  allow skipped tests, so run `make up` first.
- The database and login tests start their own temporary PostgreSQL and Valkey, so Docker must be running.
- If the test browser does not start because Linux libraries are missing, run
  `cd web && npx playwright install --with-deps chromium`.
- `make format` fixes most style problems. `make help` lists every command.

All test IDs are listed in [tests/README.md](tests/README.md).

## Environment variables

They live in `.env`. Example values are in [.env.example](.env.example). Never commit `.env`.

| Name | What it is for |
| --- | --- |
| `APP_ENV` | Which environment this is: local, test or production |
| `LOG_LEVEL` | How much the API logs |
| `POSTGRES_USER` | Database user name |
| `POSTGRES_PASSWORD` | Database password (secret) |
| `POSTGRES_DB` | Database name |
| `APP_DB_PASSWORD` | Password of `xhr_app`, the database role of the API (secret; letters and digits only) |
| `API_HOST_PORT` | API port on your computer |
| `POSTGRES_HOST_PORT` | PostgreSQL port on your computer |
| `REDIS_HOST_PORT` | Valkey port on your computer |
| `WEB_HOST_PORT` | Web app port on your computer |
| `DATABASE_URL` | Database address for the API outside Docker, as `xhr_app` (secret: holds the password) |
| `OWNER_DATABASE_URL` | Database address for `make migrate`, `make seed` and `make generate`, as the owner (secret) |
| `REDIS_URL` | Valkey address when the API runs outside Docker |
| `HEALTH_TIMEOUT_SECONDS` | How long `/health` waits for each service |
| `WEB_ORIGIN` | The only web address allowed to call the API (CORS) |
| `VITE_API_URL` | The API address used by the browser |
| `MAX_REQUEST_BYTES` | Largest request the API accepts |
| `CHAT_LIMIT_PER_MINUTE` | Chat messages a minute for one worker |
| `IP_LIMIT_PER_MINUTE` | Requests a minute from one IP address to each of lookup, register, PIN and login |
| `LLM_PROVIDER`, `LLM_BASE_URL`, `LLM_MODEL` | Which language model to use and where it is |
| `LLM_API_KEY` | Key for the language model (secret) |
| `LLM_TIMEOUT_SECONDS`, `LLM_MAX_RETRIES` | How long to wait, and how many extra tries |
| `LLM_PRICE_INPUT_USD`, `LLM_PRICE_CACHED_INPUT_USD`, `LLM_PRICE_OUTPUT_USD` | Price in USD per 1 million tokens |
| `LLM_USD_TO_LKR` | LKR for one USD; while empty, the cost is logged as unknown |

### Moving an older `.env`

Since T2.6 the API has its own database role. In a `.env` from before that:

1. Rename `DATABASE_URL` to `OWNER_DATABASE_URL`. Keep its value.
2. Add `APP_DB_PASSWORD=` with a new password (letters and digits only).
3. Add a new `DATABASE_URL=`: the same address, but with the user `xhr_app` and the new password.

Then run `make up`. Your data stays. To change the password later, change it in both places and run
`make up` again.

Some values must match each other:

- `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` and `POSTGRES_HOST_PORT` with `OWNER_DATABASE_URL`
- `APP_DB_PASSWORD`, `POSTGRES_DB` and `POSTGRES_HOST_PORT` with `DATABASE_URL`
- `REDIS_HOST_PORT` with `REDIS_URL`
- `WEB_HOST_PORT` with `WEB_ORIGIN`
- `API_HOST_PORT` with `VITE_API_URL`

The tests do not read `WEB_HOST_PORT` from `.env`. If you change it, run
`WEB_HOST_PORT=<port> make test`.

## Where things are

| Folder | What is inside |
| --- | --- |
| `app/` | The API (Python) |
| `web/` | The web app (React + TypeScript) |
| `tests/` | Python tests; web tests are in `web/src/` and `web/e2e/` |
| `migrations/` | Database changes, numbered in order (Alembic) |
| `tools/` | Helper scripts, such as the CI test report and the fake employees |
| `docs/reference/` | Plan, phases, templates and the web change plan |
| `docs/decisions/` | Why we chose things |
| `docs/handoff/` | Phase handoff documents and session notes |
| `docs/templates/` | Empty forms for notes, decisions and reports |
| `reports/` | Phase test reports |

`docs/reference/web-change-plan.md` wins where it differs from `Plan.pdf` or `Phases.pdf`.
