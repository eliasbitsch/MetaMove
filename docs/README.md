# Documentation

Start with [index.md](index.md) or [getting-started.md](getting-started.md). The same files build to HTML and to the
[PDF](../MetaMove-Technical-Documentation.pdf):

```bash
pip install -r requirements.txt
sphinx-build -b html . _build/html
playwright install chromium
python build_pdf.py
```

The diagrams come from [diagrams/build.py](diagrams/build.py): `python diagrams/build.py` writes the light and dark SVG
files into `images/`.
