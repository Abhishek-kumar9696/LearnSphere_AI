
import ipaddress
import socket
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup
from langchain_core.documents import Document


def validate_public_url(url: str) -> None:
    parsed = urlparse(url)

    if parsed.scheme not in {"http", "https"}:
        raise ValueError("Only HTTP and HTTPS URLs are supported.")

    hostname = parsed.hostname

    if not hostname:
        raise ValueError("Invalid URL.")

    if hostname.lower() in {"localhost", "localhost.localdomain"}:
        raise ValueError("Localhost URLs are not allowed.")

    try:
        ip = ipaddress.ip_address(hostname)

        if not ip.is_global:
            raise ValueError("Private IP addresses are not allowed.")

        return

    except ValueError:
        # Hostname is not an IP literal.
        pass

    try:
        addresses = socket.getaddrinfo(
            hostname,
            parsed.port or (443 if parsed.scheme == "https" else 80),
            type=socket.SOCK_STREAM,
        )
    except socket.gaierror as error:
        raise ValueError("Unable to resolve website hostname.") from error

    for address in addresses:
        resolved_ip = ipaddress.ip_address(address[4][0])

        if not resolved_ip.is_global:
            raise ValueError(
                "Website resolves to a private or non-public IP."
            )


def load_website(url: str) -> Document:
    url = url.strip()

    if not url:
        raise ValueError("Website URL cannot be empty.")

    headers = {
        "User-Agent": "PersonalizedRAGLearningAssistant/1.0"
    }

    current_url = url
    html = None

    for _ in range(4):
        validate_public_url(current_url)

        response = requests.get(
            current_url,
            headers=headers,
            timeout=(5, 20),
            allow_redirects=False,
            stream=True,
        )

        try:
            if response.status_code in {
                301, 302, 303, 307, 308
            }:
                location = response.headers.get("Location")

                if not location:
                    raise ValueError("Invalid redirect.")

                current_url = urljoin(current_url, location)
                continue

            response.raise_for_status()

            content_type = response.headers.get(
                "Content-Type", ""
            ).lower()

            if "text/html" not in content_type:
                raise ValueError("URL does not return HTML.")

            max_bytes = 5 * 1024 * 1024

            content_length = response.headers.get("Content-Length")

            if content_length and int(content_length) > max_bytes:
                raise ValueError("Webpage exceeds the size limit.")

            content = bytearray()

            for chunk in response.iter_content(chunk_size=8192):
                content.extend(chunk)

                if len(content) > max_bytes:
                    raise ValueError("Webpage exceeds the size limit.")

            html = content.decode(
                response.encoding or "utf-8",
                errors="replace",
            )

            break

        finally:
            response.close()

    if html is None:
        raise ValueError("Too many redirects.")

    soup = BeautifulSoup(html, "html.parser")

    for element in soup([
        "script",
        "style",
        "nav",
        "footer",
        "header",
        "aside",
        "form",
        "noscript",
    ]):
        element.decompose()

    title = (
        soup.title.get_text(strip=True)
        if soup.title
        else current_url
    )

    text = soup.get_text(separator="\n", strip=True)

    if not text:
        raise ValueError("No readable text found.")

    return Document(
        page_content=text,
        metadata={
            "source": current_url,
            "source_type": "website",
            "title": title,
            "page": 0,
        },
    )

