"""Entry point of the dashboard.

    streamlit run app/streamlit_app.py

Pages live in app/views, shared code in app/components, calculations in src/.
(Not app/pages: Streamlit turns a folder of that name into a second menu.)
"""

import sys
from pathlib import Path

import streamlit as st

APP = Path(__file__).resolve().parent
for folder in (str(APP.parent), str(APP)):          # makes `src` and `components` importable
    if folder not in sys.path:
        sys.path.insert(0, folder)

st.set_page_config(page_title="African Firm Adaptation Lab", layout="wide",
                   initial_sidebar_state=325)             # wide enough for the longest page name
PAGES = [st.Page("views/overview.py", title="Overview", default=True),
         st.Page("views/test_a_firm.py", title="Test a firm"),
         st.Page("views/second_check.py", title="The second check"),
         st.Page("views/who_decides.py", title="Who should decide, human or AI?"),
         st.Page("views/country_profiles.py", title="Country profiles"),
         st.Page("views/method.py", title="Method and limits")]
st.navigation(PAGES).run()
