"""Minimal CSS injected into the Streamlit app."""

CUSTOM_CSS = """
<style>
/* Clean neutral background */
[data-testid="stAppViewContainer"] > .main {
    background: #f9fafb;
}

/* Constrain the main content area width for readability */
.block-container {
    max-width: 820px !important;
    padding-top: 2rem !important;
}

/* Hide sidebar and its collapsed toggle strip entirely */
[data-testid="stSidebar"],
[data-testid="collapsedControl"] {
    display: none !important;
}

/* Remove Streamlit's default top padding on the header */
[data-testid="stHeader"] {
    background: transparent;
}

/* Upload area: slightly more visible */
[data-testid="stFileUploader"] {
    background: #fff;
    border-radius: 6px;
    padding: 4px;
}

/* Download buttons: consistent sizing */
[data-testid="stDownloadButton"] button {
    width: 100%;
}
</style>
"""
