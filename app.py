import os
import json
import streamlit as st
from groq import Groq
from dotenv import load_dotenv

# Load environment variables from a .env file if present
load_dotenv()

# Page configuration
st.set_page_config(page_title="AI Quiz Generator", page_icon="🧠", layout="centered")
st.title("🧠 AI Quiz Generator")
st.caption("Powered by Groq (`openai/gpt-oss-120b`)")

# Sidebar for API Key & Quiz Settings
with st.sidebar:
    st.header("⚙️ Settings")
    api_key = st.text_input(
        "Groq API Key",
        type="password",
        value=os.getenv("GROQ_API_KEY", ""),
        help="Get your free API key from console.groq.com",
    )
    num_questions = st.slider("Number of Questions", min_value=3, max_value=10, value=5)
    difficulty = st.selectbox("Difficulty Level", ["Easy", "Medium", "Hard"], index=1)

# Initialize session state variables
if "quiz_data" not in st.session_state:
    st.session_state.quiz_data = None
if "submitted" not in st.session_state:
    st.session_state.submitted = False

def generate_quiz(topic: str, num_q: int, diff: str, key: str):
    """Calls Groq API to generate structured JSON quiz questions."""
    client = Groq(api_key=key)

    prompt = f"""
    Generate a {diff} difficulty multiple-choice quiz about "{topic}" with {num_q} questions.
    Return ONLY a valid JSON object with the exact following schema:
    {{
      "questions": [
        {{
          "question": "Question text here",
          "options": ["Option A", "Option B", "Option C", "Option D"],
          "answer": "Exact string of the correct option from the options list",
          "explanation": "Brief explanation of why the answer is correct"
        }}
      ]
    }}
    """

    response = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {
                "role": "system",
                "content": "You are an expert educator. Always respond with valid JSON matching the requested schema.",
            },
            {"role": "user", "content": prompt},
        ],
        temperature=0.7,
        response_format={"type": "json_object"},
    )

    return json.loads(response.choices[0].message.content)

# Main UI: Topic Input & Generate Button
topic = st.text_input("Enter a quiz topic:", placeholder="e.g., Python Decorators, Solar System, World War II")

if st.button("Generate Quiz", type="primary"):
    if not api_key:
        st.error("Please enter your Groq API Key in the sidebar.")
    elif not topic.strip():
        st.warning("Please enter a topic first.")
    else:
        with st.spinner("Generating your quiz..."):
            try:
                st.session_state.quiz_data = generate_quiz(topic, num_questions, difficulty, api_key)
                st.session_state.submitted = False
            except Exception as e:
                st.error(f"Error generating quiz: {e}")

# Render the Interactive Quiz
if st.session_state.quiz_data:
    st.divider()
    questions = st.session_state.quiz_data.get("questions", [])

    with st.form("quiz_form"):
        user_answers = {}
        for i, q in enumerate(questions):
            st.subheader(f"Q{i + 1}. {q['question']}")
            user_answers[i] = st.radio(
                label=f"Select an answer for Q{i + 1}:",
                options=q["options"],
                key=f"q_{i}",
                index=None,
                label_visibility="collapsed",
            )
            st.write("")

        submitted = st.form_submit_button("Submit Answers")
        if submitted:
            st.session_state.submitted = True

    # Evaluate and Display Results
    if st.session_state.submitted:
        st.divider()
        score = 0
        for i, q in enumerate(questions):
            selected = user_answers.get(i)
            correct = q["answer"]

            if selected == correct:
                score += 1
                st.success(f"**Q{i + 1}: Correct!** ({correct})")
            else:
                st.error(f"**Q{i + 1}: Incorrect.** Your answer: `{selected}` | Correct answer: `{correct}`")

            with st.expander("See Explanation"):
                st.write(q.get("explanation", "No explanation provided."))

        st.metric(label="Final Score", value=f"{score} / {len(questions)}")
