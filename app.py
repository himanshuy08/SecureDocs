"""
app.py - Streamlit chat UI for SecureDocs. It talks to the API, so start api.py first.

Run: streamlit run app.py
"""

import requests
import streamlit as st

from config import API_URL, MAX_QUESTION_CHARS

st.set_page_config(page_title="SecureDocs", page_icon=":material/lock:")

# Remember the login and chat history between reruns
if "token" not in st.session_state:
    st.session_state.token = None
    st.session_state.user = None
    st.session_state.messages = []


def call_api(path: str, payload: dict) -> requests.Response | None:
    """POST to the API. Returns None (and shows an error) if the API isn't running."""
    headers = {"Authorization": f"Bearer {st.session_state.token}"} if st.session_state.token else {}
    try:
        return requests.post(f"{API_URL}{path}", json=payload, headers=headers, timeout=300)
    except requests.ConnectionError:
        st.error("Cannot reach the API. Start it first with: python api.py")
        return None


def show_message(message: dict) -> None:
    """Draw one chat message, with its sources or a 'restricted' warning."""
    with st.chat_message(message["role"]):
        if message.get("denied"):
            st.warning(message["content"], icon=":material/lock:")
        else:
            st.text(message["content"])  # plain text: LLM output is never rendered as Markdown
        for source in message.get("citations", []):
            st.caption(f":material/description: {source}")


def logout() -> None:
    """Forget the token, the user and the chat history."""
    st.session_state.token = None
    st.session_state.user = None
    st.session_state.messages = []


# --- Login page ---
if st.session_state.token is None:
    st.title(":material/lock: SecureDocs")
    st.caption("Ask questions about BlueOrbit documents. You only get answers from documents your role may see.")

    with st.form("login"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Log in", type="primary")

    with st.expander("Demo accounts"):
        st.markdown("- **alice** / alice123: all employees\n- **henry** / henry123: HR\n"
                    "- **fiona** / fiona123: finance\n- **marcus** / marcus123: managers")

    if submitted:
        response = call_api("/login", {"username": username, "password": password})
        if response is not None and response.status_code == 200:
            st.session_state.user = response.json()
            st.session_state.token = st.session_state.user["token"]
            st.rerun()
        elif response is not None:
            st.error("Wrong username or password.")
    st.stop()  # don't show the chat until logged in

# --- Sidebar: who is logged in and their groups ---
user = st.session_state.user
with st.sidebar:
    st.subheader(user["full_name"])
    st.caption(f"Signed in as {user['username']}")
    st.markdown("**Your groups**")
    st.markdown(" ".join(f":blue-badge[{group}]" for group in user["groups"]))
    st.caption("You only get answers from documents these groups may see.")
    if st.button("Log out", icon=":material/logout:"):
        logout()
        st.rerun()

# --- Chat ---
st.title(":material/lock: SecureDocs")
if not st.session_state.messages:
    st.info("Try asking: How many days of annual leave do I get?", icon=":material/lightbulb:")

for message in st.session_state.messages:
    show_message(message)

question = st.chat_input("Ask about company documents", max_chars=MAX_QUESTION_CHARS, submit_mode="disable")
if question:
    user_message = {"role": "user", "content": question}
    st.session_state.messages.append(user_message)
    show_message(user_message)

    with st.spinner("Searching your documents..."):
        response = call_api("/ask", {"question": question})

    if response is None:
        st.stop()
    if response.status_code == 401:  # token expired
        logout()
        st.rerun()
    if response.status_code != 200:
        st.error(f"The API returned an error ({response.status_code}): {response.text}")
        st.stop()

    data = response.json()
    answer = {"role": "assistant", "content": data["answer"], "citations": data["citations"], "denied": data["denied"]}
    st.session_state.messages.append(answer)
    show_message(answer)
