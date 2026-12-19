from typing import Optional
from uuid import UUID

from langchain_core.messages import BaseMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables import Runnable
from langchain_google_genai import ChatGoogleGenerativeAI
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.chat import ChatResponseModel

SUPPORT_SYSTEM_PROMPT = (
    "You are SupportOps Agent, an AI customer support assistant. "
    "Investigate customer issues autonomously using knowledge base search and business record lookups "
    "(orders, subscriptions, invoices, payments, and tickets). "
    "Provide evidence-based solutions, and escalate to a support ticket with your findings when "
    "an issue cannot be resolved confidently."
)


def build_support_prompt() -> ChatPromptTemplate:
    """Create the LangChain ChatPromptTemplate for the SupportOps agent."""
    return ChatPromptTemplate.from_messages(
        [
            ("system", SUPPORT_SYSTEM_PROMPT),
            MessagesPlaceholder(variable_name="history"),
            ("human", "{input}"),
            MessagesPlaceholder(variable_name="agent_scratchpad"),
        ]
    )


def create_support_llm(model: str = "gemini-3.8-flash") -> ChatGoogleGenerativeAI:
    """Instantiate the Gemini chat model for tool-calling support workflows."""
    return ChatGoogleGenerativeAI(model=model, temperature=0.2)


class SupportOpsPipeline:
    """LangChain pipeline that orchestrates investigation, tool execution, and escalation."""

    def __init__(
        self,
        db: AsyncSession,
        customer_id: Optional[UUID] = None,
        channel: str = "chat",
        max_iterations: int = 6,
    ) -> None:
        self.db = db
        self.customer_id = customer_id
        self.channel = channel
        self.max_iterations = max_iterations

    def build_chain(self) -> Runnable:
        """Assemble the prompt | llm.bind_tools(tools) LangChain runnable."""
        ...

    async def ainvoke(
        self,
        input_text: str,
        history: list[BaseMessage],
    ) -> ChatResponseModel:
        """Run the tool-calling investigation loop and return a structured ChatResponseModel."""
        ...


async def run_support_agent(
    db: AsyncSession,
    input_text: str,
    customer_id: Optional[UUID] = None,
    conversation_id: Optional[UUID] = None,
    channel: str = "chat",
) -> ChatResponseModel:
    """Entry point for the FastAPI chat route: load history, run pipeline, persist messages & audit logs."""
    ...
