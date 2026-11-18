import requests
from bs4 import BeautifulSoup
from readability import Document
import justext
import subprocess
import time

def web_search(query, max_results=2):
    url = f"https://duckduckgo.com/html/?q={query}"
    resp = requests.get(url, timeout=5)

    soup = BeautifulSoup(resp.text, "html.parser")
    links = []

    for a in soup.select(".result__a", limit=max_results):
        href = a.get("href")
        if href:
            links.append(href)

    return links


def needs_web(query: str) -> bool:
    keywords = [
        "latest", "current", "today", "news", "price",
        "release", "update", "version", "who is", "what is"
    ]
    q = query.lower()
    return any(k in q for k in keywords)


def fetch_and_clean(url, max_chars=4000):
    resp = requests.get(url, timeout=5)
    html = resp.text

    doc = Document(html)
    clean_html = doc.summary()

    paragraphs = justext.justext(
        clean_html,
        justext.get_stoplist("English")
    )

    text = "\n".join(
        p.text for p in paragraphs if not p.is_boilerplate
    )

    return text[:max_chars]


def build_prompt(query, sources):
    context = "\n\n".join(
        f"[Source {i+1}]\n{txt}"
        for i, txt in enumerate(sources)
    )

    return f"""
You must answer using ONLY the sources below.
If the answer is not present, say "Not found in sources."

Sources:
{context}

Question: {query}
Answer:
""".strip()


# def stream_ollama(prompt):
#     process = subprocess.Popen(
#         ["ollama", "run", "llama2:7b-chat"],
#         stdin=subprocess.PIPE,
#         stdout=subprocess.PIPE,
#         stderr=subprocess.PIPE,
#         text=True
#     )

#     process.stdin.write(prompt)
#     process.stdin.close()

#     for line in process.stdout:
#         yield line


def stream_ollama(prompt, start_time):
    process = subprocess.Popen(
        ["ollama", "run", "llama2:7b-chat"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )

    process.stdin.write(prompt)
    process.stdin.close()

    first_token = True

    for line in process.stdout:
        if first_token:
            print(f"\n🧠 First token latency: {time.time() - start_time:.3f}s\n")
            first_token = False
        yield line

# def main():
#     total_start = time.time()
#     query = input("Ask: ")

#     sources = []
#     web_start = time.time()
#     # if needs_web(query):
#     #     urls = web_search(query)

#     #     for url in urls:
#     #         try:
#     #             text = fetch_and_clean(url)
#     #             if text.strip():
#     #                 sources.append(text)
#     #         except Exception:
#     #             pass

#     # # 🔑 IMPORTANT fallback
#     # if sources:
#     #     prompt = build_prompt(query, sources)
#     # else:
#     prompt = query

#     print("\n--- Answer ---\n")
#     for token in stream_ollama(prompt):
#         print(token, end="", flush=True)

def main():
    total_start = time.time()

    query = input("Ask: ")
    sources = []

    # 🌐 Web phase
    web_start = time.time()
    if needs_web(query):
        urls = web_search(query)
    else:
        urls = []
    web_time = time.time() - web_start

    # 📄 Fetch phase
    fetch_start = time.time()
    for url in urls:
        try:
            text = fetch_and_clean(url)
            if text.strip():
                sources.append(text)
        except Exception:
            pass
    fetch_time = time.time() - fetch_start

    # 🧠 Prompt
    if sources:
        prompt = build_prompt(query, sources)
    else:
        prompt = query

    print("\n--- Answer ---\n")

    llm_start = time.time()
    for token in stream_ollama(prompt, llm_start):
        print(token, end="", flush=True)

    total_time = time.time() - total_start

    # 📊 Summary
    print("\n\n--- Latency Summary ---")
    print(f"🌐 Web search: {web_time:.3f}s")
    print(f"📄 Fetch+clean: {fetch_time:.3f}s")
    print(f"🧠 LLM total: {time.time() - llm_start:.3f}s")
    print(f"⏱️ Total time: {total_time:.3f}s")

if __name__ == "__main__":
    main()