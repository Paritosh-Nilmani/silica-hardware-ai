"""Register the stateless component once. Session data arrives only at mount."""

from pathlib import Path

import streamlit as st

ui = Path(__file__).parent
workstation = st.components.v2.component(
    "silica_workstation",
    html='<div id="silica"></div>',
    css=(ui / "style.css").read_text(encoding="utf-8"),
    js="\n".join(
        (ui / file).read_text(encoding="utf-8") for file in ("art.js", "workspace.js")
    ),
)
