"""Ordinary webpage PDFs retain inert styles/images without browser networking."""

import base64
import io
from types import SimpleNamespace
from threading import Barrier
from urllib.error import HTTPError, URLError

from bs4 import BeautifulSoup
import pytest

import network_safety
import webpage_resources


PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aD1kAAAAASUVORK5CYII="
)


def test_inline_svg_css_urls_are_canonicalized_without_breaking_quotes():
    resources = webpage_resources._Resources(0, 0)
    svg = '<svg xmlns="http://www.w3.org/2000/svg"><path fill="red"/></svg>'
    css = r'.icon{background:url("data:image/svg+xml;utf8,<svg xmlns=\"http://www.w3.org/2000/svg\"><path fill=\"red\"/></svg>")}body{margin:0}'
    expected = 'data:image/svg+xml;base64,' + base64.b64encode(svg.encode()).decode()
    assert resources.css(css, 'https://example.com') == '.icon{background:url("' + expected + '")}body{margin:0}'


@pytest.fixture
def assets(monkeypatch):
    files, calls = {}, []

    def validate(url):
        return network_safety.validate_public_http_url(
            url, resolver=lambda *_args, **_kwargs: [(2, 1, 6, "", ("93.184.216.34", 443))]
        )

    def open_asset(request, *, timeout):
        url = request.full_url
        calls.append(url)
        mime, body, *redirect = files[url]
        response = io.BytesIO(body)
        response.headers = {"Content-Type": mime}
        response.geturl = lambda: redirect[0] if redirect else url
        return response

    monkeypatch.setattr(webpage_resources, "validate_public_http_url", validate)
    monkeypatch.setattr(webpage_resources, "open_public_http", open_asset)
    return SimpleNamespace(files=files, calls=calls)


def test_print_snapshot_keeps_styles_nested_fonts_and_lazy_images_offline(assets):
    assets.files.update({
        "https://example.test/css/site.css": ("text/css", b'@import "print.css" print; article {color: #123456}'),
        "https://example.test/css/print.css": ("text/css", b'@font-face {font-family: Article; src: url(../fonts/article.woff2)}'),
        "https://example.test/fonts/article.woff2": ("font/woff2", b"wOF2fixture"),
        "https://example.test/photo.png": ("image/png", PNG),
    })
    html = '''<html><head><link rel="stylesheet" href="/css/site.css" media="print"></head>
    <body><article>Article text<img data-src="/photo.png" src="placeholder.png"
    srcset="/large.png 2000w" loading="lazy"></article></body></html>'''

    result = webpage_resources.build_offline_webpage_html(html, "https://example.test/article")
    soup = BeautifulSoup(result, "html.parser")

    assert soup.article.get_text() == "Article text"
    assert soup.style["media"] == "print"
    assert "color: #123456" in soup.style.string
    imported = soup.style.string.split("data:text/css;base64,", 1)[1].split('"', 1)[0]
    imported_css = base64.b64decode(imported).decode()
    assert "data:font/woff2;base64," in imported_css
    assert soup.img["src"] == "data:image/png;base64," + base64.b64encode(PNG).decode()
    assert "srcset" not in soup.img.attrs
    assert "loading" not in soup.img.attrs
    assert "https://example.test/large.png" not in assets.calls


def test_asset_redirects_rebase_css_and_repeated_images_are_fetched_once(assets):
    assets.files.update({
        "https://example.test/style.css": ("text/css", b'body {background: url(photo.png)}', "https://cdn.test/assets/site.css"),
        "https://cdn.test/assets/photo.png": ("image/png", PNG),
    })
    html = '<link rel="stylesheet" href="/style.css"><img src="https://cdn.test/assets/photo.png"><img src="https://cdn.test/assets/photo.png">'

    soup = BeautifulSoup(webpage_resources.build_offline_webpage_html(html, "https://example.test/article"), "html.parser")

    assert "data:image/png;base64," in soup.style.string
    assert len(soup.find_all("img")) == 2
    assert soup.find_all("img")[0]["src"] == soup.find_all("img")[1]["src"]
    assert assets.calls.count("https://cdn.test/assets/photo.png") == 1


@pytest.mark.parametrize("layout", ["website", "article"])
def test_offline_pdf_recovers_medium_picture_when_primary_image_is_unavailable(assets, layout):
    from webpage_export import prepare_export_html

    url = "https://medium.com/@example/article"
    cdn = "https://miro.medium.com/v2/resize:fit:"
    preferred = cdn + "1155/1*fixture.png"
    webp = cdn + "640/format:webp/1*fixture.png"
    original = cdn + "640/1*fixture.png"
    assets.files[preferred] = ("text/html", b"Image unavailable")
    assets.files[webp] = ("text/html", b"Image variant unavailable")
    assets.files[original] = ("image/png", PNG)
    html = f"""<article><h1>Article</h1><figure><picture>
        <source type="image/webp" srcset="{webp} 640w">
        <source srcset="{original} 640w">
        <img src="{preferred}" width="700" height="400" loading="lazy" alt="Article diagram">
        </picture><figcaption>Diagram caption</figcaption></figure></article>"""

    prepared = prepare_export_html(html, url, style=layout)
    soup = BeautifulSoup(webpage_resources.build_offline_webpage_html(prepared, url), "html.parser")

    assert soup.img.get("src") == "data:image/png;base64," + base64.b64encode(PNG).decode()
    assert soup.img["alt"] == "Article diagram"
    assert soup.figcaption.get_text() == "Diagram caption"
    assert soup.source is None
    assert assets.calls == [preferred, webp, original]


def test_offline_snapshot_uses_guarded_srcset_fallback_for_an_image_without_src(assets):
    public = "https://example.test/diagram,a.png"
    assets.files[public] = ("image/png", PNG)
    html = f'<img srcset="file:///private/diagram.png 1x, http://127.0.0.1/diagram.png 2x, {public} 3x">'

    soup = BeautifulSoup(webpage_resources.build_offline_webpage_html(html, "https://example.test"), "html.parser")

    assert soup.img.get("src") == "data:image/png;base64," + base64.b64encode(PNG).decode()
    assert not soup.img.has_attr("srcset")
    assert assets.calls == [public]


@pytest.mark.parametrize("base, destination, metadata, label", [
    ("https://example.test/guide", "/docs/guide", 'aria-label="Open &lt;guide&gt;"', "Open <guide>"),
    ("https://example.test/guide", "/docs/guide", "", "docs / guide"),
    ("https://web.archive.org/web/20041122060700/http://example.test/article", "/docs/guide.php", "", "docs / guide"),
], ids=["accessible-label", "website-destination", "archive-destination"])
def test_unavailable_image_only_link_gets_a_visible_label(assets, base, destination, metadata, label):
    html = f'<a href="{destination}" {metadata}><img src="missing.jpg" alt="" width="131" height="20"></a>'
    snapshot = webpage_resources.build_offline_webpage_html(html, base)
    anchor = BeautifulSoup(snapshot, "html.parser").a

    assert anchor.get_text(strip=True) == label
    assert anchor["href"] == base.rsplit("/", 1)[0] + destination
    assert anchor.img is None
    assert assets.calls == [base.rsplit("/", 1)[0] + "/missing.jpg"]


def test_missing_image_replacement_preserves_existing_link_content(assets):
    assets.files["https://example.test/loaded.png"] = ("image/png", PNG)
    html = '''<a href="/loaded"><img src="loaded.png"></a>
    <a href="/text"><img src="missing.png">Read the guide</a>
    <a href="/vector"><img src="missing.png"><svg><path d="M0 0 L6 6"></path></svg></a>
    <a href="file:///private"><img src="missing.png"></a>'''
    snapshot = webpage_resources.build_offline_webpage_html(html, "https://example.test/")
    loaded, text, vector, invalid = BeautifulSoup(snapshot, "html.parser").find_all("a")

    assert loaded.img["src"].startswith("data:image/png;base64,")
    assert text.get_text(strip=True) == "Read the guide"
    assert vector.svg.path["d"] == "M0 0 L6 6"
    assert not invalid.has_attr("href") and not invalid.get_text(strip=True)


def test_snapshot_recovers_both_uses_of_a_diagram_after_a_refused_connection(assets, monkeypatch):
    source = "https://web.archive.org/web/20041122060700/http://example.test/article.html"
    diagram = "https://web.archive.org/web/20041122060700im_/http://example.test/diagram.gif"
    assets.files[diagram] = ("image/gif", b"GIF89a")
    open_asset = webpage_resources.open_public_http
    attempts = []

    def fetch(request, *, timeout):
        attempts.append(request.full_url)
        if len(attempts) == 1:
            raise URLError(ConnectionRefusedError("connection refused"))
        return open_asset(request, timeout=timeout)

    monkeypatch.setattr(webpage_resources, "open_public_http", fetch)
    html = f'<img src="{diagram}">' * 2
    snapshot = webpage_resources.build_offline_webpage_html(html, source)

    assert [img.get("src") for img in BeautifulSoup(snapshot, "html.parser").find_all("img")] == [
        "data:image/gif;base64,R0lGODlh",
    ] * 2
    assert attempts == [diagram, diagram]


@pytest.mark.parametrize("base", [
    "https://example.test",
    "https://web.archive.org/web/20041122060700/http://example.test",
], ids=["website", "archive"])
def test_snapshot_allows_a_slow_image_response(assets, monkeypatch, base):
    diagram = f"{base}/diagram.png"
    assets.files[diagram] = ("image/png", PNG)
    open_asset = webpage_resources.open_public_http

    def fetch(request, *, timeout):
        if timeout < 6:
            raise TimeoutError("slow image response")
        return open_asset(request, timeout=timeout)

    monkeypatch.setattr(webpage_resources, "open_public_http", fetch)
    monkeypatch.setattr(webpage_resources, "time", SimpleNamespace(monotonic=lambda: 0.0, sleep=lambda _delay: None))
    snapshot = webpage_resources.build_offline_webpage_html(f'<img src="{diagram}">', f"{base}/article.html")

    assert BeautifulSoup(snapshot, "html.parser").img.get("src") == "data:image/png;base64," + base64.b64encode(PNG).decode()


def test_snapshot_retries_an_image_when_the_connection_drops_during_the_body(assets, monkeypatch):
    url = "https://cdn.example.test/photo.png"
    assets.files[url] = ("image/png", PNG)
    open_asset = webpage_resources.open_public_http
    attempts = []

    class DroppedResponse(io.BytesIO):
        headers = {"Content-Type": "image/png"}

        def read1(self, size):
            if self.tell():
                raise ConnectionResetError("connection dropped mid-image")
            return super().read1(min(size, 16))

    def fetch(request, *, timeout):
        attempts.append(request.full_url)
        if len(attempts) == 1:
            return DroppedResponse(PNG)
        return open_asset(request, timeout=timeout)

    monkeypatch.setattr(webpage_resources, "open_public_http", fetch)
    snapshot = webpage_resources.build_offline_webpage_html(f'<img src="{url}">', "https://example.test/article.html")

    assert BeautifulSoup(snapshot, "html.parser").img.get("src") == "data:image/png;base64," + base64.b64encode(PNG).decode()
    assert attempts == [url, url]


@pytest.mark.parametrize("status, attempts_expected", [(None, 3), (429, 1)], ids=["refused", "rate-limited"])
def test_snapshot_keeps_article_when_an_image_download_stays_unavailable(assets, monkeypatch, status, attempts_expected):
    attempts = []

    def fetch(request, *, timeout):
        attempts.append(request.full_url)
        if status is not None:
            raise HTTPError(request.full_url, status, "Rate limited", {}, None)
        raise URLError(ConnectionRefusedError("connection refused"))

    monkeypatch.setattr(webpage_resources, "open_public_http", fetch)
    clock = SimpleNamespace(monotonic=lambda: 0.0, sleep=lambda _delay: None)
    monkeypatch.setattr(webpage_resources, "time", clock)
    snapshot = webpage_resources.build_offline_webpage_html(
        '<p>Geometry article</p><img src="diagram.gif">', "https://example.test/article.html",
    )
    soup = BeautifulSoup(snapshot, "html.parser")

    assert soup.p.get_text() == "Geometry article"
    assert not soup.img.get("src")
    assert attempts == ["https://example.test/diagram.gif"] * attempts_expected


@pytest.mark.parametrize("style", ["print", "website", "article"])
def test_wayback_snapshot_embeds_relative_root_relative_and_replayed_images(assets, style):
    from webpage_export import prepare_export_html

    replay = "https://web.archive.org/web/20041122060700"
    original = "http://math.example.test/articles/lemmas.html"
    source = f"{replay}/{original}"
    image_urls = {
        f"{replay}/http://math.example.test/articles/diagrams/lemmas.gif",
        f"{replay}/http://math.example.test/figures/triangle.gif",
        f"{replay}im_/http://math.example.test/archive/figure.gif",
    }
    assets.files.update(dict.fromkeys(image_urls, ("application/octet-stream", PNG)))
    html = '''<article><p>Follow the lemmas.</p><img src="diagrams/lemmas.gif">
    <img src="/figures/triangle.gif">
    <img src="/web/20041122060700im_/http://math.example.test/archive/figure.gif"></article>'''

    prepared = prepare_export_html(html, source, style=style)
    soup = BeautifulSoup(webpage_resources.build_offline_webpage_html(prepared, source), "html.parser")

    assert set(assets.calls) == image_urls
    assert [img.get("src") for img in soup.find_all("img")] == [
        "data:image/png;base64," + base64.b64encode(PNG).decode()
    ] * 3


def test_snapshot_removes_active_content_and_never_fetches_private_or_local_assets(assets):
    html = '''<base href="http://127.0.0.1/"><meta http-equiv="refresh" content="0;url=file:///secret">
    <script src="https://example.test/run.js"></script><iframe src="https://example.test/frame"></iframe>
    <object data="file:///secret"></object><p onclick="alert(1)">Keep this</p>
    <img src="http://127.0.0.1/private"><img src="file:///secret"><img src="https://user:pass@example.test/secret">
    <link rel="stylesheet" href="http://169.254.169.254/metadata">'''

    soup = BeautifulSoup(webpage_resources.build_offline_webpage_html(html, "https://example.test/article"), "html.parser")

    assert soup.p.get_text() == "Keep this"
    assert "onclick" not in soup.p.attrs
    assert not soup.find_all(["script", "iframe", "object", "base"])
    assert not soup.find("meta", attrs={"http-equiv": "refresh"})
    assert not any(img.get("src") for img in soup.find_all("img"))
    assert assets.calls == []
    assert "default-src 'none'" in soup.find("meta", attrs={"http-equiv": "Content-Security-Policy"})["content"]


def test_unavailable_wrong_mime_and_oversized_assets_do_not_drop_article_text(assets, monkeypatch):
    monkeypatch.setattr(webpage_resources, "MAX_RESOURCE_BYTES", 100)
    assets.files.update({
        "https://example.test/not-css": ("text/html", b"<script>bad</script>"),
        "https://example.test/large.png": ("image/png", PNG * 3),
    })
    html = '<link rel="stylesheet" href="/not-css"><p>Keep all article text</p><img src="/missing.png"><img src="/large.png">'

    soup = BeautifulSoup(webpage_resources.build_offline_webpage_html(html, "https://example.test/article"), "html.parser")

    assert soup.p.get_text() == "Keep all article text"
    assert not any(img.get("src") for img in soup.find_all("img"))
    assert "<script>" not in str(soup)


def test_asset_count_budget_and_recursive_import_cycles_are_bounded(assets, monkeypatch):
    monkeypatch.setattr(webpage_resources, "MAX_RESOURCES", 2)
    assets.files.update({
        "https://example.test/a.css": ("text/css", b'@import "a.css"; p {color: green}'),
        "https://example.test/a.png": ("image/png", PNG),
        "https://example.test/b.png": ("image/png", PNG),
    })

    result = webpage_resources.build_offline_webpage_html(
        '<link rel="stylesheet" href="a.css"><p>Text</p><img src="a.png"><img src="b.png">',
        "https://example.test/",
    )

    assert len(assets.calls) == 2
    assert assets.calls.count("https://example.test/a.css") == 1
    assert "color: green" in result


def test_total_asset_budget_is_enforced(assets, monkeypatch):
    monkeypatch.setattr(webpage_resources, "MAX_TOTAL_RESOURCE_BYTES", len(PNG))
    assets.files.update({
        "https://example.test/a.png": ("image/png", PNG),
        "https://example.test/b.png": ("image/png", PNG),
    })

    result = webpage_resources.build_offline_webpage_html(
        '<img src="a.png"><img src="b.png">', "https://example.test/"
    )

    soup = BeautifulSoup(result, "html.parser")
    assert sum(bool(img.get("src")) for img in soup.find_all("img")) == 1


def test_fonts_and_styles_take_priority_when_many_images_exhaust_asset_budget(assets, monkeypatch):
    monkeypatch.setattr(webpage_resources, "MAX_RESOURCES", 3)
    assets.files.update({
        "https://example.test/site.css": ("text/css", b'@font-face {font-family: Icons; src: url(icons.woff2)}'),
        "https://example.test/icons.woff2": ("font/woff2", b"wOF2fixture"),
        "https://example.test/a.png": ("image/png", PNG),
        "https://example.test/b.png": ("image/png", PNG),
    })

    result = webpage_resources.build_offline_webpage_html(
        '<link rel="stylesheet" href="site.css"><img src="a.png"><img src="b.png">',
        "https://example.test/",
    )

    assert "data:font/woff2;base64," in result
    assert len(assets.calls) == 3


def test_snapshot_fetches_large_diagrams_before_decorative_images_when_capacity_is_limited(assets, monkeypatch):
    monkeypatch.setattr(webpage_resources, "MAX_RESOURCES", 2)
    assets.files.update({
        "https://example.test/menu.gif": ("image/gif", b"GIF89a"),
        "https://example.test/first.gif": ("image/gif", b"GIF89a"),
        "https://example.test/second.gif": ("image/gif", b"GIF87a"),
    })
    html = '''<img src="menu.gif" width="131" height="20">
    <img src="first.gif" width="411" height="192">
    <img src="second.gif" width="340" height="397">'''
    snapshot = webpage_resources.build_offline_webpage_html(html, "https://example.test/")
    images = BeautifulSoup(snapshot, "html.parser").find_all("img")

    assert [image.get("src") for image in images] == [
        None, "data:image/gif;base64,R0lGODlh", "data:image/gif;base64,R0lGODdh",
    ]


@pytest.mark.parametrize("base", [
    "https://example.test",
    "https://web.archive.org/web/20041122060700/http://example.test",
], ids=["website", "archive"])
def test_snapshot_bounds_concurrent_image_downloads(assets, monkeypatch, base):
    source = f"{base}/article.html"
    files = [f"diagram-{i}.gif" for i in range(3)]
    for name in files:
        assets.files[f"{base}/{name}"] = ("image/gif", b"GIF89a")
    workers = []
    executor = webpage_resources.ThreadPoolExecutor

    def track_pool(*, max_workers, **kwargs):
        workers.append(max_workers)
        return executor(max_workers=max_workers, **kwargs)

    monkeypatch.setattr(webpage_resources, "ThreadPoolExecutor", track_pool)
    result = webpage_resources.build_offline_webpage_html(''.join(f'<img src="{name}">' for name in files), source)

    assert result.count("data:image/gif;base64,") == 3
    assert workers and max(workers) <= 2


def test_expansion_budget_stops_repeated_large_embeds_before_serializing(assets, monkeypatch):
    monkeypatch.setattr(webpage_resources, "MAX_SNAPSHOT_BYTES", 400)
    assets.files["https://example.test/a.png"] = ("image/png", PNG)
    html = '<img src="a.png">' * 4
    serialized = []
    original = BeautifulSoup.__str__
    monkeypatch.setattr(BeautifulSoup, "__str__", lambda soup: serialized.append(True) or original(soup))

    with pytest.raises(ValueError, match="snapshot exceeds"):
        webpage_resources.build_offline_webpage_html(html, "https://example.test/")

    assert serialized == []


def test_expired_capture_skips_optional_network_requests(assets):
    result = webpage_resources.build_offline_webpage_html(
        '<p>Article</p><img src="a.png">', "https://example.test/", timeout_sec=0,
    )

    assert "Article" in result
    assert assets.calls == []


def test_private_redirected_asset_is_discarded(assets):
    assets.files["https://example.test/a.png"] = ("image/png", PNG, "http://127.0.0.1/secret")

    result = webpage_resources.build_offline_webpage_html('<p>Article</p><img src="a.png">', "https://example.test/")

    assert "Article" in result
    assert not BeautifulSoup(result, "html.parser").img.get("src")


def test_independent_css_assets_download_concurrently(assets, monkeypatch):
    assets.files["https://example.test/site.css"] = (
        "text/css", b''.join(f'@font-face {{font-family: Font{i}; src: url(font{i}.woff2)}}'.encode() for i in range(3)),
    )
    for i in range(3):
        assets.files[f"https://example.test/font{i}.woff2"] = ("font/woff2", b"wOF2fixture")
    all_started = Barrier(3)
    original = webpage_resources.open_public_http

    def fetch(request, *, timeout):
        if request.full_url.endswith(".woff2"):
            all_started.wait(timeout=2)
        return original(request, timeout=timeout)

    monkeypatch.setattr(webpage_resources, "open_public_http", fetch)

    result = webpage_resources.build_offline_webpage_html('<link rel="stylesheet" href="site.css">', "https://example.test/")

    assert result.count("data:font/woff2;base64,") == 3


def test_css_escaped_font_url_with_fragment_remains_embedded_and_is_fetched_once(assets):
    assets.files["https://example.test/font.woff2"] = ("font/woff2", b"wOF2fixture")
    html = r'<style>@font-face {font-family: Icons; src: url("f\6f nt.woff2#icons")}</style>'

    result = webpage_resources.build_offline_webpage_html(html, "https://example.test/")

    assert "data:font/woff2;base64," in result
    assert assets.calls == ["https://example.test/font.woff2"]


def test_resource_stream_stops_when_capture_deadline_expires(assets, monkeypatch):
    clock = [0.0]
    monkeypatch.setattr(webpage_resources.time, "monotonic", lambda: clock[0])

    class SlowResponse(io.BytesIO):
        headers = {"Content-Type": "image/png"}

        def read(self, size=-1):
            clock[0] += 2.0
            return super().read(size)

        read1 = read

        def geturl(self):
            return "https://example.test/a.png"

    monkeypatch.setattr(webpage_resources, "open_public_http", lambda *_args, **_kwargs: SlowResponse(PNG))

    result = webpage_resources.build_offline_webpage_html(
        '<p>Article</p><img src="a.png">', "https://example.test/", timeout_sec=1,
    )

    assert "Article" in result
    assert not BeautifulSoup(result, "html.parser").img.get("src")
