"""표준 라이브러리만으로 쓰는 아주 작은 HTML 트리 파서.

수집 대상 사이트의 목록 마크업에서 class 이름과 텍스트만 꺼내면 되기 때문에
bs4·lxml 같은 외부 의존성을 두지 않는다(Python 3.9+ 표준 라이브러리만 사용).

    root = parse(html_text)
    rows = root.find_all("div", cls="list_row")
    for row in rows:
        print(row.get("data-id"), row.text())
"""
from __future__ import annotations

import html as html_lib
from html.parser import HTMLParser

VOID_TAGS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input", "link",
    "meta", "param", "source", "track", "wbr",
}
SKIP_TEXT_TAGS = {"script", "style", "noscript", "template"}
BLOCK_TAGS = {
    "p", "div", "li", "tr", "td", "th", "h1", "h2", "h3", "h4", "h5", "h6",
    "section", "article", "header", "footer", "br", "dt", "dd", "ul", "ol",
    "table", "thead", "tbody", "figure", "figcaption", "aside",
}


class Node:
    __slots__ = ("tag", "attrs", "children", "parent")

    def __init__(self, tag: str, attrs: dict | None = None, parent: "Node | None" = None):
        self.tag = tag
        self.attrs = attrs or {}
        self.children = []
        self.parent = parent

    # -- 조회 ------------------------------------------------------
    @property
    def classes(self) -> set[str]:
        return set((self.attrs.get("class") or "").split())

    def get(self, name: str, default: str | None = None) -> str | None:
        return self.attrs.get(name, default)

    def has_class(self, name: str) -> bool:
        return name in self.classes

    def find_all(self, tag: str | None = None, cls: str | None = None, attrs: dict | None = None):
        found = []
        for child in self.children:
            if not isinstance(child, Node):
                continue
            if _matches(child, tag, cls, attrs):
                found.append(child)
            found.extend(child.find_all(tag, cls, attrs))
        return found

    def find(self, tag: str | None = None, cls: str | None = None, attrs: dict | None = None):
        for child in self.children:
            if not isinstance(child, Node):
                continue
            if _matches(child, tag, cls, attrs):
                return child
            hit = child.find(tag, cls, attrs)
            if hit is not None:
                return hit
        return None

    def children_nodes(self, tag: str | None = None):
        return [
            child for child in self.children
            if isinstance(child, Node) and (tag is None or child.tag == tag)
        ]

    # -- 텍스트 ----------------------------------------------------
    def text(self, sep: str = " ") -> str:
        parts: list[str] = []
        self._collect_text(parts)
        joined = sep.join(part for part in parts if part)
        return " ".join(joined.split())

    def own_text(self, sep: str = " ") -> str:
        """자식 노드의 텍스트를 빼고 이 노드가 직접 가진 텍스트만."""
        parts = [child for child in self.children if isinstance(child, str)]
        return " ".join(" ".join(parts).split())

    def _collect_text(self, parts: list[str]) -> None:
        for child in self.children:
            if isinstance(child, str):
                if child.strip():
                    parts.append(child.strip())
            elif child.tag not in SKIP_TEXT_TAGS:
                if child.tag in BLOCK_TAGS and parts:
                    parts.append(" ")
                child._collect_text(parts)
                if child.tag in BLOCK_TAGS:
                    parts.append(" ")

    def __repr__(self) -> str:  # pragma: no cover - 디버깅용
        cls = ".".join(sorted(self.classes))
        return f"<{self.tag}{' class=' + cls if cls else ''}>"


def _matches(node: Node, tag: str | None, cls: str | None, attrs: dict | None) -> bool:
    if tag is not None and node.tag != tag:
        return False
    if cls is not None and cls not in node.classes:
        return False
    if attrs:
        for key, value in attrs.items():
            if node.attrs.get(key) != value:
                return False
    return True


class _TreeBuilder(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("#document")
        self.stack = [self.root]
        self._skip_depth = 0

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        node = Node(tag, {k.lower(): (v if v is not None else "") for k, v in attrs}, self.stack[-1])
        self.stack[-1].children.append(node)
        if tag in SKIP_TEXT_TAGS:
            self._skip_depth += 1
        if tag not in VOID_TAGS:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        tag = tag.lower()
        node = Node(tag, {k.lower(): (v if v is not None else "") for k, v in attrs}, self.stack[-1])
        self.stack[-1].children.append(node)

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in SKIP_TEXT_TAGS and self._skip_depth:
            self._skip_depth -= 1
        # 같은 태그를 만날 때까지 스택을 되감는다(중첩 오류가 있는 옛 마크업 대응).
        for index in range(len(self.stack) - 1, 0, -1):
            if self.stack[index].tag == tag:
                del self.stack[index:]
                return

    def handle_data(self, data):
        if self._skip_depth:
            return
        text = html_lib.unescape(data)
        if text.strip():
            self.stack[-1].children.append(text)


def parse(text: str) -> Node:
    builder = _TreeBuilder()
    builder.feed(text or "")
    builder.close()
    return builder.root
