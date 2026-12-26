
import json

from tools import web_search
from agents import build_reader_agent


query = "Recent advances in CRISPR gene editing"


# STEP 1: Search
search_response = web_search.invoke({
    "query": query
})

search_data = json.loads(search_response)

if search_data["status"] != "success":
    raise RuntimeError("Search failed.")


# STEP 2: Invoke the tool-using Reader Agent
reader_agent = build_reader_agent()

reader_result = reader_agent.invoke({
    "messages": [
        (
            "user",
            f"Research topic: {query}\n\n"
            f"Search results:\n"
            f"{json.dumps(search_data['results'], indent=2)}"
        )
    ]
})


# STEP 3: Extract final response
content = reader_result["messages"][-1].content

if isinstance(content, list):
    content = "\n".join(
        block["text"] if isinstance(block, dict)
        and block.get("type") == "text"
        else str(block)
        for block in content
    )


# STEP 4: Parse JSON
reader_data = json.loads(content)

scraped_sources = reader_data["scraped_sources"]
failed_sources = reader_data["failed_sources"]
summary = reader_data["summary"]


# STEP 5: Display results
print("\n========== READER AGENT SUMMARY ==========")

print("Candidates:", summary["total_candidates"])
print("Successful:", summary["successful_extractions"])
print("Failed:", summary["failed_extractions"])

for i, source in enumerate(scraped_sources, start=1):

    print(f"\n--- SUCCESSFUL SOURCE {i} ---")
    print("Title:", source["title"])
    print("URL:", source["url"])
    print("Extracted characters:", len(source["content"]))
    print("Preview:", source["content"][:300])


for i, source in enumerate(failed_sources, start=1):

    print(f"\n--- FAILED SOURCE {i} ---")
    print("Title:", source["title"])
    print("URL:", source["url"])
    print("Error:", source["error"])


# STEP 6: Verify source provenance
original_urls = {
    source["url"] for source in search_data["results"]
}

for source in scraped_sources + failed_sources:
    assert source["url"] in original_urls, (
        f"Reader returned an unknown URL: {source['url']}"
    )

print("\nAll source URLs verified against Tavily results.")