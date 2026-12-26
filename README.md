# ResearchMind 🧬
### Research, refined.

ResearchMind is a multi-agent AI research assistant that turns a research question into a structured, source-grounded report. It combines web search, webpage extraction, report generation, and critical review in a Streamlit application.

A human remains in control of the final output: review the report, approve it, or request revisions with natural-language feedback.

---

## Overview

ResearchMind coordinates four stages:

1. **Search Agent** – discovers relevant webpages and research sources using Tavily.
2. **Reader Agent** – selects sources and extracts their available content.
3. **Writer Chain** – synthesizes the gathered material into a structured research report.
4. **Critic Chain** – evaluates the report for factual support, citation quality, completeness, clarity, and structure.

After the initial report, the user can approve it, request a revision, or rerun the research. A requested revision uses the already collected research material rather than repeating the search and scraping stages. The revised report is then evaluated by the Critic again.

## Architecture

```mermaid
flowchart TD
    A[User research question] --> B[Search Agent]
    B --> C[Tavily web search]
    C --> D[Reader Agent]
    D --> E[Source selection and extraction]
    E --> F[Research context]
    F --> G[Writer Chain]
    G --> H[Research report]
    H --> I[Critic Chain]
    I --> J[Critic evaluation]
    J --> K{Human review}
    K -->|Approve| L[Approved report]
    K -->|Request revision| M[Revision Chain]
    M --> N[Revised report]
    N --> I
    K -->|Rerun research| B
```

### Human-in-the-loop review

ResearchMind includes a human review step after the initial report:

- **Approve report:** marks the current report as approved.
- **Request revision:** accepts written feedback and sends it, along with the previous report and original research context, to the Revision Chain.
- **Critic re-evaluation:** every revised report is passed through the Critic Chain again.
- **Revision history:** retains the earlier report, the user's feedback, and the earlier Critic evaluation.
- **Fresh research run:** starts the full search-to-critique pipeline again when the original research needs to be revisited.

A maximum of **two revision rounds per research task** is currently enforced to keep API usage and running costs bounded.

## Tech stack

| Component | Technology |
|---|---|
| User interface | Streamlit |
| Agent and chain orchestration | LangChain |
| Language model | Google Gemini (`gemini-3.5-flash-lite`) |
| Web search | Tavily |
| Webpage extraction | Requests, BeautifulSoup, Trafilatura |
| Browser-based extraction fallback | Playwright |
| Configuration | python-dotenv |

## Project structure

```text
ResearchMind/
├── app.py              # Streamlit interface and human review controls
├── agents.py           # Search Agent, Reader Agent, and LLM chains
├── pipeline.py         # End-to-end research and report-revision workflows
├── tools.py            # Search and webpage-extraction tools
├── requirements.txt    # Python dependencies
├── .env                # Local API keys (do not commit)
└── .gitignore
```

## Getting started

### 1. Clone the repository

```bash
git clone https://github.com/<your-username>/<your-repository>.git
cd <your-repository>
```

### 2. Create and activate a virtual environment

```bash
python -m venv .venv
```

**Windows PowerShell**

```powershell
.venv\Scripts\Activate.ps1
```

**macOS / Linux**

```bash
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure API keys

Create a `.env` file in the project root:

```env
GOOGLE_API_KEY=your_google_gemini_api_key
TAVILY_API_KEY=your_tavily_api_key
```

Use your own API keys. Keep `.env` private and never commit it to GitHub.

### 5. Run ResearchMind

```bash
streamlit run app.py
```

The application should open in your browser. Enter a research question to start a run.

## Using the application

1. Enter a focused research question and submit it.
2. Follow the progress of the Search Agent, Reader Agent, Writer Chain, and Critic Chain.
3. Read the generated report and inspect the Critic's evaluation.
4. Review the discovered sources and extracted content.
5. Approve the report, request a revision, or rerun the research.
6. If you request a revision, provide specific feedback and review the new report and Critic evaluation.
7. Download the report as a Markdown file when ready.

## Limitations and design trade-offs

ResearchMind is a research-assistance tool, not an autonomous scientific authority. Its outputs should be checked before being used in academic, professional, or decision-making contexts.

- **Model selection and cost:** the current implementation uses `gemini-3.5-flash-lite` as a cost-conscious model choice. It is not necessarily the newest or most capable model available. Model selection can be revisited as API pricing, availability, and project requirements change.
- **The Critic is not a scientist:** the Critic is another language-model chain. It can identify potential weaknesses in reasoning, evidence, citations, and presentation, but it does not replace expert peer review or independent scientific validation.
- **Source and extraction coverage:** search results depend on Tavily and the query. Some webpages may be inaccessible, dynamically rendered, paywalled, incomplete, or difficult to extract. A successful extraction does not guarantee that a source is authoritative or that all relevant context was captured.
- **Bounded revisions:** each task allows at most two human-requested revision rounds. This is an intentional cost-control measure, not a claim that two rounds are always sufficient.
- **API and internet dependency:** the application relies on external model and search APIs and requires network access. Availability, rate limits, and API charges are controlled by the respective providers.
- **No guarantee of completeness:** the generated report reflects the sources found and successfully extracted for a particular query. It should not be treated as a systematic literature review.

## Future enhancements

Potential directions for future development include:

- **Configurable model selection:** allow users to choose between cost-efficient and more capable models.
- **More robust source handling:** improve extraction for JavaScript-heavy websites and provide clearer reporting for inaccessible or partially extracted sources.
- **Research quality controls:** add source-quality indicators, publication-date filters, and improved handling of conflicting findings.
- **Export options:** support polished PDF and DOCX reports in addition to Markdown.
- **Persistent research sessions:** save and reload reports, source material, feedback, and revision history across sessions.
- **User-configurable revision limits:** allow revision limits to be adjusted while displaying the associated API-cost implications.
- **Evaluation and benchmarking:** assess report quality, citation faithfulness, source coverage, and revision effectiveness against curated research questions and reference evaluations.
