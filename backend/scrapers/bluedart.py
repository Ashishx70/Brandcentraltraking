from .base import BaseScraper
import asyncio
import os
import re
import time
import threading
import requests
from requests.adapters import HTTPAdapter
import urllib3
from datetime import datetime

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

_bluedart_lock = threading.Lock()
_bluedart_session = None

def _get_bluedart_session() -> requests.Session:
    global _bluedart_session
    with _bluedart_lock:
        if _bluedart_session is None:
            s = requests.Session()
            adapter = HTTPAdapter(pool_connections=16, pool_maxsize=16)
            s.mount("https://", adapter)
            s.mount("http://", adapter)
            _bluedart_session = s
        return _bluedart_session

def _fetch_bluedart_html(track_no_param: str) -> tuple[str | None, str | None]:
    url = f"https://www.bluedart.com/trackdartresult?trackFor=0&trackNo={track_no_param}"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"
    }
    session = _get_bluedart_session()
    last_status = None
    last_err = None
    for attempt in range(3):
        try:
            r = session.get(url, headers=headers, timeout=15, verify=False)
            last_status = r.status_code
            if r.status_code == 200:
                return r.text, None
            if r.status_code in (403, 429, 500, 502, 503, 504) and attempt < 2:
                time.sleep(0.6 * (attempt + 1))
                continue
            return None, f"BlueDart HTTP {r.status_code}"
        except Exception as e:
            last_err = e
            if attempt < 2:
                time.sleep(0.6 * (attempt + 1))
                continue
            return None, f"BlueDart network error: {str(e)[:80]}"
    detail = f"BlueDart HTTP {last_status}" if last_status else f"BlueDart error: {str(last_err)[:80]}"
    return None, detail

def _parse_bluedart_tables(root_node) -> dict:
    events = []
    status = ""
    last_location = ""
    timestamp = "-"
    summary_status = ""

    tables = root_node.find_all("table")
    for table in tables:
        for r in table.find_all("tr"):
            cols = [c.get_text(strip=True) for c in r.find_all(["td", "th"])]
            if len(cols) == 2:
                k, v = cols[0].lower(), cols[1]
                if "status" in k and not summary_status:
                    summary_status = v

    for table in tables:
        text = table.get_text()
        if "Status and Scans" in text or ("Location" in text and "Details" in text and "Date" in text):
            for r in table.find_all("tr"):
                tds = r.find_all("td")
                if len(tds) >= 4:
                    loc = tds[0].get_text(strip=True)
                    det = tds[1].get_text(strip=True)
                    d_str = tds[2].get_text(strip=True)
                    t_str = tds[3].get_text(strip=True)
                    if det and d_str and det.lower() != "details":
                        full_time = f"{d_str} {t_str}".strip()
                        try:
                            dt = datetime.strptime(full_time, "%d %b %Y %H:%M")
                            formatted_time = dt.strftime("%d-%b-%Y %I:%M %p")
                        except Exception:
                            formatted_time = full_time
                        events.append({
                            "time": formatted_time,
                            "status": det,
                            "location": loc
                        })

    if events:
        latest = events[0]
        status_text = latest["status"]
        loc_text = latest["location"]
        timestamp = latest["time"]
        st_lower = status_text.lower()

        if "delivered" in st_lower and "undelivered" not in st_lower:
            status = "Delivered"
        elif "out for delivery" in st_lower:
            status = "Out for Delivery"
        elif "in transit" in st_lower or "arrived" in st_lower or "connected" in st_lower:
            status = "In Transit"
        elif "picked" in st_lower:
            status = "Picked Up"
        elif "rto" in st_lower or "return" in st_lower:
            status = "Returned"
        else:
            status = status_text

        last_location = f"{loc_text} ({status_text})" if loc_text else status_text

    if summary_status:
        sm_lower = summary_status.lower()
        if "return" in sm_lower or "rto" in sm_lower:
            if status != "Delivered":
                status = "Returned"
        elif not status:
            if "delivered" in sm_lower and "undelivered" not in sm_lower:
                status = "Delivered"
            else:
                status = summary_status

    unique_events = []
    seen = set()
    for ev in events:
        key = (ev["time"], ev["status"], ev["location"])
        if key not in seen:
            seen.add(key)
            unique_events.append(ev)

    return {
        "status": status or "Pending",
        "last_location": last_location or "Awaiting scan",
        "timestamp": timestamp,
        "screenshot": "-",
        "events": unique_events
    }

def fetch_bluedart_batch(awbs: list[str]) -> dict[str, dict]:
    """Fetch up to ~10 BlueDart AWBs in a single GET request using comma-separated trackNo."""
    clean_list = [str(a).strip() for a in awbs if str(a).strip()]
    if not clean_list:
        return {}
    if len(clean_list) == 1:
        return {clean_list[0]: fetch_bluedart(clean_list[0])}

    html, err_detail = _fetch_bluedart_html(",".join(clean_list))
    if html is None:
        return {
            a: {
                "status": "Retry Needed (Rate Limit)",
                "last_location": err_detail or "BlueDart error",
                "timestamp": "-",
                "screenshot": "-",
                "events": [],
                "retryable": True
            }
            for a in clean_list
        }

    try:
        from bs4 import BeautifulSoup
    except ImportError:
        return {a: fetch_bluedart(a) for a in clean_list}

    soup = BeautifulSoup(html, "html.parser")
    results = {}
    for awb in clean_list:
        section = soup.find(id=f"AWB{awb}") or soup.find(id=f"{awb}-rdrmv") or soup.find(id=f"SHIP{awb}")
        if section is None:
            results[awb] = fetch_bluedart(awb)
            continue
        sec_text = section.get_text(" ", strip=True)
        if any(msg in sec_text for msg in ("No record found", "Invalid Waybill", "No records found", "No information is available")):
            results[awb] = {
                "status": "Invalid AWB / Not Found",
                "last_location": "No tracking data available",
                "timestamp": "-",
                "screenshot": "-",
                "events": []
            }
        else:
            results[awb] = _parse_bluedart_tables(section)
    return results

def fetch_bluedart(awb: str) -> dict:
    html, err_detail = _fetch_bluedart_html(str(awb).strip())
    if html is None:
        return {
            "status": "Retry Needed (Rate Limit)",
            "last_location": err_detail or "BlueDart error",
            "timestamp": "-",
            "screenshot": "-",
            "events": [],
            "retryable": True
        }

    if "No record found" in html or "Invalid Waybill" in html or "No records found" in html or "No information is available" in html:
        return {
            "status": "Invalid AWB / Not Found",
            "last_location": "No tracking data available",
            "timestamp": "-",
            "screenshot": "-",
            "events": []
        }

    try:
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, "html.parser")
        section = soup.find(id=f"AWB{str(awb).strip()}") or soup
        return _parse_bluedart_tables(section)
    except ImportError:
        pass

    events = []
    status = ""
    last_location = ""
    timestamp = "-"
    idx = html.find("Status and Scans")
    search_html = html[idx:] if idx != -1 else html
    row_matches = re.finditer(r'<tr[^>]*>\s*<td[^>]*>(.*?)</td>\s*<td[^>]*>(.*?)</td>\s*<td[^>]*>(.*?)</td>\s*<td[^>]*>(.*?)</td>', search_html, re.DOTALL | re.IGNORECASE)
    for m in row_matches:
        cols = [re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', c)).strip() for c in m.groups()]
        loc, det, d_str, t_str = cols[0], cols[1], cols[2], cols[3]
        if det and d_str and det.lower() != "details":
            full_time = f"{d_str} {t_str}".strip()
            try:
                dt = datetime.strptime(full_time, "%d %b %Y %H:%M")
                formatted_time = dt.strftime("%d-%b-%Y %I:%M %p")
            except Exception:
                formatted_time = full_time
            events.append({"time": formatted_time, "status": det, "location": loc})
    if events:
        latest = events[0]
        status = latest["status"]
        last_location = f"{latest['location']} ({status})" if latest["location"] else status
        timestamp = latest["time"]
    return {
        "status": status or "Pending",
        "last_location": last_location or "Awaiting scan",
        "timestamp": timestamp,
        "screenshot": "-",
        "events": events
    }

class BlueDartScraper(BaseScraper):
    async def _capture_screenshot(self, clean_awb: str) -> str:
        page = None
        try:
            try:
                from browser.playwright_manager import playwright_manager
            except ImportError:
                import sys
                backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                if backend_dir not in sys.path:
                    sys.path.insert(0, backend_dir)
                from browser.playwright_manager import playwright_manager
            backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            screenshot_filename = f"{clean_awb}_BlueDart.png"
            screenshot_file = os.path.join(backend_dir, "static", "screenshots", screenshot_filename)
            os.makedirs(os.path.dirname(screenshot_file), exist_ok=True)

            page = await playwright_manager.new_page(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
            )
            await page.add_init_script("delete navigator.__proto__.webdriver;")

            async def filter_route(route):
                req = route.request
                rtype = req.resource_type
                url = req.url.lower()
                if rtype in ["media", "font"]:
                    await route.abort()
                    return
                if rtype == "image":
                    if "bluedart" in url or "dhl" in url or "track" in url:
                        await route.continue_()
                        return
                    else:
                        await route.abort()
                        return
                if any(x in url for x in ["google", "analytics", "doubleclick", "ads", "facebook", "chatbot", "clarity"]):
                    await route.abort()
                    return
                await route.continue_()

            await page.route("**/*", filter_route)

            try:
                await page.goto(f"https://www.bluedart.com/trackdartresult?trackFor=0&trackNo={clean_awb}", wait_until="domcontentloaded", timeout=35000)
                for _ in range(25):
                    await asyncio.sleep(1.0)
                    content = await page.content()
                    if any(k in content for k in ["Shipment Delivered", "Waybill No", "Status and Scan", "Shipment Details"]):
                        break

                # Remove cookie consent banners, chat widgets, and overlays, and zoom out to fit full page
                try:
                    await page.evaluate("""() => {
                        const cookies = document.querySelectorAll('#cookie-law-info-bar, [id*="cookie"], [class*="cookie"], [class*="consent"]');
                        cookies.forEach(c => c.remove());
                        const chats = document.querySelectorAll('[id*="chat"], [class*="chat"], .livechat, [aria-label*="chat"]');
                        chats.forEach(c => c.remove());
                        document.documentElement.style.zoom = '95%';
                        window.scrollTo(0, 0);
                    }""")
                except Exception:
                    pass

                await asyncio.sleep(1.0)
                await page.bring_to_front()
                await page.screenshot(path=screenshot_file, full_page=False)
                try:
                    from services.desktop_frame_service import DesktopFrameService
                    DesktopFrameService.apply_frame(
                        web_img_path=screenshot_file,
                        courier_name="BlueDart",
                        awb=clean_awb,
                        tracking_url=f"https://www.bluedart.com/trackdartresult?trackFor=0&trackNo={clean_awb}",
                        output_path=screenshot_file
                    )
                except Exception as fe:
                    print(f"[DesktopFrame] BlueDart error: {fe}")
                try:
                    from services.drive_service import DriveService
                    return await DriveService.upload_and_cleanup(
                        image_path=screenshot_file,
                        courier_name="BlueDart",
                        clean_awb=clean_awb,
                        fallback_relative_path=f"/static/screenshots/{screenshot_filename}"
                    )
                except Exception as de:
                    print(f"[BlueDart] Drive upload note: {de}")
                    return f"/static/screenshots/{screenshot_filename}"
            except Exception as e_bd:
                print(f"[BlueDart] Official screenshot error: {e_bd}, falling back to TrackCourier...")
                # Fast reliable fallback to TrackCourier for BlueDart
                await page.goto(f"https://trackcourier.io/track-and-trace/blue-dart/{clean_awb}", wait_until="domcontentloaded", timeout=12000)
                card = page.locator(".block.m-b-2, .card, body").first
                await card.screenshot(path=screenshot_file)
                try:
                    from services.desktop_frame_service import DesktopFrameService
                    DesktopFrameService.apply_frame(
                        web_img_path=screenshot_file,
                        courier_name="BlueDart",
                        awb=clean_awb,
                        tracking_url=f"https://www.bluedart.com/trackdartresult?trackFor=0&trackNo={clean_awb}",
                        output_path=screenshot_file
                    )
                except Exception:
                    pass
                try:
                    from services.drive_service import DriveService
                    return await DriveService.upload_and_cleanup(
                        image_path=screenshot_file,
                        courier_name="BlueDart",
                        clean_awb=clean_awb,
                        fallback_relative_path=f"/static/screenshots/{screenshot_filename}"
                    )
                except Exception as de:
                    print(f"[BlueDart] Drive fallback upload note: {de}")
                    return f"/static/screenshots/{screenshot_filename}"
        except Exception as ss_err:
            print(f"Failed to capture BlueDart screenshot for {clean_awb}: {ss_err}")
            return "-"
        finally:
            if page:
                try:
                    await page.close()
                except Exception:
                    pass

    async def track(self, awb: str, capture_screenshot: bool = False) -> dict:
        clean_awb = str(awb).strip()
        try:
            # Fast direct fetch via official Blue Dart tracking page
            res = await asyncio.to_thread(fetch_bluedart, clean_awb)
            
            # If screenshot not requested, return immediately in super-fast mode
            if not capture_screenshot:
                res["screenshot"] = "-"
                return res
                
            # Optional screenshot capture via Playwright
            res["screenshot"] = await self._capture_screenshot(clean_awb)
            return res
        except Exception as e:
            return {
                "status": "Scrape Error",
                "last_location": f"Error: {str(e)}",
                "timestamp": "-",
                "screenshot": "-",
                "events": [],
                "retryable": True
            }


