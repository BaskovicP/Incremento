"""Freeze webpage MathJax as native MathML for offline readers and printing."""

from functools import cache
from importlib.resources import files
import re

from bs4 import BeautifulSoup, NavigableString


_MAX_TEX_CHARS = 4096
_MAX_FORMULAS = 512
_MAX_MATHML_CHARS = 32 * 1024
_MAX_MATHML_NODES = 1024
_MATHML_NS = "http://www.w3.org/1998/Math/MathML"
_MATHML_TAGS = frozenset("""
    math mrow mi mn mo mtext mspace ms mfrac msqrt mroot mstyle
    msub msup msubsup mmultiscripts mprescripts none munder mover munderover
    mpadded mphantom menclose mfenced mtable mtr mlabeledtr mtd
""".split())
_MATHML_ATTRIBUTES = frozenset("""
    accent accentunder align bevelled columnalign columnlines columnspacing
    columnspan depth display displaystyle fence form frame height largeop
    linethickness lspace mathsize mathvariant maxsize minsize movablelimits
    notation rowalign rowlines rowspacing rowspan rspace scriptlevel separator
    stretchy symmetric voffset width
""".split())
_SKIP_TAGS = frozenset("""
    head title script style code pre kbd samp textarea select noscript template
    math svg mjx-container mjx-assistive-mml
""".split())
_DELIMITER = re.compile(r"\\(?:\\|[()\[\]$])|\$\$")
_OPENERS = {r"\(": r"\)", r"\[": r"\]", "$$": "$$"}
_TEX_SCRIPT = re.compile(r"^math/tex(?:\s*;|$)", re.IGNORECASE)

# The MathJax bundle belongs to Anki. Use its TeX input directly without
# starting a document, loading packages on demand, or exposing host objects.
_MATHJAX_SETUP = """
var window = this;
var document = {getElementById() { return null; }, getElementsByTagName() { return []; }};
var MathJax = {startup: {typeset: false, ready() {}}, loader: {load: []}};
"""
_COMPILE_TEX = """
(function(tex, display) {
    const mj = MathJax._;
    const input = new mj.input.tex_ts.TeX({
        packages: ['base', 'ams'], maxBuffer: 4096, maxMacros: 100,
        formatError(_jax, error) { throw error; }
    });
    const tree = mj.core.MmlTree;
    const factory = new tree.MmlFactory.MmlFactory();
    input.setMmlFactory(factory);
    const item = new mj.core.MathItem.AbstractMathItem(tex, input, display);
    return new tree.SerializedMmlVisitor.SerializedMmlVisitor(factory).visitTree(input.compile(item, {}));
})
"""


@cache
def _anki_mathjax_source() -> str:
    try:
        return files("_aqt").joinpath("data", "web", "js", "vendor", "mathjax", "tex-chtml-full.js").read_text(encoding="utf-8")
    except (ImportError, OSError):
        return ""


def _tex_compiler():
    try:
        from PyQt6.QtCore import QCoreApplication
        from PyQt6.QtQml import QJSEngine, QJSValue
    except ImportError:
        # The optional Chromium capture worker can also process captured MathML.
        return None

    source = _anki_mathjax_source()
    if not source or QCoreApplication.instance() is None:
        return None
    engine = QJSEngine()
    engine.evaluate(_MATHJAX_SETUP)
    if engine.evaluate(source, "tex-chtml-full.js").isError():
        return None
    compile_tex = engine.evaluate(_COMPILE_TEX)
    if not compile_tex.isCallable():
        return None
    engine.globalObject().setProperty("compileIncrementoMath", compile_tex)

    def convert(tex, display):
        result = engine.globalObject().property("compileIncrementoMath").call([QJSValue(tex), QJSValue(display)])
        return result.toString() if result.isString() else ""

    return convert


def _safe_math(soup, source, display):
    """Copy presentation MathML only, including for math supplied by the page."""
    if source is None or source.name != "math":
        return None
    math = soup.new_tag("math", xmlns=_MATHML_NS)
    if display:
        math["display"] = "block"
    stack = [(source, math)]
    count = size = 0
    while stack:
        original, clean = stack.pop()
        for key in original.attrs.keys() & _MATHML_ATTRIBUTES:
            value = str(original[key])
            if len(value) <= 128 and key != "display":
                clean[key] = value
        for child in original.children:
            count += 1
            if count > _MAX_MATHML_NODES:
                return None
            if type(child) is NavigableString:
                if child.strip() or clean.name in {"mtext", "ms"}:
                    size += len(child)
                    if size > _MAX_MATHML_CHARS:
                        return None
                    clean.append(NavigableString(child))
            elif child.name in _MATHML_TAGS:
                node = soup.new_tag(child.name)
                clean.append(node)
                stack.append((child, node))
            elif child.name == "semantics":
                # Take the presentation branch, not the optional annotations.
                presentation = child.find(recursive=False)
                if presentation is not None and presentation.name in _MATHML_TAGS:
                    node = soup.new_tag(presentation.name)
                    clean.append(node)
                    stack.append((presentation, node))
    return math if math.find(True) else None


def _tex_spans(text):
    opening = None
    for token in _DELIMITER.finditer(text):
        value = token.group()
        if opening is not None and value == _OPENERS[opening.group()]:
            if 0 < token.start() - opening.end() <= _MAX_TEX_CHARS:
                yield opening.start(), token.end(), text[opening.end():token.start()], value != r"\)"
            opening = None
        elif value in _OPENERS:
            opening = token


def _tex_text_nodes(soup):
    for node in soup.find_all(string=True):
        if type(node) is not NavigableString or not any(opener in node for opener in _OPENERS):
            continue
        if not any(parent.name in _SKIP_TAGS for parent in node.parents):
            yield node


def has_unrendered_webpage_math(html: str) -> bool:
    """Decide whether Chromium's captured page still needs offline typesetting."""
    if not any(opener in html for opener in _OPENERS) and "math/tex" not in html.lower():
        return False
    soup = BeautifulSoup(html, "html.parser")
    return bool(soup.find("script", type=_TEX_SCRIPT) or any(
        next(_tex_spans(node), None) is not None for node in _tex_text_nodes(soup)
    ))


def freeze_webpage_math(soup):
    compiler = None
    initialized = False
    converted = {}
    remaining = _MAX_FORMULAS

    def math_from_tex(tex, display):
        nonlocal compiler, initialized, remaining
        tex = tex.strip()
        if not tex or len(tex) > _MAX_TEX_CHARS or remaining <= 0:
            return None
        remaining -= 1
        if not initialized:
            initialized = True
            compiler = _tex_compiler()
        if compiler is None:
            return None
        key = (tex, display)
        if key not in converted:
            output = compiler(tex, display)
            converted[key] = (BeautifulSoup(output, "html.parser").math
                              if 0 < len(output) <= _MAX_MATHML_CHARS else None)
        math = _safe_math(soup, converted[key], display)
        if math is not None:
            math["data-incremento-tex"] = tex
        return math

    for container in soup.find_all("mjx-container"):
        if remaining <= 0:
            return
        source = container.select_one("mjx-assistive-mml > math")
        if source is None:
            continue
        remaining -= 1
        math = _safe_math(soup, source, container.get("display") == "true" or source.get("display") == "block")
        if math is not None:
            container.replace_with(math)

    _replace_tex_scripts(soup, math_from_tex)

    for node in _tex_text_nodes(soup):
        if remaining <= 0:
            return
        last = 0
        pieces = []
        for start, end, tex, display in _tex_spans(node):
            math = math_from_tex(tex, display)
            if math is not None:
                pieces.extend((node[last:start], math))
                last = end
            if remaining <= 0:
                break
        if pieces:
            node.replace_with(*pieces, node[last:])


def _replace_tex_scripts(soup, render):
    for script in soup.find_all("script", type=_TEX_SCRIPT):
        math = render(script.string or "", bool(re.search(r"\bmode\s*=\s*display\b", script["type"], re.IGNORECASE)))
        if math is None:
            continue
        for previous in script.previous_siblings:
            if type(previous) is NavigableString and not previous.strip():
                continue
            if {"MathJax_Preview", "MathJax_Display", "MathJax", "MathJax_SVG_Display", "MathJax_SVG",
                "MathJax_CHTML_Display", "MathJax_CHTML"} & set(getattr(previous, "attrs", {}).get("class", [])):
                previous.extract()
                continue
            break
        script.replace_with(math)


def preserve_markdown_tex_scripts(html: str) -> str:
    """Keep legacy MathJax source as plain text before Markdown drops scripts."""
    if "math/tex" not in html.lower():
        return html
    soup = BeautifulSoup(html, "html.parser")

    def delimit(tex, display):
        tex = tex.strip()
        if not tex or len(tex) > _MAX_TEX_CHARS:
            return None
        return NavigableString(r"\[" + tex + r"\]" if display else r"\(" + tex + r"\)")

    _replace_tex_scripts(soup, delimit)
    return str(soup)


@cache
def annotation_math_script() -> str:
    """Install a lazy, offline TeX compiler in the local PDF viewer only."""
    import json

    source = _anki_mathjax_source()
    if not source:
        return "void 0;"
    # Keep MathJax startup isolated from the reader DOM and its bridge.
    return """
    (() => {
        let compile;
        function initialize() {
    """ + _MATHJAX_SETUP + """
            const globalThis = window;
            window.document = document;
            document.documentElement = {querySelectorAll() { return []; }};
            Object.defineProperty(window, 'MathJax', {
                get: () => MathJax, set: value => { MathJax = value; }
            });
    """ + source + "\n;return " + _COMPILE_TEX.strip() + """
        }
        const tags = new Set(""" + json.dumps(sorted(_MATHML_TAGS | {"math"})) + """);
        const attrs = new Set(""" + json.dumps(sorted(_MATHML_ATTRIBUTES)) + """);
        window.incrementoAnnotationMath = (tex, display) => {
            if (!tex || tex.length > 4096) return null;
            compile ??= initialize.call({});
            const xml = compile(tex, display);
            if (!xml || xml.length > 32768) return null;
            const root = new DOMParser().parseFromString(xml, 'application/xml').documentElement;
            if (root.tagName !== 'math') return null;
            let remaining = 1024;
            function copy(node, depth) {
                if (--remaining < 0 || depth > 64) throw Error();
                if (node.nodeType === 3) return node.nodeValue;
                if (!tags.has(node.tagName)) throw Error();
                const props = {};
                for (const attr of node.attributes) {
                    if (attrs.has(attr.name) && attr.value.length <= 128) props[attr.name] = attr.value;
                }
                return {tag: node.tagName, props, children: Array.from(node.childNodes, child => copy(child, depth + 1))};
            }
            return copy(root, 0);
        };
    })();
    """
