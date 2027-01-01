import json
import os

import streamlit as st

from sow_analyzer.checklist import load_edited_checklist
from sow_analyzer.config import DEBUG_MODE, LAST_RESPONSE_LOG


def render_last_model_response() -> None:
    if not DEBUG_MODE:
        return

    st.markdown("---")
    with st.expander("Debug: last raw model response", expanded=False):
        if not os.path.exists(LAST_RESPONSE_LOG):
            st.info("No debug log yet. Run analysis first.")
            return
        try:
            with open(LAST_RESPONSE_LOG, encoding="utf-8") as f:
                raw = f.read()
            if not raw.strip():
                st.info("Debug log is empty.")
                return
            data = json.loads(raw)
            st.json(data)
            items = data.get("items", [])
            if items:
                checklist_map = {i["id"]: i for i in load_edited_checklist()}
                missing = [i for i in items if i.get("status") == "missing"]
                if missing:
                    st.error(f"{len(missing)} items marked missing in raw response")
                    for item in missing[:10]:
                        ctx = checklist_map.get(int(item.get("id", 0)), {})
                        st.write(
                            f"ID {item.get('id')}: "
                            f"{ctx.get('header', 'N/A')} → {ctx.get('sub_header', 'N/A')}"
                        )
        except json.JSONDecodeError:
            st.text_area("Raw log", raw, height=240)
        except OSError as exc:
            st.error(f"Could not read log: {exc}")