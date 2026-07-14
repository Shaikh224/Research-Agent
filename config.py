import os
from dotenv import load_dotenv
import logging

load_dotenv(override=True)

COMPOSIO_API_KEY = os.getenv("COMPOSIO_API_KEY")
# Composio identifies the caller/connected account by user_id in the new SDK.
# Must be the user_id that owns the ACTIVE Exa connection.
COMPOSIO_USER_ID = os.getenv("COMPOSIO_USER_ID", "default")

def setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )

setup_logging()
logger = logging.getLogger(__name__)
