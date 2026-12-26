
import json

from tools import web_search
from agents import build_reader_agent


# STEP 1: Search
query = "Recent advances in CRISPR gene editing"

print("\n========== STEP 1: WEB SEARCH ==========")

search_response = web_search.invoke({"query": query})
search_data = json.loads(search_response)

if search_data["status"] != "success":
    raise RuntimeError("Search failed.")

search_results = search_data["results"]

print("Search results obtained:", len(search_results))


# STEP 2: Invoke Reader Agent
print("\n========== STEP 2: READER AGENT ==========")

reader_agent = build_reader_agent()

reader_result = reader_agent.invoke({
    "messages": [
        (
            "user",
            f"Research topic: {query}\n\n"
            f"Search results:\n"
            f"{json.dumps(search_results, indent=2)}"
        )
    ]
})


# STEP 3: Collect scraper tool responses
print("\n========== STEP 3: SCRAPING RESULTS ==========")

source_metadata = {
    source["url"]: source
    for source in search_results
}

scraped_sources = []
failed_sources = []

for message in reader_result["messages"]:

    if getattr(message, "type", None) != "tool":
        continue

    if message.name != "scrape_url":
        continue

    tool_data = json.loads(message.content)

    url = tool_data["url"]
    metadata = source_metadata.get(url)

    if metadata is None:
        print("Warning: Unknown URL returned:", url)
        continue

    print("\nScraper called:", url)
    print("Status:", tool_data["status"])

    if tool_data["status"] == "success":

        scraped_sources.append({
            "title": metadata["title"],
            "url": url,
            "content": tool_data["content"]
        })

    else:

        failed_sources.append({
            "title": metadata["title"],
            "url": url,
            "error": tool_data["error"]
        })


# STEP 4: Display summary
print("\n========== SCRAPING SUMMARY ==========")

print("Search results:", len(search_results))
print("URLs attempted:", len(scraped_sources) + len(failed_sources))
print("Successful:", len(scraped_sources))
print("Failed:", len(failed_sources))


# STEP 5: Display successful sources
for i, source in enumerate(scraped_sources, start=1):

    print(f"\n--- SUCCESSFUL SOURCE {i} ---")
    print("Title:", source["title"])
    print("URL:", source["url"])
    print("Extracted characters:", len(source["content"]))
    print("Content preview:", source["content"][:300])


# STEP 6: Display failed sources
for i, source in enumerate(failed_sources, start=1):

    print(f"\n--- FAILED SOURCE {i} ---")
    print("Title:", source["title"])
    print("URL:", source["url"])
    print("Error:", source["error"])


# STEP 7: Verify source provenance
original_urls = {
    source["url"] for source in search_results
}

for source in scraped_sources + failed_sources:
    assert source["url"] in original_urls

print("\nAll returned URLs verified against Tavily results.")

print("\n========== TEST COMPLETED ==========")