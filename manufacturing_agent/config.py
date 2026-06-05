"""Environment + model configuration.

Loads variables from a local `.env` file so the agents can authenticate with
either Google AI Studio (GOOGLE_API_KEY) or Vertex AI.
"""

import os

from dotenv import load_dotenv

# Load `.env` sitting next to the project root.
load_dotenv()

# The model used by every LLM-backed agent. Kept identical to the source
# notebook so the translation behaves the same way.
MODEL = os.environ.get("ADK_MODEL", "gemini-3.5-flash")

# A single user id for the demo session, mirroring the notebook.
DEFAULT_USER_ID = "procurement_user_001"


def validate_auth() -> None:
    """Fail fast with a friendly message if auth isn't configured."""
    use_vertex = os.environ.get("GOOGLE_GENAI_USE_VERTEXAI", "False").lower() == "true"
    if use_vertex:
        if not os.environ.get("GOOGLE_CLOUD_PROJECT"):
            raise RuntimeError(
                "GOOGLE_GENAI_USE_VERTEXAI=True but GOOGLE_CLOUD_PROJECT is not set. "
                "See .env.example."
            )
    elif not os.environ.get("GOOGLE_API_KEY"):
        raise RuntimeError(
            "No GOOGLE_API_KEY found. Copy .env.example to .env and add your key, "
            "or switch to Vertex AI. See .env.example."
        )
