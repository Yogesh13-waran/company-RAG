import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY"),
)
resp = client.chat.completions.create(
    model="openrouter/free",
    extra_body={
        "models": [
            "google/gemma-4-31b-it:free",
            "google/gemma-4-26b-a4b-it:free",
            "nvidia/nemotron-3.5-lightning:free"
        ]
    },
    messages=[{"role": "user", "content": "Say 'OpenRouter ready!'"}],
)
print(resp.choices[0].message.content)