
import streamlit as st

st.set_page_config(
    page_title="Welcome | Jobify",
    page_icon="💼",
    layout="centered"
)

st.markdown("""
    <style>
    .main {
        text-align: center;
    }

    .landing-panel {
        background-color: #ffffff;
        padding: 50px 30px;
        border-radius: 15px;
        text-align: center;
        box-shadow: 0px 4px 15px rgba(0,0,0,0.1);
    }

    .landing-panel h1 {
        color: #2563eb;
        font-size: 45px;
    }

    .landing-panel p {
        color: #555555;
        font-size: 18px;
    </style>
""", unsafe_allow_html=True)

st.markdown("""
    <div class="landing-panel">
        <h1>Jobify</h1>
        <p>
        Discover verified job opportunities, track applications,
        and manage hiring alerts effortlessly.
        </p>
    </div>
""", unsafe_allow_html=True)

st.write("")

col1, col2 = st.columns(2)

with col1:
    if st.button("Create an account", use_container_width=True):
        st.session_state.page = "signup"

with col2:
    if st.button("Sign in", use_container_width=True):
        st.session_state.page = "signin"

if st.session_state.get("page") == "signup":
    st.switch_page("pages/signup.py")

elif st.session_state.get("page") == "signin":
    st.switch_page("pages/signin.py")
