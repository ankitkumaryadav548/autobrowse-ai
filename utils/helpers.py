# Helper Utilities: History Management, Log Management, and Data Export
import os
import sys
import io
import json
import datetime

# Force UTF-8 standard output encoding on Windows environments
if sys.stdout and hasattr(sys.stdout, 'buffer'):
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    except Exception:
        pass

HISTORY_FILE = os.path.join("data", "search_history.json")
LOG_FILE = os.path.join("logs", "browser_assistant.log")

def ensure_folders_exist():
    """Creates data, logs, and assets directories if they do not exist."""
    for folder in ["data", "logs", "assets"]:
        os.makedirs(folder, exist_ok=True)

def write_system_log(message):
    """Appends a timestamped log statement to logs/browser_assistant.log."""
    ensure_folders_exist()
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_line = f"[{timestamp}] {message}\n"
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(log_line)
    except Exception as e:
        try:
            print(f"Failed to write log to file: {e}")
        except Exception:
            pass

def load_search_history():
    """Loads search history list from data/search_history.json."""
    ensure_folders_exist()
    if not os.path.exists(HISTORY_FILE):
        return []
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        write_system_log(f"Error loading search history: {str(e)}")
        return []

def save_search_history(query, mode, model, results_count=0):
    """
    Appends a new search query entry into search_history.json.
    Prevents duplicates by lifting the query to the top if already searched.
    """
    ensure_folders_exist()
    history = load_search_history()
    
    # Check if duplicate query exists
    # Remove existing to re-insert at top (most recent)
    history = [item for item in history if item["query"].strip().lower() != query.strip().lower()]
    
    new_entry = {
        "query": query,
        "mode": mode,
        "model": model,
        "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "results_count": results_count
    }
    
    history.insert(0, new_entry)
    
    # Cap history at 50 records to save disk space and retain responsiveness
    history = history[:50]
    
    try:
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(history, f, indent=4, ensure_ascii=False)
    except Exception as e:
        write_system_log(f"Error saving search history: {str(e)}")

def clear_search_history():
    """Deletes history entries in search_history.json."""
    ensure_folders_exist()
    try:
        if os.path.exists(HISTORY_FILE):
            os.remove(HISTORY_FILE)
        write_system_log("Search history cleared by user.")
    except Exception as e:
        write_system_log(f"Error clearing search history: {str(e)}")

def format_research_report(query, mode, model, results, final_answer):
    """
    Generates a beautifully structured Markdown report consolidating the research session.
    
    Args:
        query (str): The search query.
        mode (str): Quick Search or Deep Research.
        model (str): Ollama model name.
        results (list): Extracted web search results.
        final_answer (str): Synthesized AI answer.
        
    Returns:
        str: Raw markdown text of the report.
    """
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    report = []
    report.append(f"# AI-Powered Browser Research Report")
    report.append(f"**Generated On:** {timestamp}")
    report.append(f"**Research Query:** {query}")
    report.append(f"**Search Mode:** {mode}")
    report.append(f"**Local AI Model:** {model}")
    report.append("\n" + "="*40 + "\n")
    
    report.append(f"## 1. Executive AI Answer")
    report.append(final_answer)
    report.append("\n" + "="*40 + "\n")
    
    report.append(f"## 2. Extracted Web Sources")
    if results:
        for idx, res in enumerate(results, 1):
            report.append(f"### Source {idx}: {res.get('title', 'No Title')}")
            report.append(f"- **URL:** {res.get('link', 'N/A')}")
            report.append(f"- **Snippet:** {res.get('snippet', 'N/A')}\n")
    else:
        report.append("*No web sources were scraped during this session.*")
        
    report.append("\n" + "="*40 + "\n")
    report.append("## About This Report")
    report.append("This document was generated completely locally using the AI-Powered Browser Automation Assistant. "
                  "No cloud or paid APIs were used in this synthesis, running fully on local open-source models.")
                  
    return "\n".join(report)
