import streamlit as st


def inject_styles() -> None:
    st.markdown(
        """
<style>
      h1, h2, h3, h4 { margin: 6px 0 !important; }
      .stMarkdown { margin-bottom: 6px; }
      .compact { font-size: 14px; line-height: 1.25; margin-bottom: 4px; }
      .muted { color: #777; font-size: 13px; }
      .checklist-box {
        border: 1px solid #e6e6e6; border-radius: 6px; padding: 8px; background: #fff;
      }
      .deleted-box {
        border: 1px solid #ddd; border-radius: 6px; padding: 8px; background: #fafafa;
      }
</style>
        """,
        unsafe_allow_html=True,
    )