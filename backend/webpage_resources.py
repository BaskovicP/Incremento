"""Bundle public webpage styles and images for an entirely offline PDF render."""

from __future__ import annotations

import base64
from concurrent.futures import ThreadPoolExecutor
from http.client import IncompleteRead
from itertools import islice
from posixpath import splitext
import re
from threading import Lock
import time
from urllib.parse import urldefrag, unquote, unquote_to_bytes, urljoin, urlsplit
from urllib.error import URLError
from urllib.request import Request

from bs4 import BeautifulSoup

try:
    from .content_safety import external_plain_text
    from .network_safety import open_public_http, read_response_limited, validate_public_http_url
except ImportError:
    from content_safety import external_plain_text
    from network_safety import open_public_http, read_response_limited, validate_public_http_url


MAX_RESOURCE_BYTES = 4 * 1024 * 1024
MAX_TOTAL_RESOURCE_BYTES = 32 * 1024 * 1024
MAX_RESOURCES = 256
MAX_CONCURRENT_IMAGE_DOWNLOADS = 2
MAX_SNAPSHOT_BYTES = 64 * 1024 * 1024
MAX_HTML_BYTES = 16 * 1024 * 1024
_MAX_IMAGE_CANDIDATES = 5
_SRCSET_URL = re.compile(r"[^,\t\n\f\r ][^\t\n\f\r ]*")
_MAX_CSS_DEPTH = 4
_CSS_STRING = r'''(?:"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')'''
_CSS_URL = rf'''url\(\s*(?:{_CSS_STRING}|[^)"']*)\s*\)'''
_CSS_RESOURCE = re.compile(
    rf'''(?P<import>@import\s+)(?P<target>{_CSS_URL}|{_CSS_STRING})|(?P<url>{_CSS_URL})''',
    re.IGNORECASE,
)
_CSS_ESCAPE = re.compile(r"\\([0-9a-fA-F]{1,6}\s?|\r\n|[\n\r\f]|.)", re.DOTALL)
_WAYBACK_REPLAY = re.compile(r"(https?://web\.archive\.org/web/[0-9]{1,14})(?:[a-z]+_)?/(https?://.+)", re.IGNORECASE)
_CSP = (
    "default-src 'none'; img-src data:; style-src 'unsafe-inline' data:; "
    "font-src data:; base-uri 'none'; form-action 'none'; frame-src 'none'"
)
_IMAGE_LINK_STYLE = (
    "display:inline-block;box-sizing:border-box;max-width:100%;overflow-wrap:anywhere;"
    "padding:1px 4px;background:#fff;color:#163b66;font:12px/1.2 sans-serif;text-decoration:underline"
)


def resolve_webpage_reference(reference: str, base_url: str) -> str:
    """Resolve relative URLs against a normal page or a Wayback replay."""
    reference = reference.strip()
    replay = _WAYBACK_REPLAY.fullmatch(base_url)
    if (replay and reference and not reference.startswith(("//", "#", "/web/", "/_static/"))
            and not urlsplit(reference).scheme):
        # Resolve the relative path inside the archived site. Joining against
        # the outer URL can drop the replay prefix or collapse the inner ://.
        prefix, original = replay.groups()
        return f"{prefix}/{urljoin(original, reference)}"
    return urljoin(base_url, reference)


def _css_target(token: str) -> str:
    if token[:4].casefold() == "url(":
        token = token[4:-1].strip()
    if token[:1] in {'"', "'"}:
        token = token[1:-1]

    def unescape(match):
        value = match.group(1)
        if value[:1] in "0123456789abcdefABCDEF":
            number = int(value.strip(), 16)
            return chr(number) if 0 < number <= 0x10FFFF else "\ufffd"
        return "" if value in {"\n", "\r", "\r\n", "\f"} else value

    return _CSS_ESCAPE.sub(unescape, token).strip()


def _binary_mime(raw: bytes) -> str:
    for signature, mime in (
        (b"\x89PNG\r\n\x1a\n", "image/png"), (b"\xff\xd8\xff", "image/jpeg"),
        (b"GIF87a", "image/gif"), (b"GIF89a", "image/gif"),
        (b"wOF2", "font/woff2"), (b"wOFF", "font/woff"),
        (b"OTTO", "font/otf"), (b"\x00\x01\x00\x00", "font/ttf"),
        (b"\x00\x00\x01\x00", "image/x-icon"),
    ):
        if raw.startswith(signature):
            return mime
    if raw.startswith(b"RIFF") and raw[8:12] == b"WEBP":
        return "image/webp"
    if raw[4:8] == b"ftyp" and raw[8:12] in {b"avif", b"avis"}:
        return "image/avif"
    return ""


def _resource_mime(content_type: str, raw: bytes) -> str:
    mime = content_type.split(";", 1)[0].strip().casefold()
    if mime == "text/css":
        return mime
    # SVG is inert in image context. The offline renderer also denies
    # scripts, embedded frames, remote references, and local file access.
    if mime == "image/svg+xml" and b"<svg" in raw[:4096].lower():
        return mime
    return _binary_mime(raw)


def _declared_image_area(image) -> int:
    width, height = (str(image.get(name, "")) for name in ("width", "height"))
    if all(0 < len(value) <= 5 and value.isascii() and value.isdecimal() for value in (width, height)):
        return int(width) * int(height)
    return 0


def _srcset_urls(srcset: str):
    offset = 0
    while match := _SRCSET_URL.search(srcset, offset):
        url = match.group()
        yield url.rstrip(",")
        if url.endswith(","):
            offset = match.end()
        else:
            # Commas within the URL token are part of the URL. Skip the
            # descriptors up to the separator before looking for another URL.
            separator = srcset.find(",", match.end())
            if separator < 0:
                break
            offset = separator + 1


def _image_references(image):
    for attr in ("data-src", "data-lazy-src", "src"):
        if reference := str(image.get(attr) or "").strip():
            yield reference
    if image.parent and image.parent.name == "picture":
        for source in reversed(image.find_previous_siblings("source")):
            srcset = str(source.get("data-srcset") or source.get("srcset") or "")
            # Leave room to try other formats if this source is unavailable.
            yield from islice(_srcset_urls(srcset), 2)
    for attr in ("data-srcset", "srcset"):
        yield from _srcset_urls(str(image.get(attr) or ""))


def _image_link_label(anchor, images, target: str) -> str:
    def clean(value) -> str:
        return " ".join(external_plain_text(value, max_chars=80).split())

    for value in (anchor.get("aria-label"), *(img.get("alt") for img in images),
                  anchor.get("title"), *(img.get("title") for img in images)):
        label = clean(value)
        if label:
            return label
    replay = _WAYBACK_REPLAY.fullmatch(target)
    try:
        parts = urlsplit(replay[2] if replay else target)
    except ValueError:
        return ""
    segments = parts.path.strip("/").rsplit("/", 2)[-2:]
    if segments[-1]:
        segments[-1] = splitext(segments[-1])[0]
        return clean(" / ".join(unquote(part).replace("_", " ").replace("-", " ") for part in segments))
    return clean(unquote(parts.fragment) or parts.hostname)


class _DeadlineResponse:
    def __init__(self, response, deadline: float):
        self.response = response
        self.headers = response.headers
        self.deadline = deadline

    def read(self, size: int) -> bytes:
        if time.monotonic() >= self.deadline:
            raise TimeoutError("Webpage resource capture timed out.")
        # HTTPResponse.read1 returns available bytes rather than waiting for a
        # whole chunk, so a trickling server cannot evade the shared deadline.
        reader = getattr(self.response, "read1", self.response.read)
        return reader(size)


def _read_webpage_resource(request: Request, deadline: float, open_http, *, max_bytes: int):
    """Retry the entire download on a temporary transport failure."""
    transient_errors = (ConnectionError, TimeoutError, IncompleteRead)
    for delay in (1.0, 3.0, None):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("Webpage resource capture timed out.")
        try:
            with open_http(request, timeout=min(10.0, remaining)) as response:
                raw = read_response_limited(
                    _DeadlineResponse(response, deadline), max_bytes=max_bytes, chunk_bytes=64 * 1024,
                )
                return raw, response.headers, response.geturl() or request.full_url
        except (OSError, IncompleteRead) as exc:
            reason = exc.reason if isinstance(exc, URLError) else exc
            if (delay is None or not isinstance(reason, transient_errors)
                    or deadline - time.monotonic() <= delay):
                raise
            time.sleep(delay)


class _Resources:
    def __init__(self, timeout_sec: float, html_bytes: int):
        self.deadline = time.monotonic() + max(0.0, float(timeout_sec))
        self.cache: dict[str, tuple[str, bytes, str] | None] = {}
        self.lock = Lock()
        self.total = 0
        self.output_bytes = html_bytes

    def claim_output(self, size: int) -> None:
        # Charge each use, including repeated images and recursively expanded CSS,
        # before constructing base64 strings or serializing the final DOM.
        self.output_bytes += size
        if self.output_bytes > MAX_SNAPSHOT_BYTES:
            raise ValueError("Webpage snapshot exceeds the size limit.")

    @staticmethod
    def absolute(reference: str, base_url: str) -> str:
        try:
            candidate = resolve_webpage_reference(str(reference or ""), base_url)
            return candidate if urlsplit(candidate).scheme.casefold() in {"http", "https"} else ""
        except ValueError:
            return ""

    def download(self, url: str) -> tuple[str, bytes, str] | None:
        cache_key = url
        with self.lock:
            if url in self.cache:
                return self.cache[url]
            if not url or len(self.cache) >= MAX_RESOURCES or self.total >= MAX_TOTAL_RESOURCE_BYTES:
                return None
            self.cache[url] = None
        if self.deadline <= time.monotonic():
            return None
        try:
            url = urldefrag(validate_public_http_url(url))[0]
            request = Request(url, headers={"User-Agent": "Incremento/1.0", "Accept": "text/css,image/*,font/*;q=0.9"})
            raw, headers, final_url = _read_webpage_resource(
                request, self.deadline, open_public_http, max_bytes=MAX_RESOURCE_BYTES,
            )
            mime = _resource_mime(str(headers.get("Content-Type") or ""), raw)
            final_url = validate_public_http_url(str(final_url))
            if not mime:
                return None
            with self.lock:
                if self.total + len(raw) > MAX_TOTAL_RESOURCE_BYTES:
                    return None
                self.total += len(raw)
                value = (mime, raw, final_url)
                self.cache[cache_key] = value
            return value
        except Exception:
            # An unavailable optional resource must not discard the article.
            return None

    def preload(self, references: list[str], *, max_workers: int = 8) -> None:
        remaining = MAX_RESOURCES - len(self.cache)
        unique = list(dict.fromkeys(url for url in references if url and url not in self.cache))[:remaining]
        if unique:
            with ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="incremento-assets") as pool:
                list(pool.map(self.download, unique))

    def preload_css(self, styles: list[tuple[str, str]]) -> None:
        """Fetch each CSS dependency level together before expanding imports."""
        seen: set[str] = set()
        for _depth in range(_MAX_CSS_DEPTH):
            references, imports = [], []
            for text, base_url in styles:
                for match in _CSS_RESOURCE.finditer(text):
                    token = match.group("target") if match.group("import") else match.group("url")
                    url = self.absolute(_css_target(token), base_url)
                    references.append(url)
                    if match.group("import") and url and url not in seen:
                        seen.add(url)
                        imports.append(url)
            self.preload(references)
            styles = []
            for url in imports:
                value = self.cache.get(url)
                if value and value[0] == "text/css":
                    styles.append((value[1].decode("utf-8-sig", errors="replace"), value[2]))
            if not styles:
                break

    def data_url(self, reference: str, base_url: str, *, css: bool = False, chain: tuple[str, ...] = (),
                 image_only: bool = False) -> str:
        reference = str(reference or "").strip()
        if reference.startswith("#"):
            return reference
        if reference.casefold().startswith("data:"):
            header = reference.split(",", 1)[0].casefold()
            if len(reference) <= MAX_RESOURCE_BYTES * 2 and (
                header.startswith(("data:image/", "data:font/")) or (css and header.startswith("data:text/css"))
            ):
                try:
                    encoded = unquote_to_bytes(reference.split(",", 1)[1])
                    raw = base64.b64decode(b"".join(encoded.split()), validate=True) if ";base64" in header else encoded
                except (ValueError, IndexError):
                    return ""
                if len(raw) > MAX_RESOURCE_BYTES:
                    return ""
                # A decoded SVG can contain quotes and parentheses. Canonical
                # base64 keeps embedding it in a CSS url() syntactically inert.
                prefix = header.split(";", 1)[0] + ";base64,"
                self.claim_output(len(prefix) + 4 * ((len(raw) + 2) // 3))
                return prefix + base64.b64encode(raw).decode("ascii")
            return ""
        url = self.absolute(reference, base_url)
        if url in chain or (css and len(chain) >= _MAX_CSS_DEPTH):
            return ""
        value = self.download(url)
        if value is None:
            return ""
        mime, raw, final_url = value
        if (mime == "text/css") != css or (image_only and not mime.startswith("image/")):
            return ""
        if css:
            raw = self.css(raw.decode("utf-8-sig", errors="replace"), final_url, chain + (url,)).encode("utf-8")
        prefix = f"data:{mime};base64,"
        self.claim_output(len(prefix) + 4 * ((len(raw) + 2) // 3))
        return prefix + base64.b64encode(raw).decode("ascii")

    def css(self, text: str, base_url: str, chain: tuple[str, ...] = ()) -> str:
        self.claim_output(len(text.encode("utf-8")) + text.count("<") * 3)

        def rewrite(match):
            imported = bool(match.group("import"))
            token = match.group("target") if imported else match.group("url")
            target = self.data_url(_css_target(token), base_url, css=imported, chain=chain)
            if imported:
                return f'@import url("{target}")'
            return f'url("{target}")'

        return _CSS_RESOURCE.sub(rewrite, text).replace("<", "\\3c ")


def _image_candidates(image, base_url: str):
    seen = set()
    for reference in _image_references(image):
        if not reference or reference.startswith("#"):
            continue
        url = reference if reference.lower().startswith("data:image/") else _Resources.absolute(reference, base_url)
        if url and url not in seen:
            seen.add(url)
            yield url


def _embed_images(images, resources: _Resources, base_url: str) -> None:
    # Give large illustrations a head start on icons. Download alternatives
    # only for images that still need a source, using the same shared budgets.
    pending = [(image, _image_candidates(image, base_url))
               for image in sorted(images, key=_declared_image_area, reverse=True)]
    embedded = {}
    for _ in range(_MAX_IMAGE_CANDIDATES):
        batch = [(image, candidates, url) for image, candidates in pending if (url := next(candidates, ""))]
        resources.preload([url for _, _, url in batch if not url.lower().startswith("data:")],
                          max_workers=MAX_CONCURRENT_IMAGE_DOWNLOADS)
        pending = []
        for image, candidates, url in batch:
            if source := resources.data_url(url, base_url, image_only=True):
                embedded[id(image)] = source
            else:
                pending.append((image, candidates))
        if not pending:
            break
    for image in images:
        for attr in ("src", "srcset", "sizes", "loading", "data-src", "data-srcset", "data-lazy-src"):
            image.attrs.pop(attr, None)
        if source := embedded.get(id(image)):
            image["src"] = source


def build_offline_webpage_html(html: str, base_url: str, *, timeout_sec: float = 30.0) -> str:
    """Capture bounded CSS, fonts, and images before an offline-only Qt render.

    Every request uses the public-network client, including CDN assets and CSS
    imports. Original site styles and print media rules remain in document order.
    """
    html_bytes = len(html.encode("utf-8"))
    if html_bytes > MAX_HTML_BYTES:
        raise ValueError("Webpage HTML exceeds the size limit.")
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup.find_all(["script", "iframe", "object", "embed", "base", "noscript", "template"]):
        tag.decompose()
    for meta in soup.find_all("meta"):
        if str(meta.get("http-equiv", "")).casefold() in {"refresh", "content-security-policy"} or meta.has_attr("charset"):
            meta.decompose()
    resources = _Resources(timeout_sec, html_bytes)
    stylesheets = [tag for tag in soup.find_all("link") if "stylesheet" in tag.get("rel", [])]
    images = soup.find_all("img")
    resources.preload([
        resources.absolute(str(tag.get("href") or ""), base_url) for tag in stylesheets
    ])
    css_sources = [(style.get_text(), base_url) for style in soup.find_all("style")]
    css_sources.extend((str(tag["style"]), base_url) for tag in soup.find_all(style=True))
    for link in stylesheets:
        value = resources.cache.get(resources.absolute(str(link.get("href") or ""), base_url))
        if value and value[0] == "text/css":
            css_sources.append((value[1].decode("utf-8-sig", errors="replace"), value[2]))
    resources.preload_css(css_sources)
    # Rewrite existing inline CSS before inserting the captured stylesheets.
    for style in soup.find_all("style"):
        style.string = resources.css(style.get_text(), base_url)
    for link in soup.find_all("link"):
        if link not in stylesheets:
            link.decompose()
            continue
        url = resources.absolute(str(link.get("href") or ""), base_url)
        value = resources.download(url)
        if not value or value[0] != "text/css":
            link.decompose()
            continue
        style = soup.new_tag("style")
        if link.get("media"):
            style["media"] = link["media"]
        style.string = resources.css(value[1].decode("utf-8-sig", errors="replace"), value[2], (url,))
        link.replace_with(style)
    for tag in soup.find_all(style=True):
        tag["style"] = resources.css(str(tag["style"]), base_url)
    _embed_images(images, resources, base_url)
    for source in soup.find_all("source"):
        source.decompose()  # <picture> falls back to its captured <img>.
    for tag in soup.find_all(True):
        for name in list(tag.attrs):
            if name.casefold().startswith("on") or name.casefold() in {"srcdoc", "nonce", "integrity", "autofocus"}:
                del tag.attrs[name]
        if tag.name == "a" and tag.get("href"):
            href = str(tag["href"])
            target = href if href.startswith("#") else resources.absolute(href, base_url)
            if target:
                tag["href"] = target
                if not tag.get_text(strip=True) and not tag.find(["svg", "canvas"]):
                    linked_images = tag.find_all("img")
                    if linked_images and not any(img.get("src") for img in linked_images):
                        label = _image_link_label(tag, linked_images, target)
                        if label:
                            fallback = soup.new_tag("span", style=_IMAGE_LINK_STYLE)
                            fallback.string = label
                            resources.claim_output(len(str(fallback).encode("utf-8")))
                            tag.clear()
                            tag.append(fallback)
            else:
                del tag.attrs["href"]
    if soup.html is None:
        root = soup.new_tag("html")
        body = soup.new_tag("body")
        for element in list(soup.contents):
            body.append(element.extract())
        root.append(body)
        soup.append(root)
    if soup.head is None:
        soup.html.insert(0, soup.new_tag("head"))
    charset = soup.new_tag("meta", charset="utf-8")
    csp = soup.new_tag("meta", attrs={"http-equiv": "Content-Security-Policy", "content": _CSP})
    soup.head.insert(0, csp)
    soup.head.insert(0, charset)
    result = str(soup)
    if len(result.encode("utf-8")) > MAX_SNAPSHOT_BYTES:
        raise ValueError("Webpage snapshot exceeds the size limit.")
    return result
