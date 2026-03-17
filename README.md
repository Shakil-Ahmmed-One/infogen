# Infogen — Internet-Powered Infographic Generator

Infogen is a lightweight Python web app that takes a user query, searches the web, extracts useful facts, and produces a shareable infographic.

## Features

- 🔎 Web search using DuckDuckGo HTML results (no API key required)
- 🌐 Content extraction from top result pages
- 🧠 Lightweight fact extraction and keyword mining
- 🖼️ Automatic infographic rendering as SVG (facts, keyword bars, sources)
- 🖥️ Simple local web interface to generate and preview infographics
- 📦 Standard library only (no external dependencies required)

## Quick start

```bash
python app.py
```

Then open `http://127.0.0.1:5000`.

## Notes

- The app relies on publicly available web pages. If some sites block scraping, Infogen continues with whatever data is available.
- Generated infographic files are stored under `static/generated/`.

