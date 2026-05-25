# Web Content Scraper using Playwright, BeautifulSoup4, PyPDF, and YouTube Subtitles API
import os
import re
import io
import urllib.parse
import requests
from bs4 import BeautifulSoup
from pypdf import PdfReader
from youtube_transcript_api import YouTubeTranscriptApi
from playwright.sync_api import sync_playwright

def extract_youtube_transcript(url, log_callback=None):
    """
    Parses a YouTube URL to extract the video ID and downloads the text transcript
    using the official subtitles API (bypassing heavy browser rendering).
    """
    if log_callback:
        log_callback("[Scraper] Detecting YouTube URL. Fetching subtitle transcript...")
        
    try:
        parsed_url = urllib.parse.urlparse(url)
        video_id = ""
        
        if "youtube.com" in parsed_url.netloc:
            queries = urllib.parse.parse_qs(parsed_url.query)
            video_id = queries.get("v", [""])[0]
        elif "youtu.be" in parsed_url.netloc:
            video_id = parsed_url.path.strip("/")
            
        if not video_id:
            raise ValueError("Could not parse YouTube Video ID from URL.")
            
        # Fetch transcript
        srt = YouTubeTranscriptApi.get_transcript(video_id)
        transcript_text = " ".join([item["text"] for item in srt])
        
        # Clean formatting slightly
        clean_text = re.sub(r'\s+', ' ', transcript_text).strip()
        return clean_text, f"YouTube Video (ID: {video_id}) Transcript"
        
    except Exception as e:
        error_msg = f"Failed to retrieve YouTube transcript: {str(e)}"
        if log_callback:
            log_callback(f"[Scraper] {error_msg}")
        raise RuntimeError(error_msg)

def extract_pdf_text(url_or_path, log_callback=None):
    """
    Extracts all text pages from a PDF. Automatically handles both online HTTP URLs
    and local filesystem absolute paths (supporting both raw paths and file:/// URIs).
    """
    if log_callback:
        log_callback("[Scraper] Detecting PDF source. Accessing content...")
        
    try:
        # Clean file:/// URI schemes and unquote spaces/characters
        clean_path = url_or_path
        if clean_path.startswith("file:///"):
            clean_path = clean_path.replace("file:///", "")
        clean_path = urllib.parse.unquote(clean_path)
        
        # Windows formatting: sometimes leaves a leading slash /D:/...
        # Let's clean it up to D:/... if on Windows
        if os.name == 'nt' and clean_path.startswith('/') and len(clean_path) > 2 and clean_path[2] == ':':
            clean_path = clean_path[1:]
            
        # Check if file exists locally
        if os.path.exists(clean_path):
            if log_callback:
                log_callback(f"[Scraper] Opening local PDF document: {clean_path}")
            reader = PdfReader(clean_path)
        else:
            # Treat as online web URL
            if log_callback:
                log_callback(f"[Scraper] Downloading online PDF document from web...")
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            }
            response = requests.get(url_or_path, headers=headers, timeout=15)
            response.raise_for_status()
            
            pdf_file = io.BytesIO(response.content)
            reader = PdfReader(pdf_file)
            
        pages_text = []
        for idx, page in enumerate(reader.pages):
            text = page.extract_text()
            if text:
                pages_text.append(text)
                
        full_text = " ".join(pages_text)
        clean_text = re.sub(r'\s+', ' ', full_text).strip()
        
        title = os.path.basename(clean_path) if clean_path else "Scraped PDF Document"
        if reader.metadata and reader.metadata.title:
            title = reader.metadata.title
            
        return clean_text, title
        
    except Exception as e:
        error_msg = f"Failed to parse PDF document: {str(e)}"
        if log_callback:
            log_callback(f"[Scraper] {error_msg}")
        raise RuntimeError(error_msg)

def scrape_webpage(url, headless=True, log_callback=None):
    """
    Scrapes content. Dynamically routes to dedicated lightweight handlers
    if the target source is a local file, a PDF, or a YouTube video link.
    Falls back to Playwright rendering for standard HTML websites.
    
    Args:
        url (str): The URL or local file path to scrape.
        headless (bool): Run browser in headless mode if True.
        log_callback (function): Streamlit UI logging callback function.
        
    Returns:
        dict: A dict containing keys 'title', 'content', 'url', and 'status'.
    """
    result = {
        "title": "",
        "content": "",
        "url": url,
        "status": "error"
    }
    
    # Normalize path if it is a local file link
    clean_path = url
    if clean_path.startswith("file:///"):
        clean_path = clean_path.replace("file:///", "")
    clean_path = urllib.parse.unquote(clean_path)
    
    # Windows clean leading slash for /D:/...
    if os.name == 'nt' and clean_path.startswith('/') and len(clean_path) > 2 and clean_path[2] == ':':
        clean_path = clean_path[1:]
        
    # --- 1. LOCAL DRIVE FILE ROUTING ---
    if os.path.exists(clean_path) and not os.path.isdir(clean_path):
        # 1A. Local PDF File
        if clean_path.lower().endswith(".pdf"):
            try:
                content, title = extract_pdf_text(url, log_callback=log_callback)
                result["title"] = title
                result["content"] = content
                result["status"] = "success"
                return result
            except Exception as e:
                result["content"] = str(e)
                return result
        # 1B. Local Text, Markdown, code, or logs file
        else:
            try:
                if log_callback:
                    log_callback(f"[Scraper] Reading local document: {clean_path}")
                with open(clean_path, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
                result["title"] = os.path.basename(clean_path)
                result["content"] = re.sub(r'\s+', ' ', content).strip()
                result["status"] = "success"
                return result
            except Exception as e:
                result["content"] = f"Failed to read local document: {str(e)}"
                return result

    # --- 2. ONLINE YOUTUBE ROUTING ---
    if "youtube.com" in url.lower() or "youtu.be" in url.lower():
        try:
            content, title = extract_youtube_transcript(url, log_callback=log_callback)
            result["title"] = title
            result["content"] = content
            result["status"] = "success"
            return result
        except Exception as e:
            result["content"] = str(e)
            return result
            
    # --- 3. ONLINE PDF ROUTING ---
    if url.lower().endswith(".pdf") or "/pdf/" in url.lower():
        try:
            content, title = extract_pdf_text(url, log_callback=log_callback)
            result["title"] = title
            result["content"] = content
            result["status"] = "success"
            return result
        except Exception as e:
            result["content"] = str(e)
            return result
            
    # --- 4. STANDARD ONLINE DYNAMIC WEBPAGE SCRAPING (Playwright fallback) ---
    if log_callback:
        log_callback(f"[Scraper] Navigating to HTML webpage: {url}...")
        
    playwright_context = None
    browser = None
    
    try:
        playwright_context = sync_playwright().start()
        browser = playwright_context.chromium.launch(
            headless=headless,
            args=["--disable-gpu", "--no-sandbox"]
        )
        
        user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        context = browser.new_context(
            user_agent=user_agent,
            viewport={"width": 1280, "height": 800}
        )
        
        page = context.new_page()
        page.set_default_timeout(10000)
        
        # Navigate and wait for DOM layout to compile
        page.goto(url, wait_until="domcontentloaded")
        page.wait_for_timeout(1000)
        
        title = page.title()
        html = page.content()
        
        if log_callback:
            log_callback(f"[Scraper] Rendered successfully: '{title}'")
            
        soup = BeautifulSoup(html, "html.parser")
        
        # Remove noisy clutter
        for element in soup(["script", "style", "noscript", "header", "footer", "nav", "iframe", "aside"]):
            element.decompose()
            
        text = soup.get_text(separator=" ")
        clean_text = re.sub(r'\s+', ' ', text).strip()
        
        # Enforce token constraints
        words = clean_text.split()
        max_words = 2500
        if len(words) > max_words:
            clean_text = " ".join(words[:max_words]) + " ... [Content truncated to conserve local LLM context] ..."
            if log_callback:
                log_callback(f"[Scraper] Content truncated (exceeded {max_words} words).")
                
        result["title"] = title
        result["content"] = clean_text
        result["status"] = "success"
        
    except Exception as e:
        if log_callback:
            log_callback(f"[Scraper] Failed to scrape {url}: {str(e)}")
        result["content"] = f"Failed to extract webpage content: {str(e)}"
        
    finally:
        if browser:
            browser.close()
        if playwright_context:
            playwright_context.stop()
            
    return result
