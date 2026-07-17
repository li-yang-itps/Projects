"""OpenAI 兼容的通用客户端。智谱 / DeepSeek / 硅基流动等均可直接使用。"""
import json
import re
import time

from openai import OpenAI

from .config import ModelConfig

_clients: dict[str, OpenAI] = {}


def _client(cfg: ModelConfig) -> OpenAI:
    key = f"{cfg.base_url}|{cfg.api_key[:8]}"
    if key not in _clients:
        _clients[key] = OpenAI(base_url=cfg.base_url, api_key=cfg.api_key)
    return _clients[key]


def chat(cfg: ModelConfig, messages: list[dict], temperature: float = 0.8,
         max_tokens: int = 800, retries: int = 2) -> str:
    """普通对话调用，失败自动重试。"""
    last_err = None
    for attempt in range(retries + 1):
        try:
            resp = _client(cfg).chat.completions.create(
                model=cfg.model, messages=messages,
                temperature=temperature, max_tokens=max_tokens,
            )
            return (resp.choices[0].message.content or "").strip()
        except Exception as e:  # noqa: BLE001
            last_err = e
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"LLM 调用失败（{cfg.model}）: {last_err}")


def chat_json(cfg: ModelConfig, messages: list[dict], temperature: float = 0.3,
              max_tokens: int = 800) -> dict:
    """要求模型输出 JSON，并做容错解析（剥离 markdown 围栏、截取花括号段）。"""
    text = chat(cfg, messages, temperature=temperature, max_tokens=max_tokens)
    return parse_json_loose(text)


def parse_json_loose(text: str) -> dict:
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.MULTILINE).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", text, flags=re.DOTALL)
        if m:
            try:
                return json.loads(m.group(0))
            except json.JSONDecodeError:
                pass
    return {}
