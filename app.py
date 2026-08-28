# AI-Powered Browser Automation Assistant - Streamlit Dashboard
import os
import sys
import io
import time
import streamlit as st

# Force UTF-8 standard output encoding on Windows environments
if sys.stdout and hasattr(sys.stdout, 'buffer'):
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    except Exception:
        pass

# Ensure folders exist
from utils.helpers import ensure_folders_exist
ensure_folders_exist()

from utils.ai_engine import check_ollama_status, list_available_models, get_default_model, stream_ai_response
from utils.browser_tools import google_search
from utils.scraper import scrape_webpage
from utils.prompts import SYSTEM_PROMPT, QUICK_SEARCH_PROMPT, DEEP_RESEARCH_PROMPT
from utils.helpers import (
    load_search_history,
    save_search_history,
    clear_search_history,
    format_research_report,
    write_system_log
)

# Page Configuration
st.set_page_config(
    page_title="Antigravity Research AI",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- CUSTOM CSS INJECTION (ChatGPT/SaaS Premium styling) ---
st.markdown("""
<style>
/* Import Outfit Google Font and Mono for Terminal */
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

/* Apply custom fonts global */
html, body, [class*="css"] {
    font-family: 'Outfit', sans-serif;
}

/* Custom terminal console styling */
.terminal-container {
    background-color: #0b0f19;
    border: 1px solid #1f2937;
    border-radius: 10px;
    padding: 16px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 13px;
    color: #60a5fa;
    max-height: 250px;
    overflow-y: auto;
    margin-bottom: 20px;
    box-shadow: inset 0 4px 12px rgba(0, 0, 0, 0.4);
}

.terminal-line {
    margin-bottom: 4px;
    line-height: 1.5;
}

.terminal-line-success {
    color: #34d399; /* Greenish */
}

.terminal-line-warn {
    color: #f87171; /* Redish */
}

.terminal-line-info {
    color: #a78bfa; /* Purpleish */
}

/* Result grid card styling */
.result-card {
    background: rgba(30, 41, 59, 0.4);
    border: 1px solid rgba(255, 255, 255, 0.05);
    border-radius: 12px;
    padding: 16px;
    margin-bottom: 12px;
    transition: all 0.3s cubic-bezier(0.25, 0.8, 0.25, 1);
    backdrop-filter: blur(8px);
}

.result-card:hover {
    background: rgba(30, 41, 59, 0.7);
    border-color: rgba(96, 165, 250, 0.4);
    transform: translateY(-2px);
    box-shadow: 0 10px 25px rgba(0, 0, 0, 0.25);
}

.result-title {
    font-size: 16px;
    font-weight: 600;
    color: #60a5fa;
    margin-bottom: 4px;
    text-decoration: none;
}

.result-title:hover {
    text-decoration: underline;
}

.result-url {
    font-size: 12px;
    color: #9ca3af;
    word-break: break-all;
    margin-bottom: 8px;
}

.result-snippet {
    font-size: 14px;
    color: #e5e7eb;
    line-height: 1.4;
}

/* Premium synthesized answer container */
.answer-box {
    background: linear-gradient(135deg, #1e293b, #0f172a);
    border: 1px solid #334155;
    border-left: 5px solid #3b82f6;
    border-radius: 12px;
    padding: 24px;
    margin-top: 15px;
    box-shadow: 0 8px 32px rgba(0, 0, 0, 0.2);
}

/* Premium Custom Scrollbars */
::-webkit-scrollbar {
    width: 6px;
    height: 6px;
}
::-webkit-scrollbar-track {
    background: rgba(0,0,0,0.1);
}
::-webkit-scrollbar-thumb {
    background: rgba(255,255,255,0.1);
    border-radius: 3px;
}
::-webkit-scrollbar-thumb:hover {
    background: rgba(255,255,255,0.25);
}
</style>
""", unsafe_allow_html=True)

# Initialize Session State
if "terminal_logs" not in st.session_state:
    st.session_state.terminal_logs = []
if "current_results" not in st.session_state:
    st.session_state.current_results = []
if "final_answer" not in st.session_state:
    st.session_state.final_answer = ""
if "scraped_pages" not in st.session_state:
    st.session_state.scraped_pages = []
if "search_active" not in st.session_state:
    st.session_state.search_active = False
if "history_query" not in st.session_state:
    st.session_state.history_query = ""

def write_ui_log(message, type="normal"):
    """Appends a message to session state terminal logs and calls helper logger."""
    timestamp = time.strftime("%H:%M:%S")
    formatted = f"[{timestamp}] {message}"
    st.session_state.terminal_logs.append((formatted, type))
    write_system_log(message)

# Sidebar Layout
with st.sidebar:
    st.image("https://img.icons8.com/nolan/96/automation.png", width=70)
    st.title("Antigravity AI")
    st.markdown("### local browser automation")
    
    st.divider()
    
    # 1. Ollama Connection Status & Indicator
    ollama_running = check_ollama_status()
    if ollama_running:
        st.markdown(
            '<div class="status-pill status-online">'
            '<span class="pulse-dot">●</span>Ollama Server: ACTIVE'
            '</div>', 
            unsafe_allow_html=True
        )
        available_models = list_available_models()
    else:
        st.markdown(
            '<div class="status-pill status-offline">'
            '<span class="pulse-dot">●</span>Ollama Server: OFFLINE'
            '</div>', 
            unsafe_allow_html=True
        )
        available_models = []
        
    st.divider()
    
    # 2. Model Selection Settings
    st.markdown("🔧 **Agent Configurations**")
    
    # Allow model selection from pulled models, fallback to inputting custom name
    if available_models:
        default_model = get_default_model(available_models)
        selected_model = st.selectbox(
            "Select LLM Model:",
            options=available_models,
            index=available_models.index(default_model) if default_model in available_models else 0,
            help="These models are currently installed in your local Ollama environment."
        )
    else:
        selected_model = st.text_input(
            "Target Model Tag:", 
            value="phi3:mini",
            help="Type in your target Ollama model name. phi3:mini is recommended."
        )
        st.caption("⚠️ Connect Ollama to view downloaded models automatically.")
        
    # 3. Search parameters
    search_mode = st.radio(
        "Search Execution Mode:",
        options=["Quick Search", "Deep Research"],
        index=0,
        help="Quick Search synthesizes Google results snippets. Deep Research opens individual pages and synthesizes full contents."
    )
    
    headless_mode = st.toggle(
        "Headless Browser", 
        value=True,
        help="Turn off to visually watch Playwright Chromium open, scroll, and scrape Google in real-time!"
    )
    
    st.divider()
    
    # 4. Search History panel
    st.markdown("📜 **Research Sessions History**")
    
    # Helper to load search history list
    history_list = load_search_history()
    
    if history_list:
        for item in history_list:
            btn_label = f"{item['query'][:22]}... ({item['mode']})" if len(item['query']) > 22 else f"{item['query']} ({item['mode']})"
            if st.button(btn_label, key=f"hist_{item['timestamp']}_{item['query']}", use_container_width=True):
                # Put query and settings in session state to trigger run
                st.session_state.history_query = item['query']
                st.rerun()
                
        if st.button("🗑️ Clear Search History", use_container_width=True):
            clear_search_history()
            st.toast("Search history cleared!")
            st.rerun()
    else:
        st.caption("No recent research sessions.")

# Main Screen Layout
st.markdown("## 🤖 local AI-powered browser automation")
st.markdown(
    "A clean, modular web workspace running fully local models. "
    "Enter a query and watch Playwright scrape findings while the local LLM synthesizes summaries."
)

if not ollama_running:
    st.warning(
        "### ⚠️ Ollama Offline Detected\n"
        "The system could not establish a connection to your local Ollama service (`http://localhost:11434`).\n"
        "To enable local LLM synthesis:\n"
        "1. Start the Ollama application on your laptop.\n"
        "2. Pull the default model by typing `ollama pull phi3:mini` in your terminal.\n"
        "3. Refresh this dashboard.\n\n"
        "*Note: You can still run Playwright browser scraping in headless/headful mode, but Ollama synthesis will be skipped.*"
    )

# Search Box Input
query_input = st.text_input(
    "What topic do you want to research?",
    placeholder="e.g., Explain the latest breakthroughs in fusion energy research 2026...",
    value=st.session_state.history_query if st.session_state.history_query else ""
)

# Clear history query once fetched
if st.session_state.history_query:
    st.session_state.history_query = ""

# Setup Columns for Action buttons
col_action1, col_action2, _ = st.columns([1.5, 1.5, 7])
with col_action1:
    search_clicked = st.button("🚀 Execute Research", type="primary", use_container_width=True)
with col_action2:
    if st.button("🧹 Reset Interface", use_container_width=True):
        st.session_state.terminal_logs = []
        st.session_state.current_results = []
        st.session_state.final_answer = ""
        st.session_state.scraped_pages = []
        st.session_state.search_active = False
        st.rerun()

# --- TRIGGER RESEARCH RUN PIPELINE ---
if search_clicked and query_input.strip():
    # Reset values
    st.session_state.terminal_logs = []
    st.session_state.current_results = []
    st.session_state.final_answer = ""
    st.session_state.scraped_pages = []
    st.session_state.search_active = True
    
    write_ui_log(f"Initializing Research Session for: '{query_input}'", type="info")
    write_ui_log(f"Mode: {search_mode} | LLM Target: {selected_model} | Browser Headless: {headless_mode}", type="info")
    
    # Save search parameters to history
    save_search_history(query_input, search_mode, selected_model)
    
    # Visual console container placeholder
    log_placeholder = st.empty()
    
    def render_logs():
        html_lines = ""
        for log, log_type in st.session_state.terminal_logs:
            class_name = "terminal-line"
            if log_type == "success":
                class_name = "terminal-line-success"
            elif log_type == "warn":
                class_name = "terminal-line-warn"
            elif log_type == "info":
                class_name = "terminal-line-info"
            html_lines += f'<div class="{class_name}">{log}</div>'
            
        log_placeholder.markdown(
            f'<div class="terminal-container">{html_lines}</div>',
            unsafe_allow_html=True
        )
        
    render_logs()
    
    # Check if user entered a direct web link URL or local file path
    url_clean = query_input.strip()
    is_web_url = url_clean.startswith("http://") or url_clean.startswith("https://")
    
    # Check if local file exists (cleaning file:/// prefix and unquoting percent-encodings)
    import urllib.parse
    local_path_test = url_clean.replace("file:///", "")
    local_path_test = urllib.parse.unquote(local_path_test)
    
    # Windows clean leading slash for /D:/...
    if os.name == 'nt' and local_path_test.startswith('/') and len(local_path_test) > 2 and local_path_test[2] == ':':
        local_path_test = local_path_test[1:]
        
    is_local_file = url_clean.startswith("file:///") or os.path.exists(url_clean) or os.path.exists(local_path_test)
    is_direct_url = is_web_url or is_local_file
    
    # 1. Run Search Automation or Bypass if Direct Target (web link or local file)
    search_results = []
    if is_direct_url:
        write_ui_log("Direct target source detected. Bypassing search engine automation phase...", type="success")
        render_logs()
        search_results = [{
            "title": os.path.basename(local_path_test) if is_local_file else "Direct Link Target",
            "link": url_clean,
            "snippet": f"Directly parsing content from target: {url_clean}"
        }]
        st.session_state.current_results = search_results
    else:
        try:
            def browser_callback(msg):
                # Parse custom labels from playwright prints
                l_type = "normal"
                if "Successfully" in msg or "Closing" in msg:
                    l_type = "success"
                elif "Error" in msg or "Failed" in msg:
                    l_type = "warn"
                elif "Launching" in msg or "Navigating" in msg or "Typing" in msg:
                    l_type = "info"
                write_ui_log(msg, type=l_type)
                render_logs()
                
            search_results = google_search(
                query=query_input, 
                headless=headless_mode, 
                log_callback=browser_callback
            )
            st.session_state.current_results = search_results
        except Exception as e:
            write_ui_log(f"Browser Automation failed: {str(e)}", type="warn")
            render_logs()
            st.error("Playwright browser automation failed. Verify your system packages or browser binaries.")
        
    # Update search history entry count
    if search_results:
        save_search_history(query_input, search_mode, selected_model, len(search_results))
        
    # 2. Handle Search Modes (Scrape if Deep Research OR if it's a direct URL input!)
    scraped_pages = []
    if search_results and (search_mode == "Deep Research" or is_direct_url):
        write_ui_log("Deep crawler active. Parsing target content source...", type="info")
        render_logs()
        
        # Scrape top target links (max 3, or the single direct URL)
        top_targets = search_results[:3]
        for target in top_targets:
            url = target.get("link")
            title = target.get("title")
            write_ui_log(f"Opening target content: {url}...", type="info")
            render_logs()
            
            try:
                def scraper_callback(msg):
                    # Classify logs nicely
                    s_type = "info"
                    if "successfully" in msg.lower() or "transcript" in msg.lower() or "document" in msg.lower():
                        s_type = "success"
                    elif "failed" in msg.lower():
                        s_type = "warn"
                    write_ui_log(msg, type=s_type)
                    render_logs()
                    
                page_data = scrape_webpage(url, headless=headless_mode, log_callback=scraper_callback)
                if page_data["status"] == "success":
                    scraped_pages.append(page_data)
                    write_ui_log(f"Successfully scraped content source (~{len(page_data['content'].split())} words)", type="success")
                else:
                    write_ui_log(f"Skipping link '{title}' due to download error.", type="warn")
                render_logs()
            except Exception as e:
                write_ui_log(f"Scraper error on URL {url}: {str(e)}", type="warn")
                render_logs()
                
        st.session_state.scraped_pages = scraped_pages
        
    # 3. LLM Synthesis Phase
    if ollama_running and search_results:
        write_ui_log("Scraping and ingestion completed. Preparing Ollama research prompt...", type="info")
        render_logs()
        
        # Use snippet synthesis ONLY if it's Quick Search and NOT a direct URL
        if search_mode == "Quick Search" and not is_direct_url:
            # Quick Synthesis: snippet compilation
            snippets_text = ""
            for idx, res in enumerate(search_results, 1):
                snippets_text += f"[{idx}] Source Title: {res['title']}\n"
                snippets_text += f"    Link: {res['link']}\n"
                snippets_text += f"    Snippet: {res['snippet']}\n\n"
                
            prompt = QUICK_SEARCH_PROMPT.format(
                query=query_input,
                results_context=snippets_text
            )
        else:
            # Deep Synthesis: scraped page bodies compilation
            if scraped_pages:
                context_blocks = ""
                for idx, page in enumerate(scraped_pages, 1):
                    context_blocks += f"Source #{idx}: {page['title']}\n"
                    context_blocks += f"URL: {page['url']}\n"
                    context_blocks += f"Content:\n{page['content']}\n"
                    context_blocks += "-" * 50 + "\n\n"
                    
                prompt = DEEP_RESEARCH_PROMPT.format(
                    query=query_input,
                    scraped_context=context_blocks
                )
            else:
                write_ui_log("Deep scraping returned no readable content. Falling back to Google snippets synthesis.", type="warn")
                render_logs()
                snippets_text = ""
                for idx, res in enumerate(search_results, 1):
                    snippets_text += f"[{idx}] Source Title: {res['title']}\n"
                    snippets_text += f"    Link: {res['link']}\n"
                    snippets_text += f"    Snippet: {res['snippet']}\n\n"
                    
                prompt = QUICK_SEARCH_PROMPT.format(
                    query=query_input,
                    results_context=snippets_text
                )
                
        write_ui_log(f"Triggering Ollama inference using model '{selected_model}' (streaming response)...", type="info")
        render_logs()
        
        # Stream response directly to UI
        answer_box_container = st.empty()
        answer_accumulator = ""
        
        try:
            for text_chunk in stream_ai_response(
                prompt=prompt,
                model=selected_model,
                system_prompt=SYSTEM_PROMPT
            ):
                answer_accumulator += text_chunk
                # Render markdown inside custom box visually
                answer_box_container.markdown(
                    f'<div class="answer-box">⏱️ <i>Streaming local synthesis:</i><br/><br/>{answer_accumulator}</div>',
                    unsafe_allow_html=True
                )
            st.session_state.final_answer = answer_accumulator
            write_ui_log("Synthesis report completed successfully.", type="success")
            render_logs()
        except Exception as synthesis_err:
            st.session_state.final_answer = f"Failed to synthesize research report: {str(synthesis_err)}"
            write_ui_log(f"Inference synthesis error: {str(synthesis_err)}", type="warn")
            render_logs()
    elif not ollama_running:
        write_ui_log("Ollama server is offline. Skipping synthesis stage.", type="warn")
        render_logs()
    elif not search_results:
        write_ui_log("No web sources were found to synthesize.", type="warn")
        render_logs()
        
    st.session_state.search_active = False
    st.rerun()

# --- PRESENTATION OF COMPLETED RESEARCH SESSIONS ---

# Render log history if we have logs but are not searching actively
if st.session_state.terminal_logs and not st.session_state.search_active:
    with st.expander("🛠️ Show Automation Activity Logs", expanded=False):
        html_lines = ""
        for log, log_type in st.session_state.terminal_logs:
            class_name = "terminal-line"
            if log_type == "success":
                class_name = "terminal-line-success"
            elif log_type == "warn":
                class_name = "terminal-line-warn"
            elif log_type == "info":
                class_name = "terminal-line-info"
            html_lines += f'<div class="{class_name}">{log}</div>'
            
        st.markdown(
            f'<div class="terminal-container">{html_lines}</div>',
            unsafe_allow_html=True
        )

# Render Synthesized Answer if available
if st.session_state.final_answer:
    st.markdown("### 📝 Synthesized Local AI Answer")
    st.markdown(
        f'<div class="answer-box">{st.session_state.final_answer}</div>',
        unsafe_allow_html=True
    )
    
    # Export options row
    st.markdown("<br/>", unsafe_allow_html=True)
    col_exp1, col_exp2, _ = st.columns([2.5, 2.5, 5])
    
    with col_exp1:
        # Markdown file download
        report_md = format_research_report(
            query=query_input,
            mode=search_mode,
            model=selected_model,
            results=st.session_state.current_results,
            final_answer=st.session_state.final_answer
        )
        st.download_button(
            label="📥 Download Full Research Report (.md)",
            data=report_md,
            file_name=f"research_report_{time.strftime('%Y%m%d_%H%M%S')}.md",
            mime="text/markdown",
            use_container_width=True
        )
        
    with col_exp2:
        # Copy-friendly text expander
        with st.popover("📋 Copy Markdown Synthesis", use_container_width=True):
            st.code(st.session_state.final_answer, language="markdown")
            st.caption("Click the copy icon on the top right of the code block above to copy to clipboard!")

# Render Search result cards
if st.session_state.current_results:
    st.markdown("### 🌐 Extracted Google Search Sources")
    
    # We display results in a grid
    for idx, res in enumerate(st.session_state.current_results, 1):
        st.markdown(f"""
        <div class="result-card">
            <a class="result-title" href="{res.get('link')}" target="_blank">[{idx}] {res.get('title')}</a>
            <div class="result-url">{res.get('link')}</div>
            <div class="result-snippet">{res.get('snippet')}</div>
        </div>
        """, unsafe_allow_html=True)

# Render deeply scraped webpages
if st.session_state.scraped_pages:
    st.markdown("### 📄 Full Scraped Webpage Contents")
    for idx, page in enumerate(st.session_state.scraped_pages, 1):
        with st.expander(f"Source #{idx}: {page['title']} (Click to Expand)", expanded=False):
            st.markdown(f"**URL:** [{page['url']}]({page['url']})")
            st.markdown(f"**Extracted Text Content Summary:**")
            st.info(page["content"])
