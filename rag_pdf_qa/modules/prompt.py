"""
modules/prompt.py
Builds the system prompt and message list sent to the LLM,
grounding answers in the retrieved PDF context.
"""
SYSTEM_TEMPLATE = (
    "You are a helpful assistant answering questions about a specific PDF "
    "document. Only use the provided CONTEXT to answer. If the answer isn't "
    "in the context, say you couldn't find it in the document.\n\n"
    "CONTEXT:\n{context}"
)


def build_system_prompt(context_chunks: list[str]) -> str:
    context_text = (
        "\n\n---\n\n".join(context_chunks) if context_chunks else "(no relevant context found)"
    )
    return SYSTEM_TEMPLATE.format(context=context_text)


def build_messages(history: list[dict], question: str) -> list[dict]:
    """history: list of {"role": "user"|"assistant", "content": str}"""
    return history + [{"role": "user", "content": question}]
