from dotenv import load_dotenv
from crewai import Agent, Task, Crew
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage
from typing import List
from litellm import completion
import os

# ✅ Load environment variables
load_dotenv()

# ✅ Get values from .env
model = os.getenv("OPENAI_MODEL_NAME")            # e.g. qwen/qwen-2.5-7b-instruct
api_key = os.getenv("OPENAI_API_KEY")             # OpenRouter API Key
api_base = os.getenv("OPENAI_API_BASE")           # https://openrouter.ai/api/v1
provider = os.getenv("LITELLM_PROVIDER")          # openrouter

# ✅ Custom LangChain-compatible LiteLLM wrapper
class ChatLiteLLM(BaseChatModel):
    def __init__(self, model, api_key, api_base, provider):
        super().__init__()
        self.__dict__["model_name"] = model
        self.__dict__["api_key"] = api_key
        self.__dict__["api_base"] = api_base
        self.__dict__["provider"] = provider

    @property
    def _llm_type(self) -> str:
        return "chat-lite-llm"

    def _generate(self, messages: List[HumanMessage], stop=None):
        lite_messages = [{"role": "user", "content": m.content} for m in messages]

        response = completion(
            model=self.__dict__["model_name"],
            messages=lite_messages,
            api_key=self.__dict__["api_key"],
            api_base=self.__dict__["api_base"],
            lite_llm_provider=self.__dict__["provider"],
        )

        content = response["choices"][0]["message"]["content"]
        return self._create_chat_result(content)

    def _create_chat_result(self, content: str):
        return self._generate_chat_result([AIMessage(content=content)])

# ✅ Create the LLM object
llm = ChatLiteLLM(
    model=model,
    api_key=api_key,
    api_base=api_base,
    provider=provider
)

# ✅ Define the crew
def create_crew(freelancer_profile: str):
    # Agent 1
    analyzer = Agent(
        role="Profile Analyzer",
        goal="Find weaknesses and missing elements in a freelancer profile.",
        backstory="An expert in analyzing Upwork and Fiverr gigs.",
        llm=llm
    )

    # Agent 2
    researcher = Agent(
        role="Niche Researcher",
        goal="Suggest trending and profitable niches for freelancers.",
        backstory="Tracks freelance markets and high-demand skills constantly.",
        llm=llm
    )

    # Agent 3
    writer = Agent(
        role="Gig Writer",
        goal="Write compelling gig titles and descriptions for freelancing platforms.",
        backstory="Crafts optimized gigs that increase conversions and profile views.",
        llm=llm
    )

    # Tasks
    task1 = Task(
        description=f"Analyze this freelancer profile and point out issues:\n\n{freelancer_profile}",
        expected_output="List of weaknesses or missing elements.",
        agent=analyzer,
    )

    task2 = Task(
        description="Based on the issues found above, suggest 3 trending gig niches relevant to the freelancer's background.",
        expected_output="Three high-demand niche suggestions with reasoning.",
        agent=researcher,
    )

    task3 = Task(
        description="Using the profile analysis and niche suggestions, write an optimized Fiverr gig title and description.",
        expected_output="1 gig title and 1 compelling description.",
        agent=writer,
    )

    return Crew(
        agents=[analyzer, researcher, writer],
        tasks=[task1, task2, task3],
        verbose=True,
    )
