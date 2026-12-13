
import os
from dotenv import load_dotenv

load_dotenv()

PROJECT_NAME = "AgentMesh"
PROJECT_VERSION = "1.0.0"

API_V1_PREFIX = "/api/v1"

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./agentmesh.db"
)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-3-flash-preview"
)

ADMIN_API_KEY = os.getenv("ADMIN_API_KEY", "")
