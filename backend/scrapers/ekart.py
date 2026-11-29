from .base import BaseScraper
import asyncio
import os
import re
import json
import time
import threading
import requests
from requests.adapters import HTTPAdapter
from datetime import datetime

_ekart_lock = threading.Lock()
_ekart_session = None
_ekart_csrf = ""
_ekart_csrf_ts = 0.0
_EKART_CSRF_TTL = 900.0  # Refresh CSRF every 15 minutes or on 401/403/419

_EKART_BASE_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8"
}

def _get_ekart_session() -> requests.Session:
    global _ekart_session
    if _ekart_session is None:
        s = requests.Session()
        adapter = HTTPAdapter(pool_connections=16, pool_maxsize=16)
        s.mount("https://", adapter)
        s.mount("http://", adapter)
        _ekart_session = s
    return _ekart_session

def _ensure_ekart_csrf(awb: str, force_refresh: bool = False) -> tuple[requests.Session, str]:
    global _ekart_csrf, _ekart_csrf_ts
    with _ekart_lock:
        session = _get_ekart_session()
        now = time.time()
        if not force_refresh and _ekart_csrf and (now - _ekart_csrf_ts) < _EKART_CSRF_TTL:
            return session, _ekart_csrf

        page_url = f"https://www.ekartlogistics.com/ekartlogistics-web/shipmenttrack/{awb}"
        r_page = session.get(page_url, headers=_EKART_BASE_HEADERS, timeout=10)
        csrf_match = re.search(r'name="csrf-token"\s+content="([^"]+)"', r_page.text)
        _ekart_csrf = csrf_match.group(1) if csrf_match else ""
        _ekart_csrf_ts = time.time()
        return session, _ekart_csrf

def _parse_ekart_shipment_info(shipment_info) -> dict:
    if not shipment_info or not isinstance(shipment_info, dict):
        return {
            "status": "Awaiting scan",
            "last_location": "No scan records yet",
            "timestamp": "-",
            "screenshot": "-",
            "events": []
        }

    tracking_details = shipment_info.get("shipmentTrackingDetails", [])
    if not tracking_details:
        return {
            "status": "Awaiting scan",
            "last_location": "No scan records yet",
            "timestamp": "-",
            "screenshot": "-",
            "events": []
        }

    sorted_details = sorted(tracking_details, key=lambda x: x.get("date", 0))
    latest_event = sorted_details[-1]

    status_detail = (latest_event.get("statusDetails") or "").strip()
    city = (latest_event.get("city") or "").strip()
    event_timestamp_ms = latest_event.get("date")

    timestamp = "-"
    if event_timestamp_ms:
        try:
            dt = datetime.fromtimestamp(event_timestamp_ms / 1000)
            timestamp = dt.strftime("%d-%b-%Y %I:%M %p")
        except Exception:
            pass

    if city and status_detail:
        last_location = f"{city} ({status_detail})"
    elif city:
        last_location = city
    else:
        last_location = status_detail or "Awaiting scan"

    status = status_detail or "In Transit"
    status_lower = status.lower()
    if "delivered" in status_lower and "unsuccessful" not in status_lower and "undelivered" not in status_lower:
        status = "Delivered"
    elif "out for delivery" in status_lower:
        status = "Out for Delivery"

    events = []
    for d in reversed(sorted_details):
        ev_ts = d.get("date")
        ev_time = "-"
        if ev_ts:
            try:
                dt = datetime.fromtimestamp(ev_ts / 1000)
                ev_time = dt.strftime("%d-%b-%Y %I:%M %p")
            except Exception:
                pass
        events.append({
            "status": (d.get("statusDetails") or "").strip(),
            "location": (d.get("city") or "").strip(),
            "time": ev_time
        })

    return {
        "status": status,
        "last_location": last_location,
        "timestamp": timestamp,
        "screenshot": "-",
        "events": events
    }

def _post_ekart_trackings(awb_hint: str, tracking_ids_payload) -> tuple[dict | None, str | None]:
    page_url = f"https://www.ekartlogistics.com/ekartlogistics-web/shipmenttrack/{awb_hint}"
    api_url = "https://www.ekartlogistics.com/ekartlogistics-web-routes-api/ekartlogistics-web-proxy/trackings/v2"
    payload = {"tracking_ids": tracking_ids_payload}
    last_status_code = None
    last_err = None

    for attempt in range(3):
        try:
            session, csrf_token = _ensure_ekart_csrf(
                awb_hint,
                force_refresh=(attempt > 0 and last_status_code in (401, 403, 419))
            )
            api_headers = {
                "User-Agent": _EKART_BASE_HEADERS["User-Agent"],
                "Referer": page_url,
                "content-type": "application/json",
                "csrf-token": csrf_token,
                "x-user-agent": f"{_EKART_BASE_HEADERS['User-Agent']} EKCL/website/1"
            }
            r_api = session.post(api_url, json=payload, headers=api_headers, timeout=15)
            last_status_code = r_api.status_code

            if r_api.status_code == 200:
                data = r_api.json()
                return (data if isinstance(data, dict) else {}), None
            elif r_api.status_code in (401, 403, 419, 429, 500, 502, 503, 504) and attempt < 2:
                time.sleep(0.5 * (attempt + 1))
                continue
            else:
                return None, f"Ekart HTTP {r_api.status_code}"
        except Exception as e:
            last_err = e
            if attempt < 2:
                time.sleep(0.5 * (attempt + 1))
                continue
            return None, f"Ekart network error: {str(e)[:80]}"

    detail = f"Ekart HTTP {last_status_code}" if last_status_code else f"Ekart error: {str(last_err)[:80]}"
    return None, detail

def fetch_ekart_batch(awbs: list[str]) -> dict[str, dict]:
    """Fetch up to ~30 Ekart AWBs in a single POST /trackings/v2 request."""
    clean_list = [str(a).strip() for a in awbs if str(a).strip()]
    if not clean_list:
        return {}
    data, err_detail = _post_ekart_trackings(clean_list[0], clean_list)
    if data is None:
        return {
            a: {
                "status": "Retry Needed (Rate Limit)",
                "last_location": err_detail or "Ekart rate limit",
                "timestamp": "-",
                "screenshot": "-",
                "events": [],
                "retryable": True
            }
            for a in clean_list
        }
    return {a: _parse_ekart_shipment_info(data.get(a)) for a in clean_list}

def fetch_ekart(awb: str) -> dict:
    clean_awb = str(awb).strip()
    data, err_detail = _post_ekart_trackings(clean_awb, clean_awb)
    if data is None:
        return {
            "status": "Retry Needed (Rate Limit)",
            "last_location": err_detail or "Ekart rate limit",
            "timestamp": "-",
            "screenshot": "-",
            "events": [],
            "retryable": True
        }
    return _parse_ekart_shipment_info(data.get(clean_awb))

class EkartScraper(BaseScraper):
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
            screenshot_filename = f"{clean_awb}_Ekart.png"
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
                if any(x in url for x in ["google", "analytics", "doubleclick", "ads", "facebook", "clarity", "criteo"]):
                    await route.abort()
                    return
                await route.continue_()

            await page.route("**/*", filter_route)

            try:
                # 1. Primary: Official Ekart tracking portal
                await page.goto(f"https://www.ekartlogistics.com/ekartlogistics-web/shipmenttrack/{clean_awb}", wait_until="domcontentloaded", timeout=35000)
                # Wait for tracking details or status to be rendered
                for _ in range(25):
                    await asyncio.sleep(1.0)
                    content = await page.content()
                    if clean_awb in content and any(k in content for k in ["Tracking Details", "Status", "Delivered", "Picked", "Awaiting", "Shipment"]):
                        break
                # Zoom out Ekart page so full Tracking Details table fits on a single screen
                try:
                    await page.evaluate("""() => {
                        document.documentElement.style.zoom = '95%';
                        window.scrollTo(0, 0);
                    }""")
                except Exception:
                    pass
                await asyncio.sleep(0.8)
                await page.bring_to_front()
                await page.screenshot(path=screenshot_file, full_page=False)
                try:
                    from services.desktop_frame_service import DesktopFrameService
                    DesktopFrameService.apply_frame(
                        web_img_path=screenshot_file,
                        courier_name="Ekart",
                        awb=clean_awb,
                        tracking_url=f"https://www.ekartlogistics.com/ekartlogistics-web/shipmenttrack/{clean_awb}",
                        output_path=screenshot_file
                    )
                except Exception as fe:
                    print(f"[DesktopFrame] Ekart error: {fe}")
                try:
                    from services.drive_service import DriveService
                    return await DriveService.upload_and_cleanup(
                        image_path=screenshot_file,
                        courier_name="Ekart",
                        clean_awb=clean_awb,
                        fallback_relative_path=f"/static/screenshots/{screenshot_filename}"
                    )
                except Exception as de:
                    print(f"[Ekart] Drive upload note: {de}")
                    return f"/static/screenshots/{screenshot_filename}"
            except Exception as e_ek:
                print(f"[Ekart] Official screenshot error: {e_ek}, falling back to TrackCourier...")
                # 2. Fast reliable fallback
                await page.goto(f"https://trackcourier.io/track-and-trace/ekart-logistics/{clean_awb}", wait_until="domcontentloaded", timeout=12000)
                card = page.locator(".block.m-b-2, .card, body").first
                await card.screenshot(path=screenshot_file)
                try:
                    from services.desktop_frame_service import DesktopFrameService
                    DesktopFrameService.apply_frame(
                        web_img_path=screenshot_file,
                        courier_name="Ekart",
                        awb=clean_awb,
                        tracking_url=f"https://www.ekartlogistics.com/ekartlogistics-web/shipmenttrack/{clean_awb}",
                        output_path=screenshot_file
                    )
                except Exception:
                    pass
                try:
                    from services.drive_service import DriveService
                    return await DriveService.upload_and_cleanup(
                        image_path=screenshot_file,
                        courier_name="Ekart",
                        clean_awb=clean_awb,
                        fallback_relative_path=f"/static/screenshots/{screenshot_filename}"
                    )
                except Exception as de:
                    print(f"[Ekart] Drive fallback upload note: {de}")
                    return f"/static/screenshots/{screenshot_filename}"
        except Exception as e:
            print(f"[Ekart] Screenshot capture failed for {clean_awb}: {e}")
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
            res = await asyncio.to_thread(fetch_ekart, clean_awb)
            
            # If screenshot not requested, return immediately in super-fast mode (0.3s)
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


