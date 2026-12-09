

import ipaddress
import socket
from urllib.parse import urljoin, urlparse, urldefrag, urlunparse
from collections import deque
from urllib.robotparser import RobotFileParser
import time

import requests
from bs4 import BeautifulSoup
from langchain_core.documents import Document


# --------------------------------------------------
# URL validation
# --------------------------------------------------

def validate_public_url(url: str) -> None:
    """
    Validate that a URL uses HTTP/HTTPS and resolves
    exclusively to public IP addresses.

    Note:
    This validation is useful for development, but
    production SSRF protection also requires network-level
    restrictions and redirect/DNS-rebinding protections.
    """
    try:
        parsed = urlparse(url)

        if parsed.scheme not in {"http", "https"}:
            raise ValueError(
                "Only HTTP and HTTPS URLs are supported."
            )

        if parsed.username or parsed.password:
            raise ValueError(
                "URLs containing credentials are not allowed."
            )

        hostname = parsed.hostname

        if not hostname:
            raise ValueError("Invalid URL: hostname is missing.")

        hostname = hostname.lower().rstrip(".")

        if hostname in {
            "localhost",
            "localhost.localdomain",
        }:
            raise ValueError(
                "Localhost URLs are not allowed."
            )

        # Validate port syntax and range.
        try:
            port = parsed.port
        except ValueError as error:
            raise ValueError("Invalid URL port.") from error

        port = port or (
            443 if parsed.scheme == "https" else 80
        )

        # If hostname is an IP literal, validate directly.
        try:
            ip = ipaddress.ip_address(hostname)

        except ValueError:
            # Hostname is a DNS name. Resolve it below.
            ip = None

        if ip is not None:
            if not ip.is_global:
                raise ValueError(
                    "Private or non-public IP addresses "
                    "are not allowed."
                )

            return

        # Resolve DNS hostname.
        try:
            addresses = socket.getaddrinfo(
                hostname,
                port,
                type=socket.SOCK_STREAM,
            )

        except socket.gaierror as error:
            raise ValueError(
                "Unable to resolve website hostname."
            ) from error

        if not addresses:
            raise ValueError(
                "Website hostname did not resolve."
            )

        # Reject the hostname if any resolved address
        # is private, loopback, reserved, or non-public.
        for address in addresses:
            resolved_ip = ipaddress.ip_address(
                address[4][0]
            )

            if not resolved_ip.is_global:
                raise ValueError(
                    "Website resolves to a private or "
                    "non-public IP address."
                )

    except ValueError:
        raise


# --------------------------------------------------
# Website loader
# --------------------------------------------------

def load_website(url: str) -> Document:
    """
    Download and extract readable text from one webpage.

    Returns:
        A LangChain Document containing webpage text
        and source metadata.
    """
    url = url.strip()

    if not url:
        raise ValueError(
            "Website URL cannot be empty."
        )

    # Validate initial URL.
    validate_public_url(url)

    headers = {
        "User-Agent": (
            "LearnSphereAI/1.0 "
            "(https://github.com/Abhishek-kumar9696/"
            "LearnSphere_AI)"
        ),
        "Accept": (
            "text/html,application/xhtml+xml"
        ),
    }

    current_url = url
    html = None

    max_redirects = 5
    max_bytes = 5 * 1024 * 1024

    with requests.Session() as session:

        for redirect_count in range(max_redirects + 1):

            # Validate every redirect destination.
            validate_public_url(current_url)

            try:
                response = session.get(
                    current_url,
                    headers=headers,
                    timeout=(5, 20),
                    allow_redirects=False,
                    stream=True,
                )

            except requests.exceptions.Timeout as error:
                raise ValueError(
                    "The website request timed out. "
                    "Try again later or use another website."
                ) from error

            except requests.exceptions.RequestException as error:
                raise ValueError(
                    f"Unable to connect to website: {error}"
                ) from error

            try:
                # --------------------------------------
                # Redirect handling
                # --------------------------------------

                if response.status_code in {
                    301,
                    302,
                    303,
                    307,
                    308,
                }:
                    if redirect_count >= max_redirects:
                        raise ValueError(
                            "Maximum redirect limit exceeded."
                        )

                    location = response.headers.get(
                        "Location"
                    )

                    if not location:
                        raise ValueError(
                            "Redirect response has no Location header."
                        )

                    current_url = urljoin(
                        current_url,
                        location,
                    )

                    continue

                # --------------------------------------
                # HTTP error handling
                # --------------------------------------

                if response.status_code == 403:
                    raise ValueError(
                        "This website is refusing automated "
                        "access (403 Forbidden). Check its "
                        "robots.txt and terms of use, or "
                        "try a website that permits crawling."
                    )

                if response.status_code == 429:
                    raise ValueError(
                        "The website is rate-limiting requests "
                        "(429 Too Many Requests). Retry later "
                        "according to its access policy."
                    )

                response.raise_for_status()

                # --------------------------------------
                # Content type validation
                # --------------------------------------

                content_type = response.headers.get(
                    "Content-Type",
                    "",
                ).lower()

                if "text/html" not in content_type:
                    raise ValueError(
                        "The URL does not return an HTML page."
                    )

                # --------------------------------------
                # Content size validation
                # --------------------------------------

                content_length = response.headers.get(
                    "Content-Length"
                )

                if content_length:
                    try:
                        content_length_value = int(
                            content_length
                        )
                    except ValueError:
                        content_length_value = None

                    if (
                        content_length_value is not None
                        and content_length_value > max_bytes
                    ):
                        raise ValueError(
                            "Webpage exceeds the 5 MB size limit."
                        )

                content = bytearray()

                for chunk in response.iter_content(
                    chunk_size=8192
                ):
                    if not chunk:
                        continue

                    content.extend(chunk)

                    if len(content) > max_bytes:
                        raise ValueError(
                            "Webpage exceeds the 5 MB size limit."
                        )

                # --------------------------------------
                # Decode HTML
                # --------------------------------------

                encoding = (
                    response.encoding
                    or response.apparent_encoding
                    or "utf-8"
                )

                html = content.decode(
                    encoding,
                    errors="replace",
                )

                break

            finally:
                response.close()

    if html is None:
        raise ValueError(
            "Unable to load webpage after redirects."
        )

    # --------------------------------------------------
    # Extract webpage text
    # --------------------------------------------------

    soup = BeautifulSoup(
        html,
        "html.parser",
    )

    # Remove non-content elements.
    for element in soup(
        [
            "script",
            "style",
            "nav",
            "footer",
            "header",
            "aside",
            "form",
            "noscript",
        ]
    ):
        element.decompose()

    title = (
        soup.title.get_text(strip=True)
        if soup.title
        else current_url
    )

    text = soup.get_text(
        separator="\n",
        strip=True,
    )

    if not text:
        raise ValueError(
            "No readable text found on the webpage."
        )

    # --------------------------------------------------
    # Return LangChain Document
    # --------------------------------------------------

    return Document(
        page_content=text,
        metadata={
            "source": current_url,
            "source_type": "website",
            "title": title,
            "page": 0,
        },
    )



# --------------------------------------------------
# Multi-page website crawler
# --------------------------------------------------

def _normalize_crawl_url(url: str) -> str:
    """Normalize a URL for duplicate detection."""
    url, _ = urldefrag(url)
    parsed = urlparse(url)

    scheme = parsed.scheme.lower()
    hostname = (parsed.hostname or "").lower().rstrip(".")
    path = parsed.path or "/"

    # Remove a trailing slash except for the root path.
    if path != "/":
        path = path.rstrip("/")

    # Remove common tracking parameters while preserving
    # meaningful query parameters.
    ignored = {
        "utm_source", "utm_medium", "utm_campaign",
        "utm_term", "utm_content", "fbclid", "gclid",
    }
    query_parts = [
        part for part in parsed.query.split("&")
        if part and part.split("=", 1)[0].lower() not in ignored
    ]

    netloc = hostname
    if parsed.port:
        default_port = (
            (scheme == "http" and parsed.port == 80)
            or (scheme == "https" and parsed.port == 443)
        )
        if not default_port:
            netloc = f"{hostname}:{parsed.port}"

    return urlunparse((
        scheme,
        netloc,
        path,
        "",
        "&".join(query_parts),
        "",
    ))


def _topic_score(url: str, anchor_text: str, topic: str) -> int:
    """Give topic-related links a higher crawl priority."""
    if not topic.strip():
        return 0

    terms = [
        term.lower()
        for term in topic.split()
        if len(term) > 2
    ]

    haystack = f"{url} {anchor_text}".lower()

    score = 0
    for term in terms:
        if term in haystack:
            score += 3

    # Exact phrase match is a stronger signal.
    if topic.lower() in haystack:
        score += 8

    return score


def _read_robots_rules(root_url: str, user_agent: str):
    """Read robots.txt; if unavailable, proceed conservatively."""
    robots_url = urljoin(root_url, "/robots.txt")
    parser = RobotFileParser()
    parser.set_url(robots_url)

    try:
        validate_public_url(robots_url)
        response = requests.get(
            robots_url,
            headers={"User-Agent": user_agent},
            timeout=(5, 10),
            allow_redirects=False,
        )

        # Do not follow an unvalidated robots.txt redirect.
        if response.status_code == 200:
            parser.parse(response.text.splitlines())
        elif response.status_code in {401, 403}:
            # If robots.txt explicitly blocks access, do not crawl.
            parser.parse(["User-agent: *", "Disallow: /"])
        else:
            # Missing/unavailable robots.txt: empty rules.
            parser.parse([])
    except requests.RequestException:
        parser.parse([])
    except ValueError:
        parser.parse(["User-agent: *", "Disallow: /"])
    finally:
        try:
            response.close()
        except (NameError, UnboundLocalError):
            pass

    return parser


def crawl_website(
    url: str,
    topic: str = "",
    max_pages: int = 20,
    max_depth: int = 2,
) -> list[Document]:
    """
    Crawl relevant HTML pages from one website.

    Args:
        url: Starting website URL.
        topic: Topic used to prioritize relevant links.
        max_pages: Maximum number of pages to index.
        max_depth: Maximum link depth from the starting URL.

    Returns:
        A list of LangChain Documents, one per successfully
        extracted page.
    """
    url = url.strip()

    if not url:
        raise ValueError("Website URL cannot be empty.")

    if not isinstance(max_pages, int) or not 1 <= max_pages <= 100:
        raise ValueError("max_pages must be between 1 and 100.")

    if not isinstance(max_depth, int) or not 0 <= max_depth <= 5:
        raise ValueError("max_depth must be between 0 and 5.")

    validate_public_url(url)

    root_parsed = urlparse(url)
    root_host = (root_parsed.hostname or "").lower().rstrip(".")
    root_url = f"{root_parsed.scheme}://{root_parsed.netloc}/"

    user_agent = (
        "LearnSphereAI/1.0 "
        "(https://github.com/Abhishek-kumar9696/LearnSphere_AI)"
    )
    headers = {
        "User-Agent": user_agent,
        "Accept": "text/html,application/xhtml+xml",
    }

    robots = _read_robots_rules(root_url, user_agent)

    # BFS queue. At each depth, topic-relevant candidates are
    # sorted first; this keeps crawling bounded and useful.
    queue = deque([(url, 0, "")])
    visited: set[str] = set()
    documents: list[Document] = []
    max_bytes = 5 * 1024 * 1024
    request_delay = 0.5

    with requests.Session() as session:
        session.headers.update(headers)

        while queue and len(documents) < max_pages:
            current_url, depth, incoming_anchor = queue.popleft()
            normalized = _normalize_crawl_url(current_url)

            if normalized in visited:
                continue
            visited.add(normalized)

            parsed = urlparse(current_url)
            if (
                parsed.scheme not in {"http", "https"}
                or (parsed.hostname or "").lower().rstrip(".") != root_host
            ):
                continue

            if not robots.can_fetch(user_agent, current_url):
                continue

            # Validate each URL before making a request.
            try:
                validate_public_url(current_url)
            except ValueError as error:
                print(f"Skipping unsafe URL {current_url}: {error}")
                continue

            response = None
            final_url = current_url

            try:
                # Handle redirects manually so each target is validated.
                for redirect_count in range(6):
                    response = session.get(
                        final_url,
                        timeout=(5, 20),
                        allow_redirects=False,
                        stream=True,
                    )

                    if response.status_code in {301, 302, 303, 307, 308}:
                        location = response.headers.get("Location")
                        response.close()

                        if not location or redirect_count == 5:
                            raise ValueError("Invalid or excessive redirects.")

                        final_url = urljoin(final_url, location)
                        validate_public_url(final_url)

                        redirect_host = (
                            urlparse(final_url).hostname or ""
                        ).lower().rstrip(".")

                        if redirect_host != root_host:
                            raise ValueError(
                                "Redirect leaves the starting hostname."
                            )
                        continue

                    if response.status_code == 403:
                        print(f"Access denied (403): {final_url}")
                        break

                    if response.status_code == 429:
                        print(f"Rate limited (429): {final_url}")
                        break

                    response.raise_for_status()

                    content_type = response.headers.get(
                        "Content-Type", ""
                    ).lower()

                    if "text/html" not in content_type:
                        break

                    content_length = response.headers.get("Content-Length")
                    if content_length:
                        try:
                            if int(content_length) > max_bytes:
                                print(f"Skipping oversized page: {final_url}")
                                break
                        except ValueError:
                            pass

                    body = bytearray()
                    for chunk in response.iter_content(chunk_size=8192):
                        if not chunk:
                            continue
                        body.extend(chunk)
                        if len(body) > max_bytes:
                            raise ValueError("Page exceeds 5 MB limit.")

                    encoding = (
                        response.encoding
                        or response.apparent_encoding
                        or "utf-8"
                    )
                    html = body.decode(encoding, errors="replace")
                    break
                else:
                    html = ""

                # If request was not a successful HTML response.
                if (
                    response is None
                    or response.status_code >= 400
                    or "text/html" not in response.headers.get(
                        "Content-Type", ""
                    ).lower()
                ):
                    continue

                soup = BeautifulSoup(html, "html.parser")

                title = (
                    soup.title.get_text(" ", strip=True)
                    if soup.title
                    else final_url
                )

                discovered = []
                if depth < max_depth:
                    for anchor in soup.find_all("a", href=True):
                        href = anchor.get("href", "").strip()

                        if not href or href.startswith(
                            ("mailto:", "tel:", "javascript:", "data:")
                        ):
                            continue

                        candidate = _normalize_crawl_url(
                            urljoin(final_url, href)
                        )
                        candidate_parsed = urlparse(candidate)

                        if (
                            candidate_parsed.scheme not in {"http", "https"}
                            or (
                                candidate_parsed.hostname or ""
                            ).lower().rstrip(".") != root_host
                            or candidate in visited
                        ):
                            continue

                        anchor_text = anchor.get_text(" ", strip=True)
                        score = _topic_score(
                            candidate, anchor_text, topic
                        )
                        discovered.append(
                            (score, candidate, anchor_text)
                        )

                for element in soup([
                    "script", "style", "nav", "footer", "header",
                    "aside", "form", "noscript",
                ]):
                    element.decompose()

                page_text = soup.get_text(
                    separator="\n",
                    strip=True,
                )

                if page_text:
                    documents.append(
                        Document(
                            page_content=page_text,
                            metadata={
                                "source": final_url,
                                "source_type": "website",
                                "title": title,
                                "root_url": url,
                                "topic": topic,
                                "crawl_depth": depth,
                            },
                        )
                    )

                # Prioritize topic-related links, while still
                # exploring other internal links afterward.
                discovered.sort(key=lambda item: item[0], reverse=True)
                for _, candidate, anchor_text in discovered:
                    if candidate not in visited:
                        queue.append(
                            (candidate, depth + 1, anchor_text)
                        )

                time.sleep(request_delay)

            except (requests.RequestException, ValueError) as error:
                print(f"Crawl failed for {current_url}: {error}")

            finally:
                if response is not None:
                    response.close()

    if not documents:
        raise ValueError(
            "No pages could be crawled. Check the URL, robots.txt, "
            "website access policy, or try a directly accessible article URL."
        )

    return documents
