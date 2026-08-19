import streamlit as st
import pandas as pd
from google import genai
from google.genai import types

# ==========================================
# 1. PAGE SETUP & SIDEBAR
# ==========================================
st.set_page_config(page_title="AI English Tutor", page_icon="🎓")
st.title("🎓 My Personal English Tutor")

with st.sidebar:
    st.header("⚙️ Setup")
    api_key = st.text_input("Paste your Google API Key:", type="password")
    st.markdown("*Get your key at [aistudio.google.com](https://aistudio.google.com)*")
    
    st.divider()
    st.header("📈 Progress Tracker")
    st.write("This chart tracks how many mistakes you make over time. The line will drop as you get better!")

# ==========================================
# 2. SET UP MEMORY (So the AI remembers you)
# ==========================================
# We use st.session_state to save data while the app is running
if "messages" not in st.session_state:
    st.session_state.messages = [] # Saves the chat history
    
if "progress" not in st.session_state:
    st.session_state.progress = pd.DataFrame(columns=["Message Number", "Mistakes"])
    
if "msg_count" not in st.session_state:
    st.session_state.msg_count = 1

# Draw the progress chart in the sidebar if we have data
if not st.session_state.progress.empty:
    with st.sidebar:
        st.line_chart(st.session_state.progress.set_index("Message Number"))

# ==========================================
# 3. DISPLAY PREVIOUS MESSAGES
# ==========================================
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["text"])

# ==========================================
# 4. CHAT INPUT & AI LOGIC
# ==========================================
user_text = st.chat_input("Type your message here...")

if user_text:
    # Step A: Check if the API key is entered
    if not api_key:
        st.error("⚠️ Please paste your API key in the sidebar menu on the left!")
        st.stop()

    # Step B: Show your message on screen and save it
    with st.chat_message("user"):
        st.markdown(user_text)
    st.session_state.messages.append({"role": "user", "text": user_text})

    # Step C: Give the AI its personality and rules
    tutor_instructions = """
    You are a friendly, encouraging English teacher. 
    1. Read the user's message.
    2. If there are grammar, spelling, or vocabulary mistakes, point them out gently. 
    3. If you find a mistake, you MUST start your response with the exact words: [MISTAKE] 
    4. Then, answer the user and continue the conversation naturally to keep them practicing.
    """

    # Step D: Connect to the AI Brain
    client = genai.Client(api_key=api_key)
    
    # We package the whole conversation history so the AI remembers the context
    conversation_history = []
    for m in st.session_state.messages:
        conversation_history.append({"role": m["role"], "parts": [{"text": m["text"]}]})

    # Step E: Ask the AI for a response
    try:
        response = client.models.generate_content(
            model='gemini-3.6-flash',
            contents=conversation_history,
            config=types.GenerateContentConfig(
                system_instruction=tutor_instructions,
                temperature=0.7
            )
        )
        
        ai_reply = response.text
        
        # Step F: Update the Progress Tracker
        # We check if the AI used our secret word "[MISTAKE]"
        mistakes_found = 1 if "[MISTAKE]" in ai_reply else 0
        
        # Remove the secret word so you don't see it, and replace it with a nice label
        clean_reply = ai_reply.replace("[MISTAKE]", "🔍 **Teacher's Correction:**\n")

        # Save the AI's reply to memory
        st.session_state.messages.append({"role": "model", "text": clean_reply})
        
        # Save the mistake data to our chart
        new_data = pd.DataFrame({
            "Message Number": [st.session_state.msg_count], 
            "Mistakes": [mistakes_found]
        })
        st.session_state.progress = pd.concat([st.session_state.progress, new_data])
        st.session_state.msg_count += 1

        # Step G: Show the AI's message and refresh the page to update the chart
        with st.chat_message("model"):
            st.markdown(clean_reply)
        st.rerun()

    except Exception as e:
        st.error(f"Something went wrong: {e}")