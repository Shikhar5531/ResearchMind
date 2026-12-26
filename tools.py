from langchain.tools import tool
import requests
from bs4 import BeautifulSoup
from tavily import TavilyClient
import os
from dotenv import load_dotenv
from rich import print
import json
import trafilatura
from playwright.sync_api import sync_playwright
load_dotenv()

tavily = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))

@tool
def web_search(query: str) -> str:
    """
    Perform a web search using Tavily and return the top 7 results
    with their titles, URLs, and relevant snippets.
    """
    try:
        response = tavily.search(query, max_results=7)
        results = response.get("results", [])

        if not results:
            return json.dumps({
                "status": "success",
                "results": []
            }, indent=2)

        structured_results = []

        for result in results:
            structured_results.append({
                "title": result.get("title", ""),
                "url": result.get("url", ""),
                "snippet": result.get("content", "")[:500]
            })

        return json.dumps({
            "status": "success",
            "results": structured_results
        }, indent=2)

    except Exception as e:
        return json.dumps({
            "status": "error",
            "message": str(e),
            "results": []
        }, indent=2)

def _is_error_page(text: str) -> bool:
    error_indicators = [
        "403 ERROR",
        "404 NOT FOUND",
        "500 INTERNAL SERVER ERROR",
        "502 BAD GATEWAY",
        "503 SERVICE UNAVAILABLE",
        "REQUEST BLOCKED",
        "ACCESS DENIED",
        "ERROR CODE 522",
        "THIS SITE CAN'T BE REACHED",
        "UNABLE TO EXTRACT SUFFICIENT READABLE CONTENT"
    ]

    text_lower = text.lower()

    return any(
        indicator.lower() in text_lower
        for indicator in error_indicators
    )

def _scrape_url_content(url: str) -> str:
    """
    Scrape a webpage and extract its readable text.
    Uses BeautifulSoup first, Trafilatura as fallback,
    and Playwright as the final fallback for dynamic pages.
    """

    MIN_CONTENT_LENGTH = 500
    MAX_CONTENT_LENGTH = 8000

    # ==========================================
    # LEVEL 1: REQUESTS + BEAUTIFULSOUP
    # ==========================================

    try:
        print("\n[1/3] Trying BeautifulSoup...")

        response = requests.get(
            url,
            timeout=15,
            headers={"User-Agent": "Mozilla/5.0"}
        )

        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")

        # Remove irrelevant elements
        for tag in soup([
            "script", "style", "nav", "footer",
            "header", "aside", "noscript"
        ]):
            tag.decompose()

        # Prefer article/main containers when available
        content_container = (
            soup.find("article")
            or soup.find("main")
            or soup.body
            or soup
        )

        bs_text = content_container.get_text(
            separator=" ",
            strip=True
        )

        if (len(bs_text) >= MIN_CONTENT_LENGTH and not _is_error_page(bs_text)):
            print("[SUCCESS] Content extracted using BeautifulSoup.")

            return (
                "Extraction method: BeautifulSoup\n\n"
                + bs_text[:MAX_CONTENT_LENGTH]
            )

        print("[INFO] BeautifulSoup returned insufficient content.")

    except Exception as e:
        print(f"[WARNING] BeautifulSoup failed: {e}")

    # ==========================================
    # LEVEL 2: TRAFILATURA
    # ==========================================

    try:
        print("\n[2/3] Trying Trafilatura...")

        # Reuse the HTML downloaded by requests if available.
        html = (response.text if "response" in locals() and response.ok else None)

        if html is None and "response" not in locals():
            downloaded = trafilatura.fetch_url(url)
            html = downloaded

        if html:
            extracted_text = trafilatura.extract(
                html,
                include_comments=False,
                include_tables=True,
                favor_precision=True
            )

            if (extracted_text and len(extracted_text) >= MIN_CONTENT_LENGTH and not _is_error_page(extracted_text)):
                print("[SUCCESS] Content extracted using Trafilatura.")

                return (
                    "Extraction method: Trafilatura\n\n"
                    + extracted_text[:MAX_CONTENT_LENGTH]
                )

        print("[INFO] Trafilatura returned insufficient content.")

    except Exception as e:
        print(f"[WARNING] Trafilatura failed: {e}")

    # ==========================================
    # LEVEL 3: PLAYWRIGHT
    # ==========================================

    try:
        print("\n[3/3] Trying Playwright...")

        with sync_playwright() as p:

            browser = p.chromium.launch(headless=True)

            page = browser.new_page(
                user_agent="Mozilla/5.0"
            )

            page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=30000
            )

            # Allow dynamically loaded content to appear
            page.wait_for_timeout(3000)

            # Extract rendered webpage text
            article_bodies = page.locator("body.article-body")

            if article_bodies.count() > 0:
                page_text = article_bodies.first.inner_text(timeout=10000)

            else:
            # Fallback for ordinary websites
                page_text = page.locator("body").first.inner_text(
                    timeout=10000
            )

            browser.close()

            if (page_text and len(page_text.strip()) >= MIN_CONTENT_LENGTH and not _is_error_page(page_text)):
                print("[SUCCESS] Content extracted using Playwright.")

                return (
                    "Extraction method: Playwright\n\n"
                    + page_text[:MAX_CONTENT_LENGTH]
                )

        print("[INFO] Playwright returned insufficient content.")

    except Exception as e:
        print(f"[WARNING] Playwright failed: {e}")

    # ==========================================
    # ALL METHODS FAILED
    # ==========================================

    return (
        "Unable to extract sufficient readable content "
        "from this webpage using BeautifulSoup, "
        "Trafilatura, or Playwright."
    )

@tool
def scrape_url(url: str) -> str:
    """
    Scrape a webpage and return its extracted content with
    an explicit success or failure status.

    Uses BeautifulSoup, Trafilatura and Playwright as fallbacks.
    """

    try:
        content = _scrape_url_content(url)

        is_error = _is_error_page(content)

        if is_error or not content.strip():
            return json.dumps({
                "status": "failed",
                "url": url,
                "content": "",
                "error": "Webpage extraction failed or returned an error page."
            }, indent=2)

        return json.dumps({
            "status": "success",
            "url": url,
            "content": content,
            "error": None
        }, indent=2)

    except Exception as e:
        return json.dumps({
            "status": "failed",
            "url": url,
            "content": "",
            "error": str(e)
        }, indent=2)