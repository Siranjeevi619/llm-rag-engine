import streamlit as st
import requests
import time

# --- Configuration ---
st.set_page_config(page_title="Peblo Context Engine", layout="centered")
API_URL = "http://localhost:3000/api"

# --- Session State Management ---
if "student_id" not in st.session_state:
    st.session_state.student_id = "S001"
if "document_id" not in st.session_state:
    st.session_state.document_id = None
if "current_topic" not in st.session_state:
    st.session_state.current_topic = ""
if "quiz_questions" not in st.session_state:
    st.session_state.quiz_questions = []
if "quiz_difficulty" not in st.session_state:
    st.session_state.quiz_difficulty = ""
if "current_q_index" not in st.session_state:
    st.session_state.current_q_index = 0
if "score" not in st.session_state:
    # This is local session score, backend tracks performance score
    st.session_state.score = 0
if "performance_score" not in st.session_state:
    st.session_state.performance_score = 0
if "answered_current" not in st.session_state:
    st.session_state.answered_current = False
if "feedback" not in st.session_state:
    st.session_state.feedback = None


# --- UI Sections ---
st.title("Peblo Content & Quiz Engine 📚")
st.markdown("Upload documents -> Extract -> Generate Quizzes using Groq (Llama 3) -> Adaptive UI")

tab1, tab2, tab3 = st.tabs(["Ingest Document", "Generate Questions", "Take Quiz"])

with tab1:
    st.header("1. Upload Educational Material")
    uploaded_file = st.file_uploader("Upload PDF material", type=["pdf"])
    
    col1, col2 = st.columns(2)
    with col1:
        topic_input = st.text_input("Topic", "Shapes")
    with col2:
        grade_input = st.number_input("Grade Level", value=1, min_value=1, max_value=12)
        
    if st.button("Ingest Content"):
        if uploaded_file is not None:
            with st.spinner("Uploading and Extracting via Python AI Service..."):
                files = {"document": (uploaded_file.name, uploaded_file, "application/pdf")}
                data = {"subject": topic_input, "topic": topic_input, "grade": grade_input}
                
                try:
                    response = requests.post(f"{API_URL}/ingest", files=files, data=data)
                    response.raise_for_status()
                    res_json = response.json()
                    st.success(f"Success! Extracted {res_json['chunksProcessed']} chunks.")
                    
                    st.session_state.document_id = res_json['documentId']
                    st.session_state.current_topic = topic_input
                    
                except Exception as e:
                    st.error(f"Error during ingestion: {e}")
        else:
            st.warning("Please select a file first.")


with tab2:
    st.header("2. Generate Adaptive Quiz")
    if not st.session_state.document_id:
        st.info("Upload and Ingest a document first (Tab 1).")
    else:
        st.write(f"**Current Document ID**: `{st.session_state.document_id}`")
        if st.button("Generate Questions with AI"):
            with st.spinner("AI is generating MCQs, True/False, and Fill in the Blanks..."):
                try:
                    res = requests.post(f"{API_URL}/generate-quiz", json={"documentId": st.session_state.document_id})
                    res.raise_for_status()
                    st.success(f"Generated {res.json()['questionsGenerated']} questions!")
                except Exception as e:
                    st.error(f"Error generating questions: {e}")

with tab3:
    st.header("3. Adaptive Learning Experience")
    
    # Identify student
    st.session_state.student_id = st.text_input("Student ID (simulated login)", st.session_state.student_id)
    fetch_topic = st.text_input("Topic to Study", st.session_state.current_topic)

    if st.button("Start / Fetch Quiz from DB"):
        with st.spinner("Fetching adaptive questions..."):
            try:
                res = requests.get(f"{API_URL}/quiz", params={"topic": fetch_topic, "studentId": st.session_state.student_id, "limit": 5})
                res.raise_for_status()
                data = res.json()
                st.session_state.quiz_questions = data.get('questions', [])
                st.session_state.quiz_difficulty = data.get('difficulty', 'fallback/unknown')
                st.session_state.current_q_index = 0
                st.session_state.score = 0
                st.session_state.answered_current = False
                st.session_state.feedback = None
                
            except Exception as e:
                st.error(f"Could not fetch quiz. Do you have generated questions for this topic?: {e}")

    # --- Quiz Rendering Logic ---
    st.divider()
    
    questions = st.session_state.quiz_questions
    if len(questions) > 0:
        st.subheader(f"Current Difficulty Level: {st.session_state.quiz_difficulty.upper()}")
        st.metric("Your Performance Score", st.session_state.performance_score)
        
        idx = st.session_state.current_q_index
        
        if idx < len(questions):
            q = questions[idx]
            
            st.markdown(f"**Question {idx+1}/{len(questions)}:** {q['questionText']}")
            
            # Render input based on Question Type
            user_answer = ""
            if q['type'] == 'MCQ':
                user_answer = st.radio("Select an option:", q['options'], key=f"q_{idx}")
            elif q['type'] == 'TRUE_FALSE':
                user_answer = st.radio("True or False:", ["True", "False"], key=f"q_{idx}")
            elif q['type'] == 'FILL_IN_BLANK':
                user_answer = st.text_input("Type your answer here:", key=f"q_{idx}")
                
            # Submit Answer
            if st.button("Submit Answer", disabled=st.session_state.answered_current):
                if not user_answer:
                    st.warning("Please provide an answer first.")
                else:
                    try:
                        res = requests.post(f"{API_URL}/submit-answer", json={
                            "studentId": st.session_state.student_id,
                            "questionId": q['_id'],
                            "selectedAnswer": user_answer
                        })
                        payload = res.json()
                        st.session_state.answered_current = True
                        
                        is_correct = payload.get('correct')
                        actual = payload.get('actualCorrectAnswer')
                        perf_score = payload.get('newPerformanceScore')
                        new_diff = payload.get('newDifficultyState')
                        
                        st.session_state.performance_score = perf_score
                        
                        if is_correct:
                            st.session_state.score += 1
                            st.session_state.feedback = "✅ Correct! Great job."
                        else:
                            st.session_state.feedback = f"❌ Incorrect. The right answer was: **{actual}**"
                            
                        st.session_state.quiz_difficulty = new_diff
                        st.rerun()

                    except Exception as e:
                        st.error("Failed to submit answer.")
            
            # Show feedback block
            if st.session_state.feedback:
                st.info(st.session_state.feedback)
                if st.button("Next Question"):
                    st.session_state.current_q_index += 1
                    st.session_state.answered_current = False
                    st.session_state.feedback = None
                    st.rerun()
                    
        else:
            st.success(f"Quiz Complete! You answered {st.session_state.score} / {len(questions)} questions correctly in this bout.")
            if st.button("Fetch Next Set of Questions (Adaptive)"):
                st.session_state.quiz_questions = []
                st.session_state.current_q_index = 0
                st.session_state.score = 0
                st.session_state.answered_current = False
                st.rerun()
    else:
        st.write("No active quiz. Generate questions and fetch them to start.")

