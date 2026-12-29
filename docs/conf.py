# Configuration file for the Sphinx documentation builder.
# MetaMove Technical Documentation
#
# HTML:  sphinx-build -b html . _build/html
# PDF:   python build_pdf.py

project = "MetaMove"
author = "Elias Bitsch, Viktoriia Ovdiienko, Philip Stix"
copyright = "2026, Elias Bitsch, Viktoriia Ovdiienko, Philip Stix"
release = "1.1.0"
version = "1.1"

extensions = [
    "myst_parser",
]

myst_enable_extensions = [
    "colon_fence",
    "deflist",
    "fieldlist",
    "tasklist",
    "linkify",
]
myst_heading_anchors = 3

source_suffix = {
    ".md": "markdown",
}

root_doc = "index"
master_doc = "index"

exclude_patterns = ["_build", "Thumbs.db", ".DS_Store", "README.md", "markers", "diagrams"]

# --- HTML output -----------------------------------------------------------
html_theme = "furo"
html_title = "MetaMove Technical Documentation"
html_show_sourcelink = False
html_static_path = ["_static"]
html_css_files = ["print.css"]
