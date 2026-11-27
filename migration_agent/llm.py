"""Thin wrapper around Ollama so the rest of the code never touches the SDK directly."""
import re

import ollama


def chat(model: str, messages: list, temperature: float = 0.1) -> str:
    response = ollama.chat(
        model=model,
        messages=messages,
        options={"temperature": temperature},
    )
    return response["message"]["content"]


def extract_code(reply: str) -> str:
    """Pull the longest fenced code block out of the model reply.

    Small models sometimes add chatter around the code, or forget the fence entirely.
    """
    blocks = re.findall(r"```(?:python|py)?\s*\n(.*?)```", reply, re.DOTALL)
    code = max(blocks, key=len) if blocks else reply
    return code.strip() + "\n"
