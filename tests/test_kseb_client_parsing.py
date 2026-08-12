import httpx

from app.services.kseb_client import KSEBClient


def test_extract_okey_and_download_link():
    client = KSEBClient()
    html = '<form><input type="hidden" name="okey" value="abc123"></form><a href="bill.pdf">Download</a>'
    assert client._extract_okey(html) == "abc123"
    assert client._extract_download_link(html, "https://old.kseb.in/billview/index.php") == "https://old.kseb.in/billview/bill.pdf"


def test_classify_invalid_consumer_html():
    client = KSEBClient()
    response = httpx.Response(
        200,
        headers={"content-type": "text/html; charset=UTF-8"},
        content=b"<html><div>Error !</div><div>Invalid Consumer Number</div></html>",
        request=httpx.Request("POST", "https://old.kseb.in/billview/index.php"),
    )
    result = client._classify_primary_response(response)
    assert result.ok is False
    assert result.status == "Consumer Not Found"


def test_classify_pdf_response():
    client = KSEBClient()
    response = httpx.Response(
        200,
        headers={"content-type": "application/pdf"},
        content=b"%PDF-1.4\n...",
        request=httpx.Request("GET", "https://old.kseb.in/billview/x.pdf"),
    )
    result = client._classify_downloaded_document(response)
    assert result.ok is True
    assert result.extension == "pdf"
