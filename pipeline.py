import json

from agents import (
    build_search_agent,
    build_reader_agent,
    writer_chain,
    critic_chain,
    revision_chain,
)


def _content_to_text(content):
    """Convert an agent message's content into plain text."""
    if isinstance(content, str):
        return content

    if isinstance(content, list):
        text_parts = []
        for block in content:
            if isinstance(block, dict) and block.get("type") == "text":
                text_parts.append(block.get("text", ""))
            elif isinstance(block, str):
                text_parts.append(block)
        return "\n".join(text_parts)

    return str(content)


def build_research_context(scraped_sources: list[dict]) -> str:
    """Combine successfully scraped sources while preserving attribution."""
    research_context = []

    for source in scraped_sources:
        if source["status"] != "success":
            continue

        source_number = len(research_context) + 1
        formatted_source = (
            f"[SOURCE {source_number}]\n"
            f"Title: {source['title']}\n"
            f"URL: {source['url']}\n\n"
            f"Content:\n{source['content']}"
        )
        research_context.append(formatted_source)

    if not research_context:
        return "No successfully scraped research sources available."

    return ("\n\n" + "=" * 80 + "\n\n").join(research_context)


def run_research_pipeline(topic: str, progress_callback=None) -> dict:
    """Run the research pipeline and optionally report stage progress.

    progress_callback receives (stage_index, percentage, message).
    stage_index is zero-based and represents the stage that just completed.
    """
    if not topic.strip():
        raise ValueError("Research topic cannot be empty.")

    def notify(stage_index, percentage, message):
        if progress_callback is not None:
            progress_callback(stage_index, percentage, message)

    state = {"topic": topic}

    # STEP 1: SEARCH AGENT
    print("\n" + "=" * 60)
    print("STEP 1 - Search Agent is working...")
    print("=" * 60)

    search_agent = build_search_agent()
    search_result = search_agent.invoke({
        "messages": [("user", f"Find recent, reliable and detailed information about: {topic}")]
    })

    tool_message = next(
        (message for message in reversed(search_result["messages"])
         if getattr(message, "type", None) == "tool"),
        None,
    )
    if tool_message is None:
        raise RuntimeError("Search Agent did not successfully invoke Tavily.")

    search_data = json.loads(_content_to_text(tool_message.content))
    if search_data.get("status") != "success":
        raise RuntimeError("Tavily search failed.")

    search_results = search_data.get("results", [])
    if not search_results:
        raise RuntimeError("No search results were found.")

    print("\n========== RAW SEARCH RESULTS ==========")
    for i, source in enumerate(search_results, start=1):
        print(f"\nSource {i}")
        print("Title:", source["title"])
        print("URL:", source["url"])
        print("Snippet:", source["snippet"])

    state["search_results"] = search_results
    print(f"Search completed. Results retrieved: {len(search_results)}")
    notify(0, 25, "Search Agent completed — sources discovered")

    # STEP 2: READER AGENT — SOURCE SELECTION AND SCRAPING
    print("\n" + "=" * 60)
    print("STEP 2 - Reader Agent is researching sources...")
    print("=" * 60)

    reader_agent = build_reader_agent()
    reader_result = reader_agent.invoke({
        "messages": [("user", f"Research topic: {topic}\n\nSearch results:\n{json.dumps(search_results, indent=2)}")]
    })

    original_sources = {source["url"]: source for source in search_results}
    scraped_sources = []
    attempted_urls = set()

    for message in reader_result["messages"]:
        if getattr(message, "type", None) != "tool" or message.name != "scrape_url":
            continue

        tool_data = json.loads(_content_to_text(message.content))
        url = tool_data["url"]
        if url not in original_sources:
            print(f"Warning: Unknown source URL: {url}")
            continue
        if url in attempted_urls:
            continue

        attempted_urls.add(url)
        original_source = original_sources[url]

        if tool_data["status"] == "success":
            scraped_sources.append({
                "title": original_source["title"],
                "url": url,
                "content": tool_data["content"],
                "status": "success",
                "error": None,
            })
        else:
            scraped_sources.append({
                "title": original_source["title"],
                "url": url,
                "content": "",
                "status": "failed",
                "error": tool_data.get("error", "Unknown extraction error"),
            })

    state["scraped_sources"] = scraped_sources
    state["selected_sources"] = [original_sources[url] for url in attempted_urls]

    successful = sum(source["status"] == "success" for source in scraped_sources)
    failed = sum(source["status"] == "failed" for source in scraped_sources)
    print("\nReader Agent summary:")
    print(f"Sources attempted: {len(scraped_sources)}")
    print(f"Successfully scraped: {successful}")
    print(f"Failed: {failed}")

    if successful == 0:
        raise RuntimeError("Reader Agent could not successfully scrape any sources.")

    notify(1, 50, f"Reader Agent completed — {successful} sources extracted")

    # BUILD RESEARCH CONTEXT (internal preparation between Reader and Writer)
    print("\n" + "=" * 60)
    print("STEP 3 - Building research context...")
    print("=" * 60)
    research_context = build_research_context(scraped_sources)
    state["research_context"] = research_context
    print("Research context successfully prepared.")

    # STEP 3: WRITER CHAIN
    print("\n" + "=" * 60)
    print("STEP 4 - Writer Chain is drafting the report...")
    print("=" * 60)
    state["report"] = writer_chain.invoke({
        "topic": topic,
        "research": research_context,
    })
    print("\nFinal Report:\n", state["report"])
    notify(2, 75, "Writer Chain completed — report generated")

    # STEP 4: CRITIC CHAIN
    print("\n" + "=" * 60)
    print("STEP 5 - Critic Chain is reviewing the report...")
    print("=" * 60)
    state["feedback"] = critic_chain.invoke({
        "research": research_context,
        "report": state["report"],
    })
    print("\nCritic Evaluation:\n", state["feedback"])
    notify(3, 100, "Critic Chain completed — review finished")

    return state


if __name__ == "__main__":
    topic = input("\nEnter a research topic: ")
    run_research_pipeline(topic)



def revise_research_report(
    state: dict,
    human_feedback: str,
    progress_callback=None,
    max_revisions: int = 2,
) -> dict:
    """Revise an existing report using human feedback, then run the Critic again.

    This function deliberately reuses the original research context.
    It does not rerun the Search Agent, Reader Agent, or web scraping.
    """
    if not isinstance(state, dict):
        raise TypeError("Research state must be a dictionary.")

    required_keys = ("topic", "research_context", "report")
    missing_keys = [key for key in required_keys if not state.get(key)]
    if missing_keys:
        raise ValueError(
            "Cannot revise the report because the research state is missing: "
            + ", ".join(missing_keys)
        )

    if not isinstance(human_feedback, str) or not human_feedback.strip():
        raise ValueError("Human feedback cannot be empty.")

    updated_state = state.copy()
    revision_count = updated_state.get("revision_count", 0)

    if revision_count >= max_revisions:
        raise ValueError(
            f"Maximum revision limit reached ({max_revisions}). "
            "Run the research again to start a new task."
        )

    if progress_callback is not None:
        progress_callback(0, 25, "Applying your feedback to the existing report")

    previous_report = updated_state["report"]
    previous_critic_feedback = updated_state.get("feedback", "")

    revised_report = revision_chain.invoke({
        "topic": updated_state["topic"],
        "research": updated_state["research_context"],
        "report": previous_report,
        "human_feedback": human_feedback.strip(),
    })

    if not revised_report or not revised_report.strip():
        raise RuntimeError("The revision chain returned an empty report.")

    if progress_callback is not None:
        progress_callback(0, 65, "Revised report generated — running Critic review")

    revised_critic_feedback = critic_chain.invoke({
        "research": updated_state["research_context"],
        "report": revised_report,
    })

    if not revised_critic_feedback or not revised_critic_feedback.strip():
        raise RuntimeError("The Critic Chain returned an empty evaluation.")

    history = list(updated_state.get("revision_history", []))
    new_revision_number = revision_count + 1

    history.append({
        "revision_number": new_revision_number,
        "human_feedback": human_feedback.strip(),
        "report": previous_report,
        "critic_feedback": previous_critic_feedback,
    })

    updated_state["report"] = revised_report
    updated_state["feedback"] = revised_critic_feedback
    updated_state["revision_count"] = new_revision_number
    updated_state["revision_history"] = history

    if progress_callback is not None:
        progress_callback(1, 100, "Revision and Critic review completed")

    return updated_state
