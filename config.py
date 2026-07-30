import os

from dotenv import load_dotenv
from redis import Redis
from langchain_openrouter import ChatOpenRouter

load_dotenv()

OPEN_ROUTER_API_KEY = os.getenv("OPEN_ROUTER_API_KEY")
REDIS_URL = os.getenv("REDIS_URL")

if not OPEN_ROUTER_API_KEY:
    raise ValueError("OPEN_ROUTER_API_KEY is missing from the .env file.")

if not REDIS_URL:
    raise ValueError("REDIS_URL is missing from the .env file.")

os.environ["OPEN_ROUTER_API_KEY"] = OPEN_ROUTER_API_KEY

redis_client = Redis.from_url(
    REDIS_URL,
    decode_responses=True
)

llm = ChatOpenRouter(
    model="gpt-4o-mini",
    temperature=0,
    openrouter_api_key=os.environ["OPEN_ROUTER_API_KEY"]
)
