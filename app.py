"""Streamlit entry point. All mutable hardware and chat state is session scoped."""

import os

import streamlit as st

from silica.config import read_config
from silica.ui import workstation
from silica.workspace import Workspace

st.set_page_config(
    page_title="SILICA — Hardware Assistant",
    page_icon="silica/ui/mark.png",
    layout="wide",
)
if hasattr(os, "geteuid") and os.geteuid() == 0:
    st.error("SILICA requires a non-root account.")
    st.stop()

if "workspace" not in st.session_state:
    st.session_state.workspace = Workspace(*read_config(st.secrets))


def handle():
    st.session_state.workspace.act(st.session_state.console.action)


workstation(
    key="console", data=st.session_state.workspace.view(), on_action_change=handle
)
