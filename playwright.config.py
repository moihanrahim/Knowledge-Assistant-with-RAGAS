import os

BASE_URL = os.environ.get(
    "KNOWLEDGE_ASSISTANT_BASE_URL",
    "https://main-knowledge-assistant.newpage.workers.dev",
)

def pytest_configure(config):
    config.option.browser = ["chromium"]
