import os

import chromadb
import streamlit as st

st.set_page_config(page_title="Semantic Search", page_icon=":material/search:", layout="wide")

DOCS_FOLDER = "docs"


@st.cache_resource  # keeps the same client across re-runs
def get_collection():
    client = chromadb.PersistentClient(path="./search_db")
    return client.get_or_create_collection(
        name="course_docs", configuration={"hnsw": {"space": "cosine"}}
    )


collection = get_collection()


def load_and_chunk(directory):
    """Reads every .txt and .md file and splits it into paragraph chunks."""
    chunks = []
    for filename in sorted(os.listdir(directory)):
        if not filename.endswith((".txt", ".md")):
            continue
        with open(os.path.join(directory, filename), "r", encoding="utf-8") as f:
            content = f.read()

        paragraphs = [p.strip() for p in content.split("\n\n") if p.strip()]
        for i, paragraph in enumerate(paragraphs):
            chunks.append({
                "text": paragraph,
                "source": filename,
                "chunk_id": f"{filename}_{i}",
                "chunk_index": i,
            })
    return chunks


def get_sources():
    """List of unique file names stored in the collection."""
    if collection.count() == 0:
        return []
    metadatas = collection.get(include=["metadatas"])["metadatas"]
    return sorted({m["source"] for m in metadatas})


def search(query, sources, n_results):
    """Searches the collection, limited to the chosen source files if any are picked."""
    if sources:
        return collection.query(
            query_texts=[query],
            n_results=n_results,
            where={"source": {"$in": sources}},
        )
    return collection.query(query_texts=[query], n_results=n_results)


# --- Sidebar ---
with st.sidebar:
    st.title("Document Manager")

    if st.button("Re-index Documents"):
        chunks = load_and_chunk(DOCS_FOLDER)
        if chunks:
            collection.upsert(
                documents=[c["text"] for c in chunks],
                metadatas=[{"source": c["source"], "chunk_index": str(c["chunk_index"])} for c in chunks],
                ids=[c["chunk_id"] for c in chunks],
            )
            st.success(f"Indexed {len(chunks)} chunks from {len({c['source'] for c in chunks})} files")
        else:
            st.warning("No .txt or .md files found in the docs folder")

    sources = get_sources()
    col1, col2 = st.columns(2)
    col1.metric("Chunks", collection.count())
    col2.metric("Source Files", len(sources))

    st.divider()
    selected_sources = st.multiselect(
        "Search only these files",
        sources,
        help="Leave empty to search every file.",
    )
    n_results = st.slider("Results to show", 1, 10, 5)


# --- Main area ---
st.title("Semantic Search")
st.write("Search your course documents by meaning, not just keywords.")

query = st.text_input("Enter your search query", placeholder="How does authentication work?")

if collection.count() == 0:
    st.info("Click 'Re-index Documents' in the sidebar to load your documents first.")

elif query:
    results = search(query, selected_sources, min(n_results, collection.count()))
    found = len(results["documents"][0])

    st.subheader(f"Showing {found} of {collection.count()} total documents")
    if selected_sources:
        st.caption("Filtered to: " + ", ".join(selected_sources))

    for i in range(found):
        text = results["documents"][0][i]
        metadata = results["metadatas"][0][i]
        distance = results["distances"][0][i]

        st.write(f"**{metadata['source']}** - chunk {metadata['chunk_index']}  (distance: {distance:.3f})")

        preview = text if len(text) <= 150 else text[:150] + "..."
        st.write(preview)

        with st.expander("Show full text"):
            st.write(text)

        st.divider()
