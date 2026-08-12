import asyncio
from dataclasses import dataclass
from urllib.parse import urljoin

import httpx
from bs4 import BeautifulSoup

from app.config import settings


@dataclass
class KSEBResult:
    ok: bool
    status: str
    error: str = ""
    content: bytes = b""
    extension: str = ""


class KSEBClient:
    """Placeholder KSEB client.

    This module will be wired to verified KSEB request mechanics in Phase 1/2.
    """

    async def fetch_latest_bill(self, consumer_number: str, mobile_number: str) -> KSEBResult:
        if settings.kseb_mode.lower() == "mock":
            return self._fetch_mock_bill(consumer_number, mobile_number)

        return await self._fetch_live_with_retry(consumer_number, mobile_number)

    async def _fetch_live_with_retry(self, consumer_number: str, mobile_number: str) -> KSEBResult:
        if not settings.kseb_billview_url.strip():
            return KSEBResult(ok=False, status="Configuration Error", error="KSEB_BILLVIEW_URL is not configured")

        attempts = settings.retry_count + 1
        last_result = KSEBResult(ok=False, status="Failed", error="Unknown error")

        for attempt in range(1, attempts + 1):
            try:
                result = await self._fetch_live_once(consumer_number, mobile_number)
                if result.ok:
                    return result
                if not self._is_retryable_result(result):
                    return result
                last_result = result
            except (httpx.TimeoutException, httpx.ConnectError, httpx.NetworkError) as exc:
                last_result = KSEBResult(ok=False, status="Network Error", error=str(exc))
            except Exception as exc:
                return KSEBResult(ok=False, status="Unexpected Error", error=str(exc))

            if attempt < attempts:
                delay = settings.retry_base_delay_seconds * (2 ** (attempt - 1))
                await asyncio.sleep(delay)

        return last_result

    async def _fetch_live_once(self, consumer_number: str, mobile_number: str) -> KSEBResult:
        headers = self._common_headers()
        timeout = httpx.Timeout(settings.request_timeout_seconds)

        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True, verify=settings.kseb_tls_verify) as client:
            form_response = await client.get(settings.kseb_billview_url, headers=headers)
            gate_result = self._classify_http_status(form_response.status_code)
            if gate_result:
                return gate_result

            okey = self._extract_okey(form_response.text)
            if not okey:
                return KSEBResult(ok=False, status="Unexpected Response", error="Missing form token (okey)")

            payload = {
                "consumerno": consumer_number,
                "regmobno": mobile_number,
                "okey": okey,
                "b_submit_0": "View Bill",
            }
            post_headers = {**headers, "Origin": "https://old.kseb.in", "Referer": settings.kseb_referer_url}
            response = await client.post(settings.kseb_billview_url, data=payload, headers=post_headers)

            gate_result = self._classify_http_status(response.status_code)
            if gate_result:
                return gate_result

            primary_result = self._classify_primary_response(response)
            if primary_result.ok or primary_result.status != "Needs Secondary Download":
                return primary_result

            link = self._extract_download_link(response.text, str(response.url))
            if not link:
                return KSEBResult(ok=False, status="Unexpected Response", error="Download link was expected but not found")

            file_response = await client.get(link, headers=headers)
            gate_result = self._classify_http_status(file_response.status_code)
            if gate_result:
                return gate_result

            return self._classify_downloaded_document(file_response)

    def _common_headers(self) -> dict[str, str]:
        headers = {
            "User-Agent": settings.kseb_user_agent,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        }
        if settings.kseb_referer_url:
            headers["Referer"] = settings.kseb_referer_url
        return headers

    def _extract_okey(self, html: str) -> str:
        soup = BeautifulSoup(html, "html.parser")
        inp = soup.find("input", {"name": "okey"})
        return (inp.get("value") if inp else "") or ""

    def _extract_download_link(self, html: str, base_url: str) -> str:
        soup = BeautifulSoup(html, "html.parser")
        for anchor in soup.find_all("a", href=True):
            href = anchor.get("href", "")
            lower = href.lower()
            if ".pdf" in lower or "download" in lower:
                return urljoin(base_url, href)
        return ""

    def _classify_http_status(self, status_code: int) -> KSEBResult | None:
        if status_code == 429:
            return KSEBResult(ok=False, status="Rate Limited", error="HTTP 429")
        if status_code in {500, 502, 503, 504}:
            return KSEBResult(ok=False, status="KSEB Server Error", error=f"HTTP {status_code}")
        if status_code >= 400:
            return KSEBResult(ok=False, status="Unexpected Response", error=f"HTTP {status_code}")
        return None

    def _classify_primary_response(self, response: httpx.Response) -> KSEBResult:
        content = response.content
        content_type = response.headers.get("content-type", "")

        if content.startswith(b"%PDF"):
            return KSEBResult(ok=True, status="Success", content=content, extension="pdf")

        if "text/html" in content_type.lower() or content.lstrip().startswith(b"<"):
            text = response.text.lower()
            if "captcha" in text or "recaptcha" in text:
                return KSEBResult(ok=False, status="Blocked by CAPTCHA", error="CAPTCHA page detected")
            if "invalid consumer number" in text:
                return KSEBResult(ok=False, status="Consumer Not Found", error="Invalid consumer number")
            if "error !" in text and "invalid" in text:
                return KSEBResult(ok=False, status="Consumer Not Found", error="Consumer details invalid")
            if ".pdf" in text or "download" in text:
                return KSEBResult(ok=False, status="Needs Secondary Download", error="Document link detected")

            # If a bill is rendered as HTML, return it as-is.
            if "view your latest electricity bill" not in text:
                return KSEBResult(ok=True, status="Success", content=content, extension="html")

            return KSEBResult(ok=False, status="Unexpected Response", error="Form page returned without bill data")

        return KSEBResult(ok=False, status="Unexpected Response", error="Unsupported content returned")

    def _classify_downloaded_document(self, response: httpx.Response) -> KSEBResult:
        content = response.content
        content_type = response.headers.get("content-type", "").lower()
        if content.startswith(b"%PDF") or "application/pdf" in content_type:
            return KSEBResult(ok=True, status="Success", content=content, extension="pdf")
        if "text/html" in content_type:
            text = response.text.lower()
            if "captcha" in text:
                return KSEBResult(ok=False, status="Blocked by CAPTCHA", error="CAPTCHA page detected")
            return KSEBResult(ok=True, status="Success", content=response.content, extension="html")
        return KSEBResult(ok=True, status="Success", content=response.content, extension="bin")

    def _is_retryable_result(self, result: KSEBResult) -> bool:
        return result.status in {
            "Network Error",
            "Rate Limited",
            "KSEB Server Error",
        }

    def _fetch_mock_bill(self, consumer_number: str, mobile_number: str) -> KSEBResult:
        if not consumer_number.strip():
            return KSEBResult(ok=False, status="Invalid Input", error="Consumer number is missing")
        if not mobile_number.strip():
            return KSEBResult(ok=False, status="Invalid Input", error="Mobile number is missing")
        if consumer_number.endswith("9"):
            return KSEBResult(ok=False, status="Consumer Not Found", error="Consumer not found")

        pdf = (
            b"%PDF-1.4\n"
            b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
            b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n"
            b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 200] >>\nendobj\n"
            b"trailer\n<< /Root 1 0 R >>\n%%EOF\n"
        )
        return KSEBResult(ok=True, status="Success", content=pdf, extension="pdf")
