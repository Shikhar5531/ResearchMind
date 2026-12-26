
import json
from tools import web_search

query = "Recent advances in CRISPR gene editing"

response = web_search.invoke({
    "query": query
})

search_data = json.loads(response)

print("\nSEARCH STATUS:", search_data["status"])
print("\nNUMBER OF RESULTS:", len(search_data["results"]))

for i, result in enumerate(search_data["results"], start=1):
    print(f"\n--- RESULT {i} ---")
    print("Title:", result["title"])
    print("URL:", result["url"])
    print("Snippet:", result["snippet"])