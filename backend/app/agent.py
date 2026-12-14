"""LangChain orchestration. Jira tools will be bound to the model here."""

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables import Runnable

from .config import get_settings

SYSTEM_PROMPT = (
    "You are an assistant that helps a team work with Jira. "
    "You cannot read or change Jira yet, so never claim that you have, "
    "and do not invent issues or project data."
)

prompt = ChatPromptTemplate.from_messages(
    [("system", SYSTEM_PROMPT), MessagesPlaceholder("messages")]
)


def get_chat_model(messages: list[BaseMessage]) -> BaseChatModel:
    model_name = get_settings().llm_model
    if model_name:
        from langchain.chat_models import init_chat_model

        return init_chat_model(model_name)

    reply = (
        "Mock reply: no AI model or Jira connection is wired up yet. "
        f"You asked: “{messages[-1].content}”"
    )
    return GenericFakeChatModel(messages=iter([AIMessage(content=reply)]))


def build_chain(messages: list[BaseMessage]) -> Runnable:
    return prompt | get_chat_model(messages)
