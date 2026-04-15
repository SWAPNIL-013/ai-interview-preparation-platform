# """
# Unified LLM service.  Supports Gemini, OpenAI and Ollama.
# All calls are made through llm_call(prompt, system="") -> str.
# """
# import sys, os
# sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

# import json
# from typing import Optional
# from config.config import (
#     LLM_PROVIDER,
#     GEMINI_API_KEY, GEMINI_MODEL,
#     OPENAI_API_KEY, OPENAI_MODEL,
#     OLLAMA_BASE_URL, OLLAMA_MODEL,
# )


# # ── Gemini ─────────────────────────────────────────────────────────────────────
# def _gemini_call(prompt: str, system: str = "") -> str:
#     import google.generativeai as genai
#     genai.configure(api_key=GEMINI_API_KEY)
#     model = genai.GenerativeModel(
#         model_name=GEMINI_MODEL,
#         system_instruction=system if system else None,
#     )
#     response = model.generate_content(prompt)
#     return response.text


# # ── OpenAI ─────────────────────────────────────────────────────────────────────
# def _openai_call(prompt: str, system: str = "") -> str:
#     from openai import OpenAI
#     client = OpenAI(api_key=OPENAI_API_KEY)
#     messages = []
#     if system:
#         messages.append({"role": "system", "content": system})
#     messages.append({"role": "user", "content": prompt})
#     response = client.chat.completions.create(
#         model=OPENAI_MODEL,
#         messages=messages,
#     )
#     return response.choices[0].message.content


# # ── Ollama ─────────────────────────────────────────────────────────────────────
# def _ollama_call(prompt: str, system: str = "") -> str:
#     import requests
#     payload = {
#         "model": OLLAMA_MODEL,
#         "prompt": prompt,
#         "stream": False,
#     }
#     if system:
#         payload["system"] = system
#     resp = requests.post(f"{OLLAMA_BASE_URL}/api/generate", json=payload, timeout=120)
#     resp.raise_for_status()
#     return resp.json()["response"]


# # ── Public API ─────────────────────────────────────────────────────────────────
# def llm_call(prompt: str, system: str = "") -> str:
#     """Route to the configured LLM provider."""
#     provider = LLM_PROVIDER.lower()
#     if provider == "gemini":
#         return _gemini_call(prompt, system)
#     elif provider == "openai":
#         return _openai_call(prompt, system)
#     elif provider == "ollama":
#         return _ollama_call(prompt, system)
#     else:
#         raise ValueError(f"Unknown LLM_PROVIDER: {LLM_PROVIDER}")


# def llm_json(prompt: str, system: str = "") -> dict:
#     """
#     Call the LLM and parse the response as JSON.
#     Strips markdown fences and recovers common noisy wrappers.
#     """
#     raw = llm_call(prompt, system)
#     cleaned = raw.strip()

#     if cleaned.startswith("```"):
#         lines = cleaned.split("\n")
#         if len(lines) >= 3 and lines[0].startswith("```") and lines[-1].strip() == "```":
#             cleaned = "\n".join(lines[1:-1])
#         else:
#             cleaned = "\n".join(lines[1:])

#     # Remove markdown-style json fences from inline responses
#     if cleaned.startswith("json\n"):
#         cleaned = cleaned[5:].strip()

#     # Try raw parse first
#     try:
#         return json.loads(cleaned)
#     except json.JSONDecodeError:
#         pass

#     # Fallback: find the first balanced top-level JSON object
#     start = cleaned.find("{")
#     end = cleaned.rfind("}") + 1
#     if start != -1 and end > start:
#         candidate = cleaned[start:end]
#         try:
#             return json.loads(candidate)
#         except json.JSONDecodeError:
#             pass

#     # Final fallback: strip trailing and leading junk from braces
#     brace_open = cleaned.find("{")
#     brace_close = cleaned.rfind("}")
#     if brace_open != -1 and brace_close != -1 and brace_close > brace_open:
#         candidate = cleaned[brace_open:brace_close + 1]
#         return json.loads(candidate)

#     raise ValueError(f"Unable to parse JSON from LLM output: {raw}")


# def llm_chat(messages: list[dict], system: str = "") -> str:
#     """
#     Multi-turn chat.  messages = [{"role": "user"|"assistant", "content": "..."}]
#     """
#     provider = LLM_PROVIDER.lower()
#     if provider == "gemini":
#         import google.generativeai as genai
#         genai.configure(api_key=GEMINI_API_KEY)
#         model = genai.GenerativeModel(
#             model_name=GEMINI_MODEL,
#             system_instruction=system if system else None,
#         )
#         history = []
#         for m in messages[:-1]:
#             history.append({
#                 "role": "user" if m["role"] == "user" else "model",
#                 "parts": [m["content"]],
#             })
#         chat = model.start_chat(history=history)
#         resp = chat.send_message(messages[-1]["content"])
#         return resp.text

#     elif provider == "openai":
#         from openai import OpenAI
#         client = OpenAI(api_key=OPENAI_API_KEY)
#         msgs = []
#         if system:
#             msgs.append({"role": "system", "content": system})
#         msgs.extend(messages)
#         response = client.chat.completions.create(model=OPENAI_MODEL, messages=msgs)
#         return response.choices[0].message.content

#     elif provider == "ollama":
#         import requests
#         full_prompt = ""
#         if system:
#             full_prompt += f"System: {system}\n\n"
#         for m in messages:
#             role = "User" if m["role"] == "user" else "Assistant"
#             full_prompt += f"{role}: {m['content']}\n"
#         full_prompt += "Assistant:"
#         payload = {"model": OLLAMA_MODEL, "prompt": full_prompt, "stream": False}
#         resp = requests.post(f"{OLLAMA_BASE_URL}/api/generate", json=payload, timeout=120)
#         resp.raise_for_status()
#         return resp.json()["response"]

#     else:
#         raise ValueError(f"Unknown LLM_PROVIDER: {LLM_PROVIDER}")
"""
Unified LLM service. Supports Gemini, OpenAI and Ollama.
All calls are made through llm_call(prompt, system="") -> str.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import json
import re
from config.config import (
    LLM_PROVIDER,
    GEMINI_API_KEY, GEMINI_MODEL,
    OPENAI_API_KEY, OPENAI_MODEL,
    OLLAMA_BASE_URL, OLLAMA_MODEL,
)


# ── Gemini ─────────────────────────────────────────────────────────
def _gemini_call(prompt: str, system: str = "") -> str:
    import google.generativeai as genai
    genai.configure(api_key=GEMINI_API_KEY)
    model = genai.GenerativeModel(
        model_name=GEMINI_MODEL,
        system_instruction=system if system else None,
    )
    response = model.generate_content(prompt)
    return response.text or ""


# ── OpenAI ─────────────────────────────────────────────────────────
def _openai_call(prompt: str, system: str = "") -> str:
    from openai import OpenAI
    client = OpenAI(api_key=OPENAI_API_KEY)

    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    response = client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=messages,
    )
    return response.choices[0].message.content or ""


# ── Ollama ─────────────────────────────────────────────────────────
def _ollama_call(prompt: str, system: str = "") -> str:
    import requests

    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
    }
    if system:
        payload["system"] = system

    resp = requests.post(
        f"{OLLAMA_BASE_URL}/api/generate",
        json=payload,
        timeout=120
    )
    resp.raise_for_status()
    return resp.json().get("response", "")


# ── Public API ─────────────────────────────────────────────────────
def llm_call(prompt: str, system: str = "") -> str:
    provider = LLM_PROVIDER.lower()

    if provider == "gemini":
        return _gemini_call(prompt, system)
    elif provider == "openai":
        return _openai_call(prompt, system)
    elif provider == "ollama":
        return _ollama_call(prompt, system)
    else:
        raise ValueError(f"Unknown LLM_PROVIDER: {LLM_PROVIDER}")


# ── JSON Cleaning Helpers ──────────────────────────────────────────

def _clean_json(text: str) -> str:
    """
    Fix common LLM JSON issues:
    - trailing commas
    - weird line breaks
    """
    # Remove trailing commas before } or ]
    text = re.sub(r",\s*([}\]])", r"\1", text)

    # Remove invalid control chars
    text = re.sub(r"[\x00-\x1F]+", "", text)

    return text.strip()


def _extract_json_block(text: str) -> str | None:
    """
    Extract JSON from messy LLM output
    """
    start = text.find("{")
    end = text.rfind("}")

    if start != -1 and end != -1 and end > start:
        return text[start:end + 1]

    return None


# ── Main JSON Function ─────────────────────────────────────────────
def llm_json(prompt: str, system: str = "") -> dict:
    raw = llm_call(prompt, system)
    cleaned = raw.strip()

    # Remove markdown fences
    if cleaned.startswith("```"):
        lines = cleaned.split("\n")
        if len(lines) >= 3:
            cleaned = "\n".join(lines[1:-1])
        else:
            cleaned = "\n".join(lines[1:])

    if cleaned.startswith("json"):
        cleaned = cleaned.replace("json", "", 1).strip()

    # First attempt
    try:
        return json.loads(_clean_json(cleaned))
    except json.JSONDecodeError:
        pass

    # Extract JSON block
    candidate = _extract_json_block(cleaned)
    if candidate:
        try:
            return json.loads(_clean_json(candidate))
        except json.JSONDecodeError:
            pass

    # Final failure (log raw for debugging)
    print("❌ LLM RAW OUTPUT:")
    print(raw[:1000])

    raise ValueError("Unable to parse JSON from LLM output")


# ── Chat API ───────────────────────────────────────────────────────
def llm_chat(messages: list[dict], system: str = "") -> str:
    provider = LLM_PROVIDER.lower()

    if provider == "gemini":
        import google.generativeai as genai
        genai.configure(api_key=GEMINI_API_KEY)

        model = genai.GenerativeModel(
            model_name=GEMINI_MODEL,
            system_instruction=system if system else None,
        )

        history = []
        for m in messages[:-1]:
            history.append({
                "role": "user" if m["role"] == "user" else "model",
                "parts": [m["content"]],
            })

        chat = model.start_chat(history=history)
        resp = chat.send_message(messages[-1]["content"])
        return resp.text or ""

    elif provider == "openai":
        from openai import OpenAI
        client = OpenAI(api_key=OPENAI_API_KEY)

        msgs = []
        if system:
            msgs.append({"role": "system", "content": system})
        msgs.extend(messages)

        response = client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=msgs
        )
        return response.choices[0].message.content or ""

    elif provider == "ollama":
        import requests

        full_prompt = ""
        if system:
            full_prompt += f"System: {system}\n\n"

        for m in messages:
            role = "User" if m["role"] == "user" else "Assistant"
            full_prompt += f"{role}: {m['content']}\n"

        full_prompt += "Assistant:"

        payload = {
            "model": OLLAMA_MODEL,
            "prompt": full_prompt,
            "stream": False
        }

        resp = requests.post(
            f"{OLLAMA_BASE_URL}/api/generate",
            json=payload,
            timeout=120
        )
        resp.raise_for_status()

        return resp.json().get("response", "")

    else:
        raise ValueError(f"Unknown LLM_PROVIDER: {LLM_PROVIDER}")