# Browser Automation Utilities using Playwright Chromium
import os
import sys
import io
import time
import base64
import re
import urllib.parse
from playwright.sync_api import sync_playwright

# Force UTF-8 standard output encoding on Windows environments to prevent charmap errors
if sys.stdout and hasattr(sys.stdout, 'buffer'):
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    except Exception:
        pass

SEARCH_ENGINES = ["google.com", "bing.com", "yahoo.com", "yandex.com", "duckduckgo.com", "baidu.com", "msn.com"]

def clean_search_query(query):
    """Strips leading command words like 'search for', 'search', 'find', 'look up' from user query."""
    cleaned = re.sub(r'^(search for|search|find|look up|get|fetch)\s+', '', query.strip(), flags=re.IGNORECASE)
    return cleaned if cleaned else query

def unwrap_url(link):
    """Decodes Google/Bing tracking and redirect wrappers to get the actual target URL."""
    if not link:
        return ""
    if "bing.com/ck/a" in link and "&u=" in link:
        try:
            u_param = link.split("&u=")[1].split("&")[0]
            if u_param.startswith("a1"):
                u_param = u_param[2:]
            missing_padding = len(u_param) % 4
            if missing_padding:
                u_param += '=' * (4 - missing_padding)
            decoded_bytes = base64.b64decode(u_param)
            decoded_url = decoded_bytes.decode('utf-8', errors='ignore')
            if decoded_url.startswith("http"):
                return decoded_url
        except Exception:
            pass
    elif "google.com/url?" in link or "google.co.in/url?" in link:
        try:
            parsed = urllib.parse.urlparse(link)
            qs = urllib.parse.parse_qs(parsed.query)
            if "q" in qs:
                return qs["q"][0]
            if "url" in qs:
                return qs["url"][0]
        except Exception:
            pass
    return link

def is_search_engine_url(url):
    """Returns True if the URL points to a search engine home/portal rather than a content source."""
    if not url:
        return True
    domain = urllib.parse.urlparse(url).netloc.lower()
    return any(se in domain for se in SEARCH_ENGINES)

def log_message(callback, message):
    """Helper to send log messages to terminal and an optional Streamlit callback safely."""
    formatted = f"[Browser] {message}"
    try:
        print(formatted)
    except UnicodeEncodeError:
        try:
            clean_msg = formatted.encode("ascii", errors="replace").decode("ascii")
            print(clean_msg)
        except Exception:
            pass
    except Exception:
        pass

    if callback:
        try:
            callback(formatted)
        except Exception:
            pass


def duckduckgo_search_fallback(page, query, log_callback=None):
    """
    Scrapes DuckDuckGo as a tertiary fallback when both Google and Bing are blocked.
    Uses html.duckduckgo.com which serves static lightweight HTML.
    """
    results = []
    clean_q = clean_search_query(query)
    log_message(log_callback, f"Navigating to DuckDuckGo HTML fallback portal for '{clean_q}'...")
    
    try:
        ddg_url = f"https://html.duckduckgo.com/html/?q={urllib.parse.quote(clean_q)}"
        page.goto(ddg_url, wait_until="domcontentloaded", timeout=10000)
        
        try:
            page.wait_for_selector("div.result", timeout=4000)
        except Exception:
            pass
            
        result_nodes = page.locator("div.result").all()
        log_message(log_callback, f"Found {len(result_nodes)} DuckDuckGo result nodes. Parsing...")
        
        for node in result_nodes:
            if len(results) >= 5:
                break
            try:
                title_node = node.locator("a.result__a")
                if title_node.count() == 0:
                    continue
                    
                title = title_node.first.inner_text().strip()
                raw_link = title_node.first.get_attribute("href")
                
                if not raw_link:
                    continue
                if raw_link.startswith("//"):
                    link = "https:" + raw_link
                elif "duckduckgo.com/l/?" in raw_link:
                    parsed_url = urllib.parse.urlparse(raw_link)
                    queries = urllib.parse.parse_qs(parsed_url.query)
                    if "uddg" in queries:
                        link = queries["uddg"][0]
                    else:
                        link = raw_link
                else:
                    link = raw_link
                    
                link = unwrap_url(link)
                if not link.startswith("http") or is_search_engine_url(link):
                    continue
                    
                snippet_node = node.locator(".result__snippet")
                snippet = ""
                if snippet_node.count() > 0:
                    snippet = snippet_node.first.inner_text().strip()
                else:
                    snippet = "Detailed snippet text available in Deep Research mode."
                    
                results.append({
                    "title": title,
                    "link": link,
                    "snippet": snippet
                })
            except Exception:
                continue
                
        log_message(log_callback, f"DuckDuckGo successfully extracted {len(results)} fallback search results.")
        
    except Exception as e:
        log_message(log_callback, f"DuckDuckGo fallback search failed: {str(e)}")
        
    return results

def bing_search_fallback(page, query, log_callback=None):
    """
    Scrapes Bing as a secondary fallback. Bing has extremely fast CDN delivery
    globally and rarely has DNS blocking issues or bot-blocking CAPTCHAs.
    """
    results = []
    clean_q = clean_search_query(query)
    log_message(log_callback, f"Navigating to Bing fallback search engine for '{clean_q}'...")
    
    try:
        bing_url = f"https://www.bing.com/search?q={urllib.parse.quote(clean_q)}"
        try:
            page.goto(bing_url, wait_until="domcontentloaded", timeout=8000)
        except Exception:
            pass
            
        try:
            page.wait_for_selector("li.b_algo, h2, h3", timeout=3000)
        except Exception:
            pass
            
        result_nodes = page.locator("li.b_algo").all()
        log_message(log_callback, f"Found {len(result_nodes)} Bing result containers. Parsing...")
        
        if len(result_nodes) > 0:
            for node in result_nodes:
                if len(results) >= 5:
                    break
                try:
                    header_locator = node.locator("h2, h3")
                    if header_locator.count() == 0:
                        continue
                    a_locator = header_locator.first.locator("a")
                    if a_locator.count() == 0:
                        continue
                        
                    title = header_locator.first.inner_text().strip()
                    if not title and a_locator.count() > 0:
                        title = a_locator.first.inner_text().strip()
                    raw_link = a_locator.first.get_attribute("href")
                    link = unwrap_url(raw_link)
                    
                    if not link or not link.startswith("http") or is_search_engine_url(link):
                        continue
                        
                    snippet = ""
                    snippet_selectors = ["div.b_caption p", "p.b_lineclamp3", "p.b_lineclamp4", "div.b_snippet"]
                    for sel in snippet_selectors:
                        sel_locator = node.locator(sel)
                        if sel_locator.count() > 0:
                            snippet = sel_locator.first.inner_text().strip()
                            break
                            
                    if not snippet:
                        snippet = "Text content details are available in Deep Research mode."
                        
                    results.append({
                        "title": title,
                        "link": link,
                        "snippet": snippet
                    })
                except Exception:
                    continue
                    
        # Broad Fallback: headings crawler fallback
        if len(results) == 0:
            log_message(log_callback, "Standard 'li.b_algo' parsing yielded 0. Launching broad 'h2, h3' headings crawler fallback...")
            h_nodes = page.locator("h2, h3").all()
            for h in h_nodes:
                if len(results) >= 5:
                    break
                try:
                    a_locator = h.locator("a")
                    if a_locator.count() == 0:
                        continue
                        
                    title = a_locator.first.inner_text().strip()
                    raw_link = a_locator.first.get_attribute("href")
                    link = unwrap_url(raw_link)
                    
                    if not link or not link.startswith("http") or is_search_engine_url(link):
                        continue
                        
                    results.append({
                        "title": title,
                        "link": link,
                        "snippet": "Preview snippet details available in Deep Research mode."
                    })
                except Exception:
                    continue
                    
        log_message(log_callback, f"Bing successfully finalized with {len(results)} fallback search results.")
        
    except Exception as e:
        log_message(log_callback, f"Bing fallback search failed: {str(e)}")
        
    return results

def google_search(query, headless=True, log_callback=None):
    """
    Automates Chromium using Playwright to search Google for the given query.
    Extracts top 5 search results containing titles, links, and snippets.
    Automatically catches bot-detection redirections and falls back to Bing, then DuckDuckGo.
    """
    results = []
    clean_q = clean_search_query(query)
    playwright_context = None
    browser = None
    
    log_message(log_callback, f"Initializing Playwright context (Headless: {headless})...")
    
    try:
        playwright_context = sync_playwright().start()
        
        log_message(log_callback, "Launching Chromium browser in Stealth Mode...")
        browser = playwright_context.chromium.launch(
            headless=headless,
            args=[
                "--disable-gpu", 
                "--no-sandbox",
                "--disable-blink-features=AutomationControlled"
            ]
        )
        
        user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        context = browser.new_context(
            user_agent=user_agent,
            viewport={"width": 1280, "height": 800},
            locale="en-US",
            timezone_id="America/New_York"
        )
        
        context.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
        page = context.new_page()
        page.set_default_timeout(12000)
        
        direct_url = f"https://www.google.com/search?q={urllib.parse.quote(clean_q)}"
        log_message(log_callback, f"Navigating directly to Google Search for '{clean_q}'...")
        try:
            page.goto(direct_url, wait_until="domcontentloaded", timeout=9000)
            page.wait_for_timeout(1500)
        except Exception as goto_err:
            log_message(log_callback, f"Google direct navigation notice: {goto_err}")
        
        if "google.com/sorry" in page.url:
            log_message(log_callback, "⚠️ Google CAPTCHA bot-detection page triggered! Swapping to Bing fallback...")
            results = bing_search_fallback(page, query, log_callback)
            if len(results) == 0:
                results = duckduckgo_search_fallback(page, query, log_callback)
            return results
            
        log_message(log_callback, "Extracting Google search results...")
        g_blocks = page.locator("div.g, div.tF2Cxc, div.MjjYud").all()
        
        if len(g_blocks) > 0:
            for block in g_blocks:
                if len(results) >= 5:
                    break
                try:
                    h3_locator = block.locator("h3")
                    if h3_locator.count() == 0:
                        continue
                        
                    title = h3_locator.first.inner_text().strip()
                    if not title:
                        continue
                    
                    link_locator = block.locator("a[href^='http']")
                    if link_locator.count() == 0:
                        continue
                    raw_link = link_locator.first.get_attribute("href")
                    link = unwrap_url(raw_link)
                    
                    if not link or not link.startswith("http") or is_search_engine_url(link):
                        continue
                        
                    snippet = ""
                    snippet_selectors = ["div.VwiC3b", "div.MUFPAc", "span.aCOp4e", "div.yDqZse"]
                    for sel in snippet_selectors:
                        sel_locator = block.locator(sel)
                        if sel_locator.count() > 0 and sel_locator.first.is_visible():
                            snippet = sel_locator.first.inner_text().strip()
                            break
                            
                    if not snippet:
                        try:
                            all_text = block.inner_text()
                            lines = [line.strip() for line in all_text.split("\n") if line.strip()]
                            if len(lines) > 1:
                                snippet = " ".join(lines[1:])
                            else:
                                snippet = "No preview snippet available."
                        except Exception:
                            snippet = "No preview snippet available."
                            
                    results.append({
                        "title": title,
                        "link": link,
                        "snippet": snippet
                    })
                except Exception:
                    continue
        
        # Broad backup selector for google
        if len(results) == 0:
            h3s = page.locator("h3").all()
            for h3 in h3s:
                if len(results) >= 5:
                    break
                try:
                    title = h3.first.inner_text().strip()
                    parent = h3.locator("xpath=..")
                    raw_link = ""
                    for _ in range(3):
                        if parent.evaluate("el => el.tagName") == "A":
                            raw_link = parent.get_attribute("href")
                            break
                        parent = parent.locator("xpath=..")
                        
                    link = unwrap_url(raw_link)
                    if not link or not link.startswith("http") or is_search_engine_url(link):
                        continue
                        
                    results.append({
                        "title": title,
                        "link": link,
                        "snippet": "Detailed text content available in Deep Research mode."
                    })
                except Exception:
                    continue
                    
        if len(results) == 0:
            log_message(log_callback, "⚠️ Google returned zero valid non-search-engine results. Activating Bing fallback...")
            results = bing_search_fallback(page, query, log_callback)
            if len(results) == 0:
                results = duckduckgo_search_fallback(page, query, log_callback)
            
        log_message(log_callback, f"Successfully finalized search with {len(results)} results.")
        
    except Exception as err:
        log_message(log_callback, f"Google Automation error: {str(err)}. Pivotting to Bing fallback...")
        try:
            if 'page' in locals() and not page.is_closed():
                results = bing_search_fallback(page, query, log_callback)
                if len(results) == 0:
                    results = duckduckgo_search_fallback(page, query, log_callback)
                if results:
                    return results
        except Exception as fallback_err:
            log_message(log_callback, f"Dynamic fallbacks failed: {str(fallback_err)}")
            
        if len(results) == 0:
            raise err
            
    finally:
        if browser:
            log_message(log_callback, "Closing browser...")
            browser.close()
        if playwright_context:
            playwright_context.stop()
            
    return results
