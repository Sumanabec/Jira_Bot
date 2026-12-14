from collections.abc import AsyncIterator
from typing import Literal

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from langchain_core.messages import AIMessage, HumanMessage
from pydantic import BaseModel, Field, field_validator

from .agent import build_chain
from .auth import check_origin, current_user

router = APIRouter(
    prefix="/api", dependencies=[Depends(check_origin), Depends(current_user)]
)


class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=8000)


class ChatRequest(BaseModel):
    messages: list[Message] = Field(min_length=1, max_length=50)

    @field_validator("messages")
    @classmethod
    def ends_with_user(cls, messages: list[Message]) -> list[Message]:
        if messages[-1].role != "user":
            raise ValueError("last message must be from the user")
        return messages


@router.post("/chat")
def chat(body: ChatRequest) -> StreamingResponse:
    types = {"user": HumanMessage, "assistant": AIMessage}
    messages = [types[m.role](content=m.content) for m in body.messages]
    chain = build_chain(messages)

    async def stream() -> AsyncIterator[str]:
        async for chunk in chain.astream({"messages": messages}):
            if chunk.text:
                yield str(chunk.text)

    return StreamingResponse(stream(), media_type="text/plain; charset=utf-8")
