# Markdown Renderer Test

This is a test document to verify the markdown renderer works correctly.

## Features

- **Bold** and *italic* text
- [Links](https://example.com)
- Inline `code`

## Code Block

```python
def hello(name: str) -> str:
    """Greet someone."""
    return f"Hello, {name}!"

print(hello("World"))
```

## Table

| Feature | Status |
|---------|--------|
| Headings | Working |
| Code blocks | Working |
| Tables | Working |
| Mermaid | Working |

## Mermaid Diagram

```mermaid
graph TD
    A[Markdown File] --> B[Parse with Python]
    B --> C[Convert to HTML]
    C --> D[Add CSS Styling]
    D --> E[Display in WebView]
    E --> F{Watch Mode?}
    F -->|Yes| G[Monitor File Changes]
    G --> B
    F -->|No| H[Done]
```

## Sequence Diagram

```mermaid
sequenceDiagram
    participant User
    participant CLI
    participant Renderer
    participant WebView

    User->>CLI: md-render file.md
    CLI->>Renderer: Load file
    Renderer->>Renderer: Parse markdown
    Renderer->>WebView: Display HTML
    WebView->>User: Show window
```

## Blockquote

> This is a blockquote.
> It can span multiple lines.

## Nested List

1. First item
   - Nested bullet
   - Another nested bullet
2. Second item
3. Third item

---

*End of test document*
