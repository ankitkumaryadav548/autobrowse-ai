# Browser Automation Utilities using Playwright Chromium
import os
import time
import urllib.parse
from playwright.sync_api import sync_playwright

def log_message(callback, message):
    """Helper to send log messages to terminal and an optional Streamlit callback."""
    formatted = f"[Browser] {message}"
    print(formatted)
    if callback:
        callback(formatted)

def duckduckgo_search_fallback(page, query, log_callback=None):
    """
    Scrapes DuckDuckGo as a tertiary fallback when both Google and Bing are blocked.
    Uses html.duckduckgo.com which serves static lightweight HTML.
    """
    results = []
    log_message(log_callback, "Navigating to DuckDuckGo HTML fallback portal...")
    
    try:
        ddg_url = f"https://html.duckduckgo.com/html/?q={urllib.parse.quote(query)}"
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
                    
                if not link.startswith("http") or "google.com" in link or "duckduckgo.com" in link:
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
    log_message(log_callback, "Navigating to Bing fallback search engine...")
    
    try:
        bing_url = f"https://www.bing.com/search?q={urllib.parse.quote(query)}"
        page.goto(bing_url, wait_until="domcontentloaded", timeout=10000)
        
        try:
            # Wait dynamically up to 4.5 seconds for Bing search cards or headings to appear
            page.wait_for_selector("li.b_algo, h2, h3", timeout=4500)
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
                        
                    title = a_locator.first.inner_text().strip()
                    link = a_locator.first.get_attribute("href")
                    
                    if not link or not link.startswith("http") or "microsoft.com" in link or "bing.com" in link:
                        continue
                        
                    # Locate snippet text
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
                    link = a_locator.first.get_attribute("href")
                    
                    if not link or not link.startswith("http") or "microsoft.com" in link or "bing.com" in link:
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
    
    Args:
        query (str): The search query.
        headless (bool): Run browser in headless mode if True, else open visible window.
        log_callback (function): Streamlit UI logging callback function.
        
    Returns:
        list: A list of dicts with keys 'title', 'link', 'snippet'.
    """
    results = []
    playwright_context = None
    browser = None
    
    log_message(log_callback, f"Initializing Playwright context (Headless: {headless})...")
    
    try:
        playwright_context = sync_playwright().start()
        
        log_message(log_callback, "Launching Chromium browser in Stealth Mode...")
        browser = playwright_context.chromium.launch(
            headless=headless,
            # Stealth arguments to bypass standard headless automated bot detection checks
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
        
        # Inject context script to delete the navigator.webdriver property on runtime page load
        context.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
        page = context.new_page()
        # Set default timeout to 12 seconds
        page.set_default_timeout(12000)
        
        log_message(log_callback, "Navigating to Google...")
        try:
            page.goto("https://www.google.com", wait_until="domcontentloaded")
            
            # Catch immediate sorry pages
            if "google.com/sorry" in page.url:
                log_message(log_callback, "⚠️ Google bot protection active on homepage! Switching to Bing fallback...")
                results = bing_search_fallback(page, query, log_callback)
                if len(results) == 0:
                    results = duckduckgo_search_fallback(page, query, log_callback)
                return results
                
            # Handle standard Google Cookie Consent popups if they appear
            consent_selectors = [
                "button:has-text('Accept all')", 
                "button:has-text('I agree')",
                "button:has-text('Tout accepter')",
                "#L2AGLb"
            ]
            for selector in consent_selectors:
                if page.locator(selector).is_visible():
                    log_message(log_callback, "Clicking Google Cookie Consent...")
                    page.locator(selector).click()
                    page.wait_for_timeout(1000)
                    break
        except Exception as e:
            log_message(log_callback, f"Google homepage timed out: {e}. Attempting direct query fallback.")
            direct_url = f"https://www.google.com/search?q={urllib.parse.quote(query)}"
            page.goto(direct_url, wait_until="domcontentloaded")
            
        # Check again if redirected to sorry page
        if "google.com/sorry" in page.url:
            log_message(log_callback, "⚠️ Google CAPTCHA bot-detection page triggered! Swapping to Bing fallback...")
            results = bing_search_fallback(page, query, log_callback)
            if len(results) == 0:
                results = duckduckgo_search_fallback(page, query, log_callback)
            return results
            
        # Enter search box if visible
        search_input_selector = "textarea[name='q'], input[name='q']"
        
        if page.locator(search_input_selector).is_visible():
            log_message(log_callback, f"Typing search query: '{query}'...")
            search_input = page.locator(search_input_selector)
            search_input.fill("")
            search_input.type(query, delay=100)
            search_input.press("Enter")
            log_message(log_callback, "Form submitted, waiting for results to load...")
            
            try:
                page.wait_for_selector("#search", timeout=8000)
            except Exception:
                if "google.com/sorry" in page.url:
                    log_message(log_callback, "⚠️ Google CAPTCHA triggered post-submit! Pivoting to Bing fallback...")
                    results = bing_search_fallback(page, query, log_callback)
                    if len(results) == 0:
                        results = duckduckgo_search_fallback(page, query, log_callback)
                    return results
                else:
                    raise TimeoutError("Search results failed to load.")
        else:
            log_message(log_callback, "Direct search URL loaded. Parsing search results.")
            
        page.wait_for_timeout(1000)
        
        # Check page URL again
        if "google.com/sorry" in page.url:
            log_message(log_callback, "⚠️ Google CAPTCHA sorry page detected! Falling back to Bing...")
            results = bing_search_fallback(page, query, log_callback)
            if len(results) == 0:
                results = duckduckgo_search_fallback(page, query, log_callback)
            return results
            
        # Extract Google results
        log_message(log_callback, "Extracting Google search results...")
        g_blocks = page.locator("div.g").all()
        
        if len(g_blocks) > 0:
            for block in g_blocks:
                if len(results) >= 5:
                    break
                try:
                    h3_locator = block.locator("h3")
                    if not h3_locator.is_visible():
                        continue
                        
                    title = h3_locator.inner_text()
                    
                    link_locator = block.locator("a")
                    if link_locator.count() == 0:
                        continue
                    link = link_locator.first.get_attribute("href")
                    
                    if not link or not link.startswith("http"):
                        continue
                        
                    snippet = ""
                    snippet_selectors = ["div.VwiC3b", "div.MUFPAc", "span.aCOp4e", "div.yDqZse"]
                    for sel in snippet_selectors:
                        sel_locator = block.locator(sel)
                        if sel_locator.is_visible():
                            snippet = sel_locator.first.inner_text()
                            break
                            
                    if not snippet:
                        all_text = block.inner_text()
                        lines = [line.strip() for line in all_text.split("\n") if line.strip()]
                        if len(lines) > 1:
                            snippet = " ".join(lines[1:])
                        else:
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
                    title = h3.inner_text()
                    parent = h3.locator("xpath=..")
                    link = ""
                    for _ in range(3):
                        if parent.evaluate("el => el.tagName") == "A":
                            link = parent.get_attribute("href")
                            break
                        parent = parent.locator("xpath=..")
                        
                    if not link or not link.startswith("http") or "google.com" in link:
                        continue
                        
                    results.append({
                        "title": title,
                        "link": link,
                        "snippet": "Detailed text content available in Deep Research mode."
                    })
                except Exception:
                    continue
                    
        # If still 0, swap to Bing fallback
        if len(results) == 0:
            log_message(log_callback, "⚠️ Google returned zero results. Activating Bing fallback...")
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
