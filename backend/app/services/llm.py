"""可单独测试的 OpenAI 兼容接口，供后续接入 HelloAgents 时对照。"""
import httpx

from app import config


def configured() -> bool:
    return bool(config.LLM_MODEL and config.LLM_API_KEY and config.LLM_BASE_URL)


def complete(messages: list[dict]) -> str:
    if not all((config.LLM_BASE_URL, config.LLM_API_KEY, config.LLM_MODEL)):
        raise RuntimeError("请先填写 backend/.env 中的 LLM_BASE_URL、LLM_API_KEY 和 LLM_MODEL")
    response = httpx.post(
        f"{config.LLM_BASE_URL}/chat/completions",
        headers={"Authorization": f"Bearer {config.LLM_API_KEY}"},
        json={"model": config.LLM_MODEL, "messages": messages},
        timeout=45,
    )
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"]


def chat(prompt: str) -> str:
    return complete([{"role": "user", "content": prompt}])


if __name__ == "__main__":
    print(chat("请只回复 OK"))
