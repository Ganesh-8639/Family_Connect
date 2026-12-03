"""
Draw a self-contained HTML page (the family tree, the language script) inside the app.

Streamlit is replacing st.components.v1.html with st.iframe (the old one is scheduled for
removal), so every page uses html_frame(): it uses st.iframe when the installed Streamlit
has it and falls back to the old call on older versions.
"""

import streamlit as st


def html_frame(page_html, height):
    page_html = page_html.strip()
    if hasattr(st, "iframe"):
        try:
            return st.iframe(page_html, height=max(int(height), 1))
        except Exception:
            pass
    import streamlit.components.v1 as components
    return components.html(page_html, height=height, scrolling=False)
