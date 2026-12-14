# Jira Assistant

A team chatbot for working with Jira in natural language.

**Current version:** Sign in with Atlassian and a chat screen. Replies are mocked; nothing is read from or written to Jira yet.

- `frontend/`: Next.js (React, TypeScript). Proxies `/api/*` to the backend.
- `backend/`: FastAPI. OAuth, sessions (SQLite) and LangChain orchestration (`app/agent.py`).

## 1. Create the Atlassian OAuth app

1. Open <https://developer.atlassian.com/console/myapps/> and create an **OAuth 2.0 integration**.
2. Under **Permissions**, add the **User identity API** (`read:me`) and the **Jira API** (`read:jira-work`, `read:jira-user`).
3. Under **Authorization**, set the callback URL to `http://localhost:3000/api/auth/callback`.
4. From **Settings**, copy the client ID and secret into `backend/.env`.
5. So that teammates can sign in, enable sharing under **Distribution**. Until then only you can.

## 2. Configure the backend

Requires Python 3.13 and Node.js 20.9 or later. From the project root:

```sh
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
cp -n backend/.env.example backend/.env   # then fill it in
```

## 3. Run

```sh
# terminal 1
cd backend && ../.venv/bin/uvicorn app.main:app --reload --port 8000

# terminal 2
cd frontend && npm install && npm run dev
```

Open <http://localhost:3000>. If the backend runs elsewhere, set `BACKEND_URL` for the frontend.

## Test

```sh
cd backend && ../.venv/bin/python -m pytest
cd frontend && npm run lint && npm run build
```

## Adding a model later

Set `LLM_MODEL=provider:model` in `backend/.env`, install that provider's LangChain package (for example `langchain-anthropic` or `langchain-openai`) and set its API key. Provider SDKs read the key from the process environment, not from `backend/.env`, so export it before starting the backend.

## Not done yet

Jira tools, confirmation before changes, access token refresh, a picker for accounts with several Jira sites (the first is used), saved chat history and deployment setup.
