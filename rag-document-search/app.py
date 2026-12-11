from contextlib import closing
from html import escape
import sqlite3

from config import ROOT, load_env
import gradio as gr
from rag import LENGTHS, excerpts, keyword_matches, open_index, rankings, summarize


PAGE_SIZE = 3
SUGGESTIONS = [
    "Offshore revenue sharing with coastal states",
    "Federal fees for grazing livestock",
    "Emergency reserves for gasoline and jet fuel",
    "Education benefits for disabled public safety officers",
]


def page_view(sources, page):
    last = max(0, (len(sources) - 1) // PAGE_SIZE)
    page = max(0, min(last, page))
    start = page * PAGE_SIZE
    rows = sources[start:start + PAGE_SIZE]
    cards = "<hr>".join(
        f"<article><h3>[{doc_id}] {escape(title)}</h3><p>{escape(text)}</p></article>"
        for doc_id, title, text in rows
    )
    label = f"{start + 1}–{start + len(rows)} of {len(sources)} results" if rows else "No matches"
    return page, cards, label, gr.update(interactive=page > 0), gr.update(interactive=page < last)


def search(query, length, count, keywords_only):
    query = (query or "").strip()
    if not query:
        raise gr.Error("Enter a search query.")

    summary = ""
    if keywords_only:
        summary = "KEYWORD_ONLY: Turn off Keyword search only to generate a summary."

    try:
        with closing(open_index()) as db:
            if not summary:
                try:
                    matches = rankings(db, query, int(count))["hybrid"]
                except ValueError as exc:
                    summary = f"Hybrid search failed. {exc} Showing keyword results."
            if summary:
                matches = keyword_matches(db, query, int(count))
            sources = excerpts(db, matches)
    except (ValueError, sqlite3.Error) as exc:
        raise gr.Error(str(exc)) from exc

    if not summary:
        try:
            summary = summarize(query, sources, length)
        except ValueError as exc:
            summary = f"Summary failed. {exc}"
    return sources, summary, *page_view(sources, 0)


def build_app():
    with gr.Blocks(title="Congressional Bill Search", analytics_enabled=False) as app:
        gr.Markdown("# Congressional Bill Search\nFind U.S. bills and summarize the relevant sections.")
        with gr.Row():
            query = gr.Dropdown(SUGGESTIONS, label="Query", value=None,
                                allow_custom_value=True, filterable=True, scale=5)
            submit = gr.Button("Search", variant="primary", scale=1)
        with gr.Row():
            length = gr.Radio(list(LENGTHS), value="medium", label="Summary length")
            count = gr.Slider(3, 20, value=9, step=1, label="Results")
            keywords = gr.Checkbox(label="Keyword search only")

        summary = gr.Textbox(label="Summary", interactive=False, lines=4)
        gr.Markdown("## Retrieved excerpts")
        cards = gr.HTML()
        with gr.Row():
            previous = gr.Button("Previous", interactive=False)
            status = gr.Markdown()
            following = gr.Button("Next", interactive=False)

        sources = gr.State([])
        page = gr.State(0)
        page_outputs = [page, cards, status, previous, following]
        submit.click(search, [query, length, count, keywords],
                     [sources, summary, *page_outputs], api_name="search")
        previous.click(lambda items, index: page_view(items, index - 1),
                       [sources, page], page_outputs, api_name="previous_page")
        following.click(lambda items, index: page_view(items, index + 1),
                        [sources, page], page_outputs, api_name="next_page")
    return app


if __name__ == "__main__":
    load_env()
    build_app().launch(server_name="127.0.0.1", share=False, blocked_paths=[str(ROOT / ".env")])
