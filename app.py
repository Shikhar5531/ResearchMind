import os
import streamlit as st
import time

# Load deployment secrets into environment variables before importing agents/tools.
# Locally, if Streamlit Secrets are not configured, agents.py and tools.py
# can continue loading credentials from the project's .env file.
for secret_name in ("GOOGLE_API_KEY", "TAVILY_API_KEY"):
    try:
        secret_value = st.secrets.get(secret_name)
    except Exception:
        # No local secrets.toml is configured; agents/tools can use .env.
        secret_value = None

    if secret_value:
        os.environ[secret_name] = str(secret_value)

from pipeline import run_research_pipeline, revise_research_report

st.set_page_config(
    page_title="ResearchMind — Research, refined.",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Manrope:wght@400;500;600;700;800&display=swap');
:root{--bg:#080d18;--panel:rgba(17,27,45,.78);--line:rgba(148,163,184,.16);--muted:#91a1b8;--text:#edf4ff;--cyan:#5eead4}
html,body,[class*="css"]{font-family:'Manrope',sans-serif}
.stApp{background:radial-gradient(ellipse at 12% 0%,rgba(14,116,144,.19),transparent 34%),radial-gradient(ellipse at 88% 8%,rgba(109,40,217,.16),transparent 32%),linear-gradient(145deg,#080d18,#0b1220 48%,#080d18);color:var(--text)}
[data-testid="stHeader"]{background:rgba(8,13,24,.72)}
.block-container{max-width:1320px;padding-top:2.2rem;padding-bottom:3rem}
h1,h2,h3,h4,p,label{color:var(--text)}
.hero{position:relative;overflow:hidden;padding:2.25rem 2.4rem;border:1px solid rgba(125,211,252,.2);border-radius:24px;background:linear-gradient(115deg,rgba(16,35,56,.96),rgba(20,24,48,.88));box-shadow:0 24px 80px rgba(0,0,0,.24);animation:rise-in .75s ease-out both}
.hero:after{content:"";position:absolute;width:310px;height:310px;right:-85px;top:-170px;border-radius:50%;background:rgba(94,234,212,.12);filter:blur(12px);pointer-events:none}
.eyebrow,.section-kicker,.stage-number,.result-label{font-family:'DM Mono',monospace;text-transform:uppercase;letter-spacing:.14em}
.eyebrow{color:var(--cyan);font-size:.72rem;margin-bottom:.8rem}
.hero-title{font-size:clamp(2.35rem,5vw,4rem);line-height:1.05;letter-spacing:-.055em;font-weight:800;margin:0;color:#f4f8ff}
.hero-title span{background:linear-gradient(90deg,#5eead4,#7dd3fc 55%,#c4b5fd);-webkit-background-clip:text;background-clip:text;color:transparent}
.hero-copy{color:#aabbd0;font-size:1rem;line-height:1.8;max-width:720px;margin-top:1rem}
.hero-tag{display:inline-flex;margin-top:1.35rem;padding:.48rem .8rem;border:1px solid rgba(94,234,212,.24);border-radius:999px;color:#b9fff3;background:rgba(13,148,136,.10);font-family:'DM Mono',monospace;font-size:.72rem}
.section-kicker{color:var(--cyan);font-size:.72rem;margin:0 0 .45rem}
.section-title{font-size:1.55rem;font-weight:800;letter-spacing:-.035em;margin:0 0 .35rem}
.section-copy{color:var(--muted);margin:0 0 1.2rem;font-size:.92rem}
.surface{background:var(--panel);border:1px solid var(--line);border-radius:18px;padding:1.25rem 1.35rem}
.stage-card{min-height:142px;padding:1.05rem;border:1px solid var(--line);border-radius:16px;background:linear-gradient(145deg,rgba(19,32,52,.88),rgba(12,20,35,.88));transition:transform .22s,border-color .22s,box-shadow .22s}
.stage-card:hover{transform:translateY(-4px);border-color:rgba(94,234,212,.4);box-shadow:0 14px 32px rgba(0,0,0,.22)}
.stage-number{color:var(--cyan);font-size:.68rem}
.stage-name{color:#edf4ff;font-size:1rem;font-weight:800;margin:.55rem 0 .35rem}
.stage-desc{color:#91a1b8;font-size:.79rem;line-height:1.55}
.stTextInput input,.stTextArea textarea{background:rgba(5,12,24,.72)!important;color:#edf4ff!important;border:1px solid rgba(148,163,184,.24)!important;border-radius:12px!important}
.stTextInput input:focus,.stTextArea textarea:focus{border-color:rgba(94,234,212,.72)!important;box-shadow:0 0 0 1px rgba(94,234,212,.22)!important}
div.stButton>button[kind="primary"],div[data-testid="stFormSubmitButton"] button{border:0;border-radius:12px;padding:.72rem 1.1rem;font-weight:800;color:#06131b;background:linear-gradient(100deg,#5eead4,#7dd3fc);transition:transform .2s,filter .2s,box-shadow .2s;box-shadow:0 8px 24px rgba(45,212,191,.16)}
div.stButton>button[kind="primary"]:hover,div[data-testid="stFormSubmitButton"] button:hover{color:#06131b;filter:brightness(1.08);transform:translateY(-2px);box-shadow:0 12px 30px rgba(45,212,191,.23)}
div.stDownloadButton>button,div.stButton>button[kind="secondary"]{border:1px solid rgba(125,211,252,.22);border-radius:12px;padding:.72rem 1.1rem;font-weight:700;color:#d7e5f5;background:linear-gradient(135deg,#17263b,#101b2d);transition:transform .2s,border-color .2s,background .2s;box-shadow:none}
div.stDownloadButton>button:hover,div.stButton>button[kind="secondary"]:hover{color:#f1f7ff;background:linear-gradient(135deg,#20334d,#17263b);border-color:rgba(94,234,212,.42);transform:translateY(-2px);box-shadow:0 8px 22px rgba(0,0,0,.2)}
div[data-testid="stExpander"]{background:rgba(14,24,41,.65);border:1px solid var(--line);border-radius:14px}
div[data-testid="stExpander"] summary{color:#e5eefb;font-weight:700}
.result-banner{border:1px solid rgba(94,234,212,.25);border-radius:16px;padding:1rem 1.2rem;background:linear-gradient(100deg,rgba(13,148,136,.12),rgba(59,130,246,.08));margin:.4rem 0 1rem}
.result-label{color:#8feee0;font-size:.7rem}
.result-topic{color:#f0f7ff;font-size:1.12rem;font-weight:800;margin-top:.25rem}
.report-content{background:rgba(10,18,32,.72);border:1px solid var(--line);border-radius:16px;padding:1.5rem}
.footer{color:#718198;text-align:center;font-size:.76rem;padding-top:1.8rem}
.live-dot{display:inline-block;width:7px;height:7px;border-radius:50%;background:#5eead4;margin-right:.45rem;animation:pulse 2s infinite}
@keyframes rise-in{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:translateY(0)}}
@keyframes pulse{0%,100%{box-shadow:0 0 0 0 rgba(94,234,212,0)}50%{box-shadow:0 0 0 7px rgba(94,234,212,.08)}}
@media(prefers-reduced-motion:reduce){*,*:before,*:after{animation-duration:.01ms!important;transition-duration:.01ms!important}}
</style>
""", unsafe_allow_html=True)


def section_heading(kicker, title, description=""):
    st.markdown(f"""
    <div style="margin:1.6rem 0 1rem">
      <div class="section-kicker">{kicker}</div>
      <div class="section-title">{title}</div>
      <div class="section-copy">{description}</div>
    </div>""", unsafe_allow_html=True)


def render_search_results(items):
    if isinstance(items, str):
        st.markdown(items)
    elif isinstance(items, list):
        if not items:
            st.caption("No search results were returned.")
        for i, item in enumerate(items, 1):
            if isinstance(item, dict):
                st.markdown(f"**{i}. {item.get('title', f'Source {i}')}**")
                url = item.get("url", "")
                if url:
                    st.markdown(f"[Open source]({url})")
                if item.get("snippet"):
                    st.write(item["snippet"])
                if i < len(items):
                    st.divider()
            else:
                st.write(item)
    else:
        st.write(items)


def render_scraped_sources(items):
    if not isinstance(items, list) or not items:
        st.caption("No extracted-source details are available.")
        return
    for i, source in enumerate(items, 1):
        if not isinstance(source, dict):
            st.write(source)
            continue
        title = source.get("title") or source.get("url") or f"Source {i}"
        status = source.get("status", "unknown")
        with st.expander(f"{'✓' if status == 'success' else '!'}  {title}"):
            url = source.get("url", "")
            if url:
                st.markdown(f"[{url}]({url})")
            if source.get("content"):
                st.write(source["content"])
            elif source.get("error"):
                st.caption(f"{status}: {source['error']}")
            else:
                st.caption(f"Extraction status: {status}")


# HERO
st.markdown("""
<div class="hero">
  <div class="eyebrow">MULTI-AGENT RESEARCH WORKSPACE</div>
  <h1 class="hero-title">Research<span>Mind</span></h1>
  <p class="hero-copy">From a research question to a structured report.
  A coordinated team of AI agents and LCEL Chains searches the web, extracts source material,
  synthesizes findings, and critically reviews the final report.</p>
  <div class="hero-tag"><span class="live-dot"></span> SEARCH · READ · WRITE · CRITIQUE</div>
</div>""", unsafe_allow_html=True)

# WORKFLOW
section_heading("THE WORKFLOW", "Four stages. One research report.",
                "Each stage has a focused responsibility in the research process.")
stages = [
    ("01", "Search Agent", "Discovers relevant webpages and research sources.", "⌕"),
    ("02", "Reader Agent", "Selects sources and extracts their available content.", "▤"),
    ("03", "Writer Chain", "Synthesizes the gathered material into a structured report.", "✎"),
    ("04", "Critic Chain", "Reviews factual support, citations, completeness, and clarity.", "◈"),
]
cols = st.columns(4)
for col, (num, name, desc, glyph) in zip(cols, stages):
    with col:
        st.markdown(f"""
        <div class="stage-card">
          <div class="stage-number">STAGE {num}</div>
          <div style="font-size:1.5rem;margin-top:.55rem;color:#5eead4">{glyph}</div>
          <div class="stage-name">{name}</div>
          <div class="stage-desc">{desc}</div>
        </div>""", unsafe_allow_html=True)

# INPUT
section_heading("NEW SESSION", "What would you like to investigate?",
                "Be specific. A focused research question usually produces a more useful report.")
with st.container():
    st.markdown('<div class="surface">', unsafe_allow_html=True)
    with st.form("research_form", clear_on_submit=False):
        topic = st.text_input(
            "Research topic",
            placeholder="e.g. Recent advances in protein structure prediction and drug discovery",
            label_visibility="collapsed",
        )
        st.caption("Press Enter to submit request")
        submitted = st.form_submit_button(
            "✦  Start research",
            use_container_width=True,
            help="Press Enter to submit request",
        )
    st.markdown("</div>", unsafe_allow_html=True)

# EXECUTION — progress is updated by callbacks from the actual pipeline stages.
if submitted:
    if not topic.strip():
        st.warning("Enter a research topic before starting.")
    else:
        st.session_state.pop("researchmind_result", None)
        st.session_state.pop("researchmind_approval", None)
        st.session_state["researchmind_topic"] = topic.strip()

        execution_heading = st.empty()
        execution_heading.markdown(
            """<div style="margin:1.6rem 0 1rem">
              <div class="section-kicker">LIVE EXECUTION</div>
              <div class="section-title">Research is underway</div>
              <div class="section-copy">The four stages are running. Progress updates as each stage actually completes.</div>
            </div>""",
            unsafe_allow_html=True,
        )

        progress_bar = st.progress(0, text="Preparing ResearchMind...")
        stage_area = st.container()
        stage_labels = ["Search Agent", "Reader Agent", "Writer Chain", "Critic Chain"]
        stage_slots = []
        with stage_area:
            stage_cols = st.columns(4)
            for col, label in zip(stage_cols, stage_labels):
                with col:
                    slot = st.empty()
                    slot.info(f"**{label}**\n\nWaiting")
                    stage_slots.append(slot)

        def update_pipeline_progress(stage_index, percent, message):
            progress_bar.progress(percent, text=message)
            for index, (slot, label) in enumerate(zip(stage_slots, stage_labels)):
                if index <= stage_index:
                    slot.success(f"**{label}**\n\nCompleted ✓")
                elif index == stage_index + 1 and percent < 100:
                    slot.info(f"**{label}**\n\nRunning...")
                else:
                    slot.info(f"**{label}**\n\nWaiting")

        try:
            with st.status("ResearchMind is coordinating its agents...", expanded=True) as status:
                result = run_research_pipeline(
                    topic.strip(),
                    progress_callback=update_pipeline_progress,
                )
                st.session_state["researchmind_result"] = result
                status.update(label="Research pipeline completed", state="complete", expanded=False)

            progress_bar.progress(100, text="All four stages completed")
            execution_heading.empty()
            st.success("Your research report is ready.")
            st.balloons()
        except Exception as exc:
            execution_heading.empty()
            st.error("The research pipeline encountered an error.")
            st.exception(exc)

# RESULTS
result = st.session_state.get("researchmind_result")
if result:
    result_topic = result.get("topic", st.session_state.get("researchmind_topic", ""))
    search_results = result.get("search_results", [])
    scraped_sources = result.get("scraped_sources", [])
    report = result.get("report", "")
    feedback = result.get("feedback", "")

    section_heading("RESEARCH OUTPUT", "Your report is ready.",
                    "Explore the source trail, read the report, and inspect the Critic's assessment.")
    st.markdown(f"""
    <div class="result-banner">
      <div class="result-label">CURRENT RESEARCH BRIEF</div>
      <div class="result-topic">{result_topic}</div>
    </div>""", unsafe_allow_html=True)

    success_count = sum(1 for x in scraped_sources if isinstance(x, dict) and x.get("status") == "success") if isinstance(scraped_sources, list) else 0
    failed_count = sum(1 for x in scraped_sources if isinstance(x, dict) and x.get("status") != "success") if isinstance(scraped_sources, list) else 0
    m1, m2, m3 = st.columns(3)
    m1.metric("Search results", len(search_results) if isinstance(search_results, list) else "—")
    m2.metric("Sources extracted", success_count)
    m3.metric("Extraction issues", failed_count)

    report_tab, critic_tab, sources_tab = st.tabs(["✧  Research report", "◈  Critic's review", "⌕  Sources & extraction"])
    with report_tab:
        st.markdown('<div class="report-content">', unsafe_allow_html=True)
        st.markdown(report if report else "No report was returned.")
        st.markdown("</div>", unsafe_allow_html=True)
        st.download_button(
            "↓  Download report (.md)",
            data=report or "",
            file_name=f"ResearchMind_Report_{int(time.time())}.md",
            mime="text/markdown",
            type="secondary",
        )
    with critic_tab:
        st.markdown('<div class="section-copy">The Critic evaluates the report against the research material gathered by the pipeline.</div>', unsafe_allow_html=True)
        st.markdown(feedback if feedback else "No critic feedback was returned.")
    with sources_tab:
        with st.expander("Search Agent · Discovered sources", expanded=True):
            render_search_results(search_results)
        with st.expander("Reader Agent · Extracted source content"):
            render_scraped_sources(scraped_sources)
        with st.expander("Research context · Combined material"):
            st.text(result.get("research_context", "Research context is unavailable."))



    # HUMAN-IN-THE-LOOP REVIEW
    st.divider()
    section_heading(
        "HUMAN REVIEW",
        "You are in control of the final report.",
        "Approve the report or request a revision. Revisions reuse the original research material and are reviewed again by the Critic.",
    )

    revision_count = result.get("revision_count", 0)
    max_revisions = 2
    approval_status = st.session_state.get("researchmind_approval")

    if approval_status == "approved":
        st.success("Report approved. This research task is marked as complete.")
    else:
        if revision_count < max_revisions:
            st.caption(f"Revision rounds used: {revision_count}/{max_revisions}")

            with st.form("human_revision_form", clear_on_submit=True):
                human_feedback = st.text_area(
                    "What would you like the Writer to improve?",
                    placeholder=(
                        "For example: Expand the comparison of the methods, "
                        "make the limitations clearer, or improve the explanation "
                        "of the key findings."
                    ),
                    height=120,
                )
                revise_submitted = st.form_submit_button(
                    "↻  Request revision",
                    use_container_width=True,
                )

            if revise_submitted:
                if not human_feedback.strip():
                    st.warning("Please enter feedback before requesting a revision.")
                else:
                    try:
                        with st.status(
                            "ResearchMind is revising your report...",
                            expanded=True,
                        ) as revision_status:
                            revision_progress = st.progress(0)

                            def update_revision_progress(stage_index, percent, message):
                                revision_progress.progress(percent, text=message)

                            revised_result = revise_research_report(
                                result,
                                human_feedback,
                                progress_callback=update_revision_progress,
                                max_revisions=max_revisions,
                            )
                            st.session_state["researchmind_result"] = revised_result
                            st.session_state.pop("researchmind_approval", None)
                            revision_status.update(
                                label="Revision and Critic review completed",
                                state="complete",
                                expanded=False,
                            )
                        st.success("Your revised report is ready. Please review it again.")
                        st.rerun()
                    except Exception as exc:
                        st.error("The revision process encountered an error.")
                        st.exception(exc)
        else:
            st.warning(
                "The maximum of two revision rounds has been reached. "
                "Start a new research task if you need another research cycle."
            )

        approve_col, rerun_col = st.columns(2)

        with approve_col:
            if st.button(
                "✓  Approve report",
                use_container_width=True,
                type="primary",
                key="approve_research_report",
            ):
                st.session_state["researchmind_approval"] = "approved"
                st.rerun()

        with rerun_col:
            if st.button(
                "⟳  Rerun research",
                use_container_width=True,
                type="secondary",
                key="rerun_research_task",
            ):
                try:
                    with st.status(
                        "Starting a fresh research run...",
                        expanded=True,
                    ) as rerun_status:
                        fresh_result = run_research_pipeline(result_topic)
                        st.session_state["researchmind_result"] = fresh_result
                        st.session_state.pop("researchmind_approval", None)
                        rerun_status.update(
                            label="Fresh research run completed",
                            state="complete",
                            expanded=False,
                        )
                    st.success("A fresh research report is ready.")
                    st.rerun()
                except Exception as exc:
                    st.error("The research pipeline encountered an error.")
                    st.exception(exc)

    # REVISION HISTORY
    revision_history = result.get("revision_history", [])
    if revision_history:
        with st.expander("Previous versions · Revision history"):
            for entry in revision_history:
                revision_number = entry.get("revision_number", "—")
                st.markdown(f"**Before revision {revision_number}**")
                st.markdown("**Your feedback**")
                st.write(entry.get("human_feedback", ""))
                st.markdown("**Previous report**")
                st.markdown(entry.get("report", ""))
                previous_critic = entry.get("critic_feedback", "")
                if previous_critic:
                    st.markdown("**Previous Critic review**")
                    st.markdown(previous_critic)
                st.divider()

    st.divider()
    if st.button("＋  Start a new research task", use_container_width=True, type="secondary"):
        st.session_state.pop("researchmind_result", None)
        st.session_state.pop("researchmind_topic", None)
        st.session_state.pop("researchmind_approval", None)
        st.rerun()

st.markdown("""
<div class="footer">
  RESEARCHMIND · Built with LangChain, Gemini, Tavily & Streamlit
  <br><br>Research assistance, with the source trail kept in view.
</div>""", unsafe_allow_html=True)