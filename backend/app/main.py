from contextlib import asynccontextmanager

from fastapi import FastAPI

from . import auth, chat
from .db import init_db


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="Jira chatbot API", lifespan=lifespan)
app.include_router(auth.router)
app.include_router(chat.router)
