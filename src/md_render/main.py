#!/usr/bin/env python3
"""
Markdown renderer - displays markdown files in a native window.

Usage:
    md-render path/to/file.md [--watch]
"""

import argparse
import sys
import threading
import time
from pathlib import Path

import markdown
import webview
from pygments.formatters import HtmlFormatter


def get_css() -> str:
    """Return CSS styles for the rendered markdown."""
    # Get Pygments CSS for code highlighting
    pygments_css = HtmlFormatter(style="monokai").get_style_defs(".codehilite")

    return f"""
    :root {{
        --bg: #1e1e2e;
        --fg: #cdd6f4;
        --accent: #89b4fa;
        --border: #45475a;
        --code-bg: #181825;
    }}

    * {{
        box-sizing: border-box;
    }}

    body {{
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
        line-height: 1.6;
        max-width: 900px;
        margin: 0 auto;
        padding: 2rem;
        background: var(--bg);
        color: var(--fg);
    }}

    h1, h2, h3, h4, h5, h6 {{
        margin-top: 1.5em;
        margin-bottom: 0.5em;
        color: var(--accent);
        border-bottom: 1px solid var(--border);
        padding-bottom: 0.3em;
    }}

    h1 {{ font-size: 2em; }}
    h2 {{ font-size: 1.5em; }}
    h3 {{ font-size: 1.25em; border-bottom: none; }}

    a {{
        color: var(--accent);
        text-decoration: none;
    }}

    a:hover {{
        text-decoration: underline;
    }}

    code {{
        font-family: "JetBrains Mono", "Fira Code", "SF Mono", Menlo, monospace;
        font-size: 0.9em;
        background: var(--code-bg);
        padding: 0.2em 0.4em;
        border-radius: 4px;
    }}

    pre {{
        background: var(--code-bg);
        padding: 1rem;
        border-radius: 8px;
        overflow-x: auto;
        border: 1px solid var(--border);
    }}

    pre code {{
        padding: 0;
        background: none;
    }}

    blockquote {{
        border-left: 4px solid var(--accent);
        margin: 1em 0;
        padding-left: 1em;
        color: #a6adc8;
    }}

    table {{
        border-collapse: collapse;
        width: 100%;
        margin: 1em 0;
    }}

    th, td {{
        border: 1px solid var(--border);
        padding: 0.5em 1em;
        text-align: left;
    }}

    th {{
        background: var(--code-bg);
    }}

    img {{
        max-width: 100%;
        height: auto;
    }}

    hr {{
        border: none;
        border-top: 1px solid var(--border);
        margin: 2em 0;
    }}

    ul, ol {{
        padding-left: 1.5em;
    }}

    li {{
        margin: 0.25em 0;
    }}

    /* Mermaid diagrams */
    .mermaid {{
        background: #282a36;
        padding: 1rem;
        border-radius: 8px;
        text-align: center;
    }}

    /* Pygments syntax highlighting */
    {pygments_css}

    .codehilite {{
        background: var(--code-bg);
        padding: 1rem;
        border-radius: 8px;
        overflow-x: auto;
        border: 1px solid var(--border);
    }}
    """


def render_markdown(md_content: str, file_path: Path) -> str:
    """Convert markdown content to styled HTML."""
    import re

    # Extract mermaid blocks BEFORE markdown processing to prevent
    # codehilite from mangling them with syntax highlighting spans
    mermaid_blocks = []
    mermaid_placeholder = "MERMAID_PLACEHOLDER_{}"

    def extract_mermaid(match):
        idx = len(mermaid_blocks)
        mermaid_blocks.append(match.group(1))
        return mermaid_placeholder.format(idx)

    # Match ```mermaid ... ``` blocks
    md_content = re.sub(
        r'```mermaid\n(.*?)```',
        extract_mermaid,
        md_content,
        flags=re.DOTALL
    )

    # Configure markdown with useful extensions
    md = markdown.Markdown(
        extensions=[
            "fenced_code",      # ```code blocks```
            "codehilite",       # Syntax highlighting
            "tables",           # | tables |
            "toc",              # Table of contents
            "nl2br",            # Newlines to <br>
            "sane_lists",       # Better list handling
        ],
        extension_configs={
            "codehilite": {
                "css_class": "codehilite",
                "guess_lang": True,
            }
        },
    )

    # Convert markdown to HTML
    html_body = md.convert(md_content)

    # Restore mermaid blocks as proper mermaid divs
    for idx, diagram in enumerate(mermaid_blocks):
        placeholder = mermaid_placeholder.format(idx)
        html_body = html_body.replace(
            f"<p>{placeholder}</p>",
            f'<div class="mermaid">\n{diagram}</div>'
        )
        # Also handle case where it's not wrapped in <p>
        html_body = html_body.replace(
            placeholder,
            f'<div class="mermaid">\n{diagram}</div>'
        )

    # Build full HTML document
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{file_path.name}</title>
    <style>{get_css()}</style>
    <script src="https://cdn.jsdelivr.net/npm/mermaid/dist/mermaid.min.js"></script>
    <script>
        mermaid.initialize({{
            startOnLoad: true,
            theme: 'dark',
            themeVariables: {{
                primaryColor: '#89b4fa',
                primaryTextColor: '#cdd6f4',
                primaryBorderColor: '#45475a',
                lineColor: '#89b4fa',
                secondaryColor: '#1e1e2e',
                tertiaryColor: '#181825'
            }}
        }});
    </script>
</head>
<body>
    {html_body}
</body>
</html>"""


class FileWatcher:
    """Watches a file for changes and triggers reload."""

    def __init__(self, file_path: Path, callback):
        self.file_path = file_path
        self.callback = callback
        self._stop = False
        self._last_mtime = file_path.stat().st_mtime

    def start(self):
        """Start watching in a background thread."""
        thread = threading.Thread(target=self._watch, daemon=True)
        thread.start()

    def _watch(self):
        """Poll for file changes."""
        while not self._stop:
            try:
                mtime = self.file_path.stat().st_mtime
                if mtime != self._last_mtime:
                    self._last_mtime = mtime
                    self.callback()
            except FileNotFoundError:
                pass
            time.sleep(0.5)

    def stop(self):
        self._stop = True


class MarkdownViewer:
    """Main viewer class that manages the webview window."""

    def __init__(self, file_path: Path, watch: bool = False):
        self.file_path = file_path.resolve()
        self.watch = watch
        self.window = None

    def load_content(self):
        """Load and render the markdown file."""
        content = self.file_path.read_text(encoding="utf-8")
        return render_markdown(content, self.file_path)

    def reload(self):
        """Reload the content in the window."""
        if self.window:
            html = self.load_content()
            self.window.load_html(html)

    def run(self):
        """Start the viewer."""
        html = self.load_content()

        # Create window
        self.window = webview.create_window(
            title=f"MD: {self.file_path.name}",
            html=html,
            width=1000,
            height=800,
        )

        # Set up file watching if requested
        if self.watch:
            watcher = FileWatcher(self.file_path, self.reload)
            watcher.start()

        # Start the webview (blocks until window closed)
        webview.start()


def main():
    """Entry point."""
    parser = argparse.ArgumentParser(
        description="Render markdown files in a native window",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "file",
        type=Path,
        help="Path to the markdown file to render",
    )
    parser.add_argument(
        "-w", "--watch",
        action="store_true",
        help="Watch file for changes and auto-reload",
    )

    args = parser.parse_args()

    # Validate file
    if not args.file.exists():
        print(f"Error: File not found: {args.file}", file=sys.stderr)
        sys.exit(1)

    if not args.file.suffix.lower() in (".md", ".markdown"):
        print(f"Warning: File may not be markdown: {args.file}", file=sys.stderr)

    # Run viewer
    viewer = MarkdownViewer(args.file, watch=args.watch)
    viewer.run()


if __name__ == "__main__":
    main()
