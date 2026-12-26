
from pipeline import build_research_context

# Sample scraped sources
scraped_sources = [
    {
        "title": "CRISPR Advances",
        "url": "https://example.com/crispr",
        "content": "CRISPR technology has advanced significantly.",
        "status": "success",
        "error": None
    },
    {
        "title": "Failed Source",
        "url": "https://example.com/failed",
        "content": "",
        "status": "failed",
        "error": "Access denied."
    },
    {
        "title": "Prime Editing",
        "url": "https://example.com/prime-editing",
        "content": "Prime editing enables precise genetic modifications.",
        "status": "success",
        "error": None
    }
]

research_context = build_research_context(scraped_sources)

print(research_context)