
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
GEMINI_EMBEDDING_MODEL = os.getenv(
    "GEMINI_EMBEDDING_MODEL",
    "gemini-embedding-001"
)

SEMANTIC_ROUTING_ENABLED = os.getenv(
    "SEMANTIC_ROUTING_ENABLED",
    "true"
).lower() in ("true", "1", "yes")

SEMANTIC_MATCH_THRESHOLD = 0.80
SEMANTIC_EXCLUSION_THRESHOLD = 0.90

ADMIN_API_KEY = os.getenv("ADMIN_API_KEY", "")
