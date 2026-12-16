# Semantic Search Tool

A Streamlit app that searches my course notes by meaning using ChromaDB.

## How to run

```
pip install -r requirements.txt
streamlit run search_app.py
```

Click **Re-index Documents** in the sidebar to load the files in `docs/`, then type a search.

## Features

- Source filter: pick which files to search in the sidebar
- Result count: "Showing 5 of 25 total documents"
- Each result shows a 150 character preview with an expander for the full text
- Sidebar shows the number of chunks and unique source files
