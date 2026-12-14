# Jira Assistant

A team chatbot for working with Jira in natural language. Each user signs in with their own Atlassian account.

**Current version:** Sign in with Atlassian and a chat screen. Replies are mocked; nothing is read from or written to Jira yet.

- `frontend/`: Next.js (React, TypeScript). Proxies `/api/*` to the backend.
- `backend/`: FastAPI. OAuth, sessions (SQLite) and LangChain orchestration (`app/agent.py`).

## Setup

Requires Python 3.13 and Node.js 20.9 or later.

### 1. Create the Atlassian OAuth app

1. Open <https://developer.atlassian.com/console/myapps/> and create an **OAuth 2.0 integration**.
2. Under **Permissions**, add these scopes:
   - **User identity API:** `read:me`
   - **Jira API** (classic scopes): `read:jira-work`, `read:jira-user`
3. Under **Authorization**, set the callback URL to `http://localhost:3000/api/auth/callback`.
4. So that teammates can sign in, enable sharing under **Distribution**. Until then only you can.

### 2. Install and configure

From the project root:

```sh
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
cp -n backend/.env.example backend/.env
(cd frontend && npm install)
```

Generate an encryption key:

```sh
.venv/bin/python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Then fill in `backend/.env`. Never commit this file.

| Setting | Value |
|---|---|
| `ATLASSIAN_CLIENT_ID`, `ATLASSIAN_CLIENT_SECRET` | From your Atlassian app, under **Settings** |
| `TOKEN_ENCRYPTION_KEY` | The key generated above. Required; it encrypts stored Atlassian tokens |
| `ALLOWED_CLOUD_IDS` | Jira sites allowed to sign in (see below) |
| `APP_URL` | Address of the frontend. Default `http://localhost:3000` |
| `LLM_MODEL` | Empty for mocked replies (see [Adding a model](#adding-a-model)) |

### 3. Limit sign-in to your team

Set `ALLOWED_CLOUD_IDS` to your Jira site's ID, shown as `cloudId` at `https://YOUR-SITE.atlassian.net/_edge/tenant_info`. Separate several IDs with commas.

**If it is empty, anyone with a Jira site can sign in.** Anyone with access to an allowed site can sign in, including guests.

## Run

From the project root, in two terminals:

```sh
# terminal 1: backend
cd backend && ../.venv/bin/uvicorn app.main:app --reload --port 8000

# terminal 2: frontend
cd frontend && npm run dev
```

Open <http://localhost:3000>. If the backend runs elsewhere, set `BACKEND_URL` for the frontend.

Restart the backend after editing `backend/.env`.

## Troubleshooting

| Message | Fix |
|---|---|
| "Atlassian sign-in is not set up yet" | Add the client ID and secret to `backend/.env`, then restart the backend |
| Atlassian says scopes "have not been added to the app" | Add the scopes from step 1 |
| "Atlassian could not complete the sign-in" | Check the client secret and `TOKEN_ENCRYPTION_KEY` |
| "Your account doesn't have access to this team's Jira site" | Sign in with an account on an allowed site, or check `ALLOWED_CLOUD_IDS` |

## Test

From the project root:

```sh
(cd backend && ../.venv/bin/python -m pytest)
(cd frontend && npm run lint && npm run build)
```

## Adding a model

Set `LLM_MODEL=provider:model` in `backend/.env`, install that provider's LangChain package (for example `langchain-anthropic` or `langchain-openai`) and set its API key. Provider SDKs read the key from the process environment, not from `backend/.env`, so export it before starting the backend.
