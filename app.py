"""AI Chat Application: Streamlit + Groq LLM API."""
import json
import os

import groq
import streamlit as st

MODELS = ["openai/gpt-oss-20b", "openai/gpt-oss-120b"]
# Estimated USD per 1M tokens (input, output). Check groq.com/pricing.
PRICES = {MODELS[0]: (0.075, 0.30), MODELS[1]: (0.15, 0.60)}
HISTORY_LIMIT = 10  # only recent messages are sent, to save tokens


def get_api_key():
    """Read the key from the environment or Streamlit secrets."""
    if os.getenv("GROQ_API_KEY"):
        return os.getenv("GROQ_API_KEY")
    try:
        return st.secrets["GROQ_API_KEY"]
    except (KeyError, FileNotFoundError):
        return None


st.set_page_config(page_title="AI Chat App", page_icon="💬")
st.title("💬 AI Chat App")

api_key = get_api_key()
if not api_key:
    st.error("API key missing. Add GROQ_API_KEY to the app's secrets.")
    st.stop()
client = groq.Groq(api_key=api_key, timeout=30, max_retries=2)

state = st.session_state
state.setdefault("history", [])
state.setdefault("tokens", [0, 0])
state.setdefault("cost", 0.0)

with st.sidebar:
    st.header("Settings")
    model = st.selectbox("Model", MODELS)
    instructions = st.text_area("Custom instructions",
                                "You are a helpful, concise assistant.")
    temperature = st.slider("Temperature", 0.0, 1.5, 0.7, 0.1)
    max_tokens = st.slider("Max response tokens", 256, 4096, 1024, 128)
    structured = st.toggle("Structured response")
    if st.button("Clear chat"):
        state.history = []
        st.rerun()
    usage_box = st.empty()

for message in state.history:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

prompt = st.chat_input("Type your message")
if prompt:
    with st.chat_message("user"):
        st.markdown(prompt)

    system = instructions
    if structured:
        system += (' Reply only in JSON: {"answer": "text", '
                   '"key_points": ["text"]}')
    user_message = {"role": "user", "content": prompt}
    messages = [{"role": "system", "content": system},
                *state.history[-HISTORY_LIMIT:], user_message]
    options = {"response_format": {"type": "json_object"}} if structured else {}

    try:
        with st.spinner("Thinking..."):
            response = client.chat.completions.create(
                model=model, messages=messages, temperature=temperature,
                max_completion_tokens=max_tokens, reasoning_effort="low",
                **options)
        usage = response.usage
        state.tokens[0] += usage.prompt_tokens
        state.tokens[1] += usage.completion_tokens
        price_in, price_out = PRICES[model]
        state.cost += (usage.prompt_tokens * price_in
                       + usage.completion_tokens * price_out) / 1_000_000

        reply = response.choices[0].message.content
        if not reply:
            st.warning("Empty reply. Increase max response tokens.")
        else:
            if structured:
                data = json.loads(reply)
                points = "\n".join(f"- {p}" for p in data.get("key_points", []))
                reply = f"{data.get('answer', '')}\n\n{points}"
            with st.chat_message("assistant"):
                st.markdown(reply)
            state.history += [user_message,
                              {"role": "assistant", "content": reply}]
    except groq.AuthenticationError:
        st.error("Invalid API key. Check GROQ_API_KEY.")
    except groq.RateLimitError:
        st.error("Rate limit reached. Wait a minute and try again.")
    except groq.APIConnectionError:
        st.error("Could not reach the API. Check the connection and retry.")
    except groq.APIStatusError as error:
        st.error(f"API error {error.status_code}. Try again or switch model.")
    except (json.JSONDecodeError, AttributeError, TypeError):
        st.error("The structured reply was not valid. Please resend.")

usage_box.caption(f"Input tokens: {state.tokens[0]}  \n"
                  f"Output tokens: {state.tokens[1]}  \n"
                  f"Estimated cost: ${state.cost:.6f}")
