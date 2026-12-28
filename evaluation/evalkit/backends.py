"""Answer model behind production's generate_content() call. The prompt string is passed on unchanged; only the provider differs.
EVA_ANSWER_BACKEND = gemini (default) | openrouter | groq. Each backend is a separate configuration_id and is never pooled with another."""
import json, os, time, types
import httpx
from .paths import ROOT
MODELS = {"gemini": "gemini-2.5-flash-lite", "openrouter": "nvidia/nemotron-3.5-super-vl:free", "groq": "openai/gpt-oss-120b"}
NAME = os.environ.get("EVA_ANSWER_BACKEND", "gemini")
CONFIG_ID = {"gemini": "eva-alt-gptoss120b-flashlite-v1", "openrouter": "eva-alt-gptoss120b-nemotron-qwenscene-v1", "groq": "eva-alt-gptoss120b-only-qwenscene-v1"}[NAME]
SEARCH = {"gemini": "Google Search grounding", "openrouter": "OpenRouter web plugin", "groq": "Groq browser_search"}[NAME]
SCENE_MODEL = "gemini-3-flash-preview" if NAME == "gemini" else "qwen/qwen3.8-27b"      # deployed model allows 20 free requests a day
SLOTS = ["GROQ_API_KEY"]+[f"GROQ_API_KEY{i}" for i in range(1, 10)]      # those present in .env are used
STATE = ROOT/"sandbox"/"groq_slots.json"
ANSWER_SLOT = None
class QuotaError(Exception): pass
def exhausted():
    try: s = json.loads(STATE.read_text())
    except FileNotFoundError: return {}
    return {k: v for k, v in s.items() if v > time.time()}
def mark(slot, hours=12):
    s = exhausted(); s[slot] = time.time()+hours*3600; STATE.parent.mkdir(exist_ok=True); STATE.write_text(json.dumps(s))
COUNT = ROOT/"sandbox"/"groq_counter"
def next_slot(for_answer=False):
    """Round-robin over the keys that still have quota. The answer call takes the key after the turn's own key, without advancing,
    so answers alternate between keys. The slot name, never the key, is stored in each row."""
    live = [k for k in SLOTS if os.environ.get(k) and k not in exhausted()]
    if not live: return None
    n = int(COUNT.read_text()) if COUNT.exists() else 0
    if for_answer: return live[(n+1) % len(live)]
    COUNT.write_text(str(n+1)); return live[(n+1) % len(live)]
_meta = lambda text, model, usage, src, q: types.SimpleNamespace(text=text, model_version=model, _sources=src, _queries=q, candidates=[None],
    usage_metadata=types.SimpleNamespace(prompt_token_count=usage.get("prompt_tokens"), candidates_token_count=usage.get("completion_tokens"), thoughts_token_count=None))
def answer(contents, groq_client, search=True):
    if NAME == "openrouter" and os.environ.get("EVA_ALLOW_PAID") != "1": raise RuntimeError("OpenRouter web search is billed (about $0.007 a question); set EVA_ALLOW_PAID=1 to use it")
    msg = [{"role": "user", "content": contents}]
    if NAME == "groq":
        k = {"tools": [{"type": "browser_search"}]} if search else {}
        # One searched answer can use a key's whole 8000 tokens a minute, so this call gets its own key. Same model and request.
        from groq import Groq
        slot = next_slot(True); global ANSWER_SLOT; ANSWER_SLOT = slot
        if slot is None: raise QuotaError("429 no Groq key left")
        r = Groq(api_key=os.environ[slot], max_retries=0).chat.completions.create(model=MODELS["groq"], messages=msg, **k); m = r.choices[0].message
        t = [x for x in (getattr(m, "executed_tools", None) or [])]
        return _meta(m.content, r.model, {"prompt_tokens": r.usage.prompt_tokens, "completion_tokens": r.usage.completion_tokens}, [str(getattr(x, "arguments", ""))[:200] for x in t if "open" in str(x.type)], [str(getattr(x, "arguments", ""))[:200] for x in t if "search" in str(x.type)])
    b = {"model": MODELS["openrouter"], "messages": msg, **({"plugins": [{"id": "web", "max_results": 3}]} if search else {})}
    r = httpx.post("https://openrouter.ai/api/v1/chat/completions", json=b, headers={"Authorization": "Bearer "+os.environ["OPENROUTER_API_KEY"]}, timeout=120)
    d = r.json()
    if r.status_code != 200 or "error" in d: raise (QuotaError if r.status_code in (402, 429) else RuntimeError)(f"{r.status_code} {json.dumps(d.get('error', d))[:900]}")
    m = d["choices"][0]["message"]; s = [{"title": a["url_citation"].get("title"), "uri": a["url_citation"]["url"]} for a in (m.get("annotations") or []) if a.get("url_citation")]
    return _meta(m.get("content"), d.get("model"), d.get("usage", {}), s, [])
def scene(contents, groq_client):
    """Production's scene prompt and image bytes, unchanged, sent to Groq's vision model."""
    import base64
    parts = []
    for c in contents:
        if isinstance(c, str): parts.append({"type": "text", "text": c}); continue
        d = getattr(c, "inline_data", None)
        if d is None: raise TypeError(f"unexpected scene content {type(c)}")
        parts.append({"type": "image_url", "image_url": {"url": f"data:{d.mime_type};base64,"+base64.b64encode(d.data).decode()}})
    r = groq_client.chat.completions.create(model=SCENE_MODEL, messages=[{"role": "user", "content": parts}])
    return _meta(r.choices[0].message.content, r.model, {"prompt_tokens": r.usage.prompt_tokens, "completion_tokens": r.usage.completion_tokens}, [], [])
