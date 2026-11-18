import requests
import xml.etree.ElementTree as ET
from urllib.parse import quote
from bs4 import BeautifulSoup


def web_search_general(query, max_results=5):
    url = f"https://www.bing.com/search?q={quote(query)}"
    headers = {"User-Agent": "Mozilla/5.0"}

    html = requests.get(url, headers=headers, timeout=5).text
    soup = BeautifulSoup(html, "html.parser")

    results = []

    for a in soup.select("li.b_algo h2 a", limit=max_results):
        href = a.get("href")
        title = a.text.strip()

        if href:
            results.append({
                "title": title,
                "url": href,
                "published": None   # 👈 NORMALIZED
            })

    return results

def web_search_news(query, max_results=5):
    """
    Uses Google News RSS to fetch latest news URLs
    """
    encoded_q = quote(query)
    url = f"https://news.google.com/rss/search?q={encoded_q}&hl=en-IN&gl=IN&ceid=IN:en"

    resp = requests.get(url, timeout=5)
    resp.raise_for_status()

    root = ET.fromstring(resp.text)

    links = []
    for item in root.findall(".//item")[:max_results]:
        link = item.find("link").text
        title = item.find("title").text
        pub_date = item.find("pubDate").text

        links.append({
            "title": title,
            "url": link,
            "published": pub_date
        })

    return links

if __name__ == "__main__":
    results = web_search_news("")

    for r in results:
        print(r["title"])
        print(r["url"])
        print(r["published"])
        print("----")