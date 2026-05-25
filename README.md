# 🤖 Antigravity Research AI: Local Browser Automation Assistant

A complete, beginner-friendly, production-style AI-Powered Browser Automation Assistant built from scratch using **Python**, **Streamlit**, **Ollama**, and **Playwright**. 

This assistant executes automated web browser searches, crawls dynamic webpages, cleans body contents, and runs local Large Language Model (LLM) syntheses—**100% locally and completely free of paid API keys.**

---

## 🌟 Project Overview

The **Antigravity Research AI** operates like a local research agent. Given any research query, the assistant launches a headless or headful Chromium browser via Playwright, automates Google queries, parses search cards, downloads webpage contents, cleans out script and style bloat, and delivers a premium real-time streaming Markdown research report using **Ollama (phi3:mini)**.

---

## 🎨 Premium Features

1. **Modern Dark Dashboard**: Custom ChatGPT-style visual theme crafted with beautiful typography (Google Fonts Outfit), smooth grid result cards, glowing elements, and responsive designs.
2. **Dual Research Modes**:
   - **Quick Search**: Swiftly gathers Google search title snippets and compiles them into a fast, synthesized summary.
   - **Deep Research**: Dynamically visits and scrapes the **top 3 web sources**, parses dynamic JavaScript pages, cleans away headers, footers, and script tags, and runs deep multi-source synthesis.
3. **Live Operational Console**: A developer-style terminal emulator right on the Streamlit dashboard that streams browser and AI logs in real-time (e.g. `[Browser] Launching Chromium...`, `[Browser] Scraped successfully...`).
4. **Persistent Session History**: Remembers search terms, dates, and modes in `data/search_history.json`. Click any past session on the sidebar to instantly re-trigger or view.
5. **Interactive Playwright Toggles**: Enable headful browser mode with a single toggle on the sidebar and watch Playwright physically launch, type into Google, and scroll pages in real-time!
6. **Local LLM Streaming**: Real-time response generation (tokens print in real-time as Ollama yields them) utilizing Streamlit's stream rendering.
7. **Report Exports**: One-click download buttons to save your synthesized report as a standard `.md` (Markdown) file. Expandable raw Markdown copy panels are also built-in.
8. **Fault-Tolerant Engine**: Bulletproof fallbacks handling CAPTCHAs, missing Playwright browser binaries, local internet outages, and offline Ollama daemons with helpful step-by-step UI warnings.

---

## 📂 Project Directory Structure

```
browser-ai-assistant/
│
├── app.py                      # Main Streamlit web application & modern dashboard
├── requirements.txt            # Python dependencies
├── README.md                   # Complete system manual and onboarding guide
├── .gitignore                  # Git tracking exclusions (caches, logs, histories)
│
├── utils/                      # Modular backend packages
│   ├── __init__.py
│   ├── ai_engine.py            # Local Ollama LLM integration & streaming clients
│   ├── browser_tools.py        # Playwright-based Google Search automation
│   ├── scraper.py              # BeautifulSoup webpage parsing & content cleaning
│   ├── prompts.py              # Structured AI research prompt templates
│   └── helpers.py              # Log files, history JSON persistence, and markdown formatting
│
├── assets/                     # UI visual static assets
├── data/                       # Stores search_history.json
└── logs/                       # Stores detailed local system run logs
```

---

## 🛠️ Step-by-Step Installation

Follow these steps to run the browser assistant locally on your laptop:

### Prerequisites
- Python 3.9, 3.10, or 3.11 installed.
- [Ollama](https://ollama.com) downloaded and installed.

### 1. Clone or Copy Files
Create a local folder on your computer and place the files inside. If using git:
```bash
git clone https://github.com/yourusername/browser-ai-assistant.git
cd browser-ai-assistant
```

### 2. Install Python Dependencies
Install the required packages declared in `requirements.txt`:
```bash
pip install -r requirements.txt
```

### 3. Install Playwright Browser Binaries
Initialize Playwright's automated browser binaries. This installs Chromium (the default automated browser engine):
```bash
playwright install chromium
```
*Note: If you run into system permission issues on Windows, run the command prompt as an Administrator or execute `python -m playwright install`.*

### 4. Start Local Ollama and Pull LLM Model
1. Open the **Ollama** desktop application.
2. In your terminal, download the default lightweight model (`phi3:mini` - 3.8 Billion parameters, highly performant on standard laptops):
```bash
ollama pull phi3:mini
```
*To verify that the model has successfully pulled and is available, run:*
```bash
ollama list
```
*(Optional)*: If you want to use other models (like `llama3`, `mistral`, or `gemma`), you can pull them (e.g. `ollama pull llama3`) and they will automatically appear in the application's sidebar dropdown!

---

## 🚀 Running the Application

Start the Streamlit dashboard by executing the following command in your terminal:
```bash
streamlit run app.py
```
This will automatically launch your default web browser and open:
`http://localhost:8501`

---

## 💡 Troubleshooting & Fallbacks

- **Ollama Offline warning**: Ensure the Ollama app is open in your system tray or run `ollama serve` in a terminal.
- **Playwright Binaries missing**: If the browser fails to open, run `playwright install` to verify all Chromium libraries are correctly unpacked on your drive.
- **No Internet Fallbacks**: If you are disconnected from the internet, the browser will log a failure, and the app will display a friendly local network warning rather than crashing.

---

## 🔮 Future Improvements & Roadmap

As this local application is built cleanly, you can expand it with the following features:
- 🎙️ **Voice Assistant Integration**: Synthesize spoken answers via Whisper and TTS.
- 🔗 **Multi-Agent Orchestration**: Connect LangChain or CrewAI for autonomous web browsing.
- 🧠 **Persistent Memory System**: Keep conversational context across research questions.
- 📂 **Local Vector Database (RAG)**: Store crawled pages in a ChromaDB database to enable querying across old research reports.
- 📄 **PDF & YouTube Parsing**: Add scrapers to summarize PDF documents or scrape transcripts directly from YouTube URLs.
- 👁️ **Visual Screenshot Understanding**: Utilize local multimodal vision models (like `llava` or `bakllava`) to let the browser snap screenshots of dynamic pages and analyze visual charts and designs!
