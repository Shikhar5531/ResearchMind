
import json

from tools import web_search, scrape_url


# STEP 1: Get a real URL using Tavily
query = "Recent advances in CRISPR gene editing"

print("\n========== WEB SEARCH ==========")

search_response = web_search.invoke({"query": query})
search_data = json.loads(search_response)

if search_data["status"] != "success":
    raise RuntimeError("Web search failed.")

if not search_data["results"]:
    raise RuntimeError("No search results found.")

url = search_data["results"][0]["url"]

print("Testing URL:", url)


# STEP 2: Invoke the scraper tool
print("\n========== SCRAPER TEST ==========")

scraper_response = scrape_url.invoke({"url": url})

scraper_data = json.loads(scraper_response)


# STEP 3: Display results
print("\n========== SCRAPING RESULT ==========")

print("Status:", scraper_data["status"])
print("URL:", scraper_data["url"])

if scraper_data["status"] == "success":

    print("Extracted characters:", len(scraper_data["content"]))
    print("Content preview:")
    print(scraper_data["content"][:500])

else:

    print("Error:", scraper_data["error"])


# STEP 4: Validate output structure
assert scraper_data["url"] == url
assert scraper_data["status"] in ["success", "failed"]
assert "content" in scraper_data
assert "error" in scraper_data

if scraper_data["status"] == "success":
    assert scraper_data["content"].strip()

print("\n========== TEST COMPLETED ==========")