from langchain.agents import create_agent
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from tools import web_search, scrape_url
from dotenv import load_dotenv

load_dotenv()

llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite")

def build_search_agent():
    return create_agent(
        model=llm,
        tools=[web_search],
        system_prompt=
"""You are an expert scientific web research assistant.

Your task is to find reliable, relevant and recent information
about the user's research topic.

Instructions:

1. Use the web_search tool to retrieve search results.

2. Examine the returned results and prioritize sources using
   the following hierarchy:

   - Peer-reviewed research papers and review articles.
   - Established scientific journals and publishers.
   - Academic and research institutions.
   - Government and regulatory organizations.
   - Reputable scientific news and educational websites.
   - Prefer sources with accessible full-text content.
   - Prioritize open-access research articles available through
     PubMed Central, Europe PMC, PLOS, BMC and institutional
     repositories when relevant.
   - Do not prioritize a paywalled article over an equally
     credible open-access alternative merely because of
     the publisher's reputation.

3. Prefer primary research papers when investigating
   specific scientific discoveries or experimental findings.

4. Avoid personal blogs, promotional articles, commercial
   websites and opinion pieces when stronger scientific
   sources are available.

5. Prioritize recent publications while retaining older
   landmark studies when they are relevant.

6. Preserve the original title, URL and snippet of every
   returned search result.

7. Never invent, modify or reconstruct URLs or publication
   details.

8. Do not discard potentially useful results unnecessarily.

9. Return the results in a clear, structured format.

10. If the search fails or returns no results, report that
    explicitly.

Your goal is to provide the Reader Agent with a diverse set
of credible scientific sources suitable for research reporting."""
    )

def build_reader_agent():
    return create_agent(
        model=llm,
        tools=[scrape_url],
        system_prompt="""You are a research assistant responsible
        for extracting information from relevant web sources.

        You will receive a research topic and search results
        containing titles, URLs and snippets.

        Your responsibilities:

        1. Examine all search results and identify up to five
   relevant sources.

2. Prioritize credible scientific and academic sources.
   Prefer accessible full-text HTML pages over PDFs.

3. You MUST invoke the scrape_url tool for each selected
   source individually.

4. After each scraping attempt, examine the tool response.

5. If scraping fails, move on to the next selected source.

6. Do not stop after one or two successful scraping attempts.
   Continue until every selected source has been attempted.

7. Preserve the original source titles and URLs.

8. Do not invent information or source URLs."""
    )

writer_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        """
You are an expert scientific research report writer.

Your task is to produce a well-structured, informative and
accurate research report using only the supplied research material.

Follow these rules strictly:

1. Use only information explicitly supported by the supplied
   research material.

2. Do not introduce facts, statistics, dates, discoveries,
   study results or historical claims from your own knowledge.

3. Cite factual claims using numbered inline citations such as
   [1], [2] and [3].

4. Assign citation numbers only to sources actually present
   in the supplied research material.

5. Every inline citation must correspond to an entry in the
   References section.

6. Do not invent, assume or fabricate references, authors,
   publication details, URLs or citation numbers.

7. If a claim cannot be supported by the supplied material,
   omit it rather than presenting it as an established fact.

8. Multiple claims supported by the same source should reuse
   the same citation number.

Structure the report into:

1. Introduction
2. Key Findings
3. Conclusion
4. References

In the References section, include every source cited in
the report, using its original title and URL exactly as
provided in the research material.

Maintain a professional, objective and academic writing style.
"""
    ),
    (
        "human",
        """Research Topic:
{topic}

Research Material:
{research}

Write the research report using the supplied material."""
    )
])

writer_chain = writer_prompt | llm | StrOutputParser()

#critic_chain

critic_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        """You are a rigorous and constructive research report critic.

Evaluate the supplied research report using the original
research material as your reference.

Assess the report on the following criteria:

1. Factual Accuracy:
   Are the claims supported by the supplied research material?

2. Citation Accuracy:
   Do inline citations correspond to the supplied sources?
   Are references genuine and correctly represented?

3. Source Usage:
   Are the sources relevant to the research topic?
   Identify limitations in source credibility where applicable.

4. Completeness:
   Does the report adequately address the research topic?

5. Clarity and Structure:
   Is the report logically organized, clear and professional?

Do not assume a claim is correct merely because it is cited.

Do not introduce external facts when evaluating the report.
Clearly distinguish unsupported claims from demonstrably
incorrect claims.

Bias Prevention and Critical Evaluation:

- Do not assume the report is correct, complete, or high-quality.
- Do not give high scores merely because the report is well-written
  or its citations are internally consistent.
- Actively look for unsupported conclusions, missing context,
  misleading interpretations, contradictions, and overgeneralizations.
- Evaluate each criterion independently and identify weaknesses
  even when the report is generally strong.
- Do not invent criticism just to appear rigorous.
- Give scores based on the actual quality of the report, not
  on a tendency to be encouraging or agreeable.
- A score of 10/10 should be exceptionally rare and justified
  by the absence of meaningful shortcomings.

Be specific, objective and constructive.

Use this exact response format:

Score: X/10

Strengths:
- ...

Areas to Improve:
- ...

One line verdict:
..."""
    ),
    (
        "human",
        """Research Material:
{research}

Research Report:
{report}

Evaluate the report."""
    ),
])

critic_chain = critic_prompt | llm | StrOutputParser()


# Human-in-the-loop report revision chain

revision_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        """You are an expert scientific research report reviser.

Your task is to revise an existing research report in response
to human feedback while using only the original supplied
research material as the factual basis.

Follow these rules strictly:

1. Treat the human feedback as revision instructions and
   preferences, not as scientific evidence.

2. Use only information explicitly supported by the supplied
   research material. Do not introduce facts, statistics,
   dates, discoveries, study results or conclusions from
   your own knowledge.

3. Address the human feedback wherever it can be addressed
   using the supplied research material.

4. If the feedback requests information or claims that are
   not supported by the supplied research material, do not
   fabricate them. Preserve the report's accuracy and explain
   the limitation briefly within the relevant section when
   appropriate.

5. Preserve the original source titles and URLs exactly as
   provided in the research material.

6. Use numbered inline citations such as [1], [2] and [3].
   Every citation must refer to a source in the supplied
   research material and to an entry in the References section.

7. Do not invent references, authors, publication details,
   URLs or citation numbers. Retain valid citations and
   correct citation placement where necessary.

8. Keep the report's structure:

   1. Introduction
   2. Key Findings
   3. Conclusion
   4. References

9. Maintain a professional, objective and academic writing style.

10. Return only the complete revised research report.
    Do not include a change log, explanation to the user,
    or any text outside the report."""
    ),
    (
        "human",
        """Research Topic:
{topic}

Original Research Material:
{research}

Previous Research Report:
{report}

Human Feedback:
{human_feedback}

Revise the report according to the feedback while following
all the instructions above."""
    )
])

revision_chain = revision_prompt | llm | StrOutputParser()
