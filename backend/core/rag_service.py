import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# Pre-built vector store containing the official passport guidance document.
# Run create_vector_store.py once to rebuild it if needed.
VECTOR_STORE_ID = "vs_698d9c6c81bc8191afc6d18e69b6b833"


def query_rag(question: str) -> str:
    """Return a GPT-4o answer grounded in the passport knowledge base."""
    response = _client.responses.create(
        model="gpt-4o",
        input=[
            {
                "role": "system",
                "content": (
                    "You are a helpful assistant for Nepali government passport services. "
                    "Answer ONLY using the retrieved content from file_search. "
                    "If the information is not in the knowledge base, say so clearly."
                ),
            },
            {"role": "user", "content": question},
        ],
        tools=[{"type": "file_search", "vector_store_ids": [VECTOR_STORE_ID]}],
    )
    return response.output_text
