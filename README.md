# ai-chat-application

AI Chat Application

A chat app built with Python, Streamlit and the Groq LLM API (Module 3: LLM APIs & Application Development).

Live demo: ADD_YOUR_LINK

Features

• Chat interface with conversation history
• Custom instructions (system prompt)
• Model, temperature and token limit controls
• Structured (JSON) responses
• Error handling for key, rate limit, network and format errors
• Token usage and estimated cost

Run locally

pip install -r requirements.txt
export GROQ_API_KEY="your_key"
streamlit run app.py

Deploy

On share.streamlit.io, select this repo and app.py, then add this under Secrets:

GROQ_API_KEY = "your_key"

Never commit your API key to GitHub.
