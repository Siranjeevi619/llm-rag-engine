# Peblo AI Backend Challenge

An AI-powered backend system capable of ingesting educational PDFs, extracting text, generating structured interactive quizzes via an LLM, and serving them adaptively.

## System Architecture
This solution utilizes a microservices approach:
1. **Express API (Node.js & MongoDB)**: Acts as the primary application server. It manages the database (Mongoose), implements the adaptive difficulty logic, and exposes the public RESTful APIs.
2. **Python AI Service (FastAPI)**: Operates as a background NLP engine. It uses `PyMuPDF` to chunk PDFs accurately and utilizes the **Groq API (Meta Llama 3)** to generate high-speed, structured JSON quiz questions securely.

## Prerequisite Setup
- **Node.js** (v18+)
- **Python** (v3.10+)
- **MongoDB** running locally (`127.0.0.1:27017`) or a free Atlas URI.
- **Groq API Key**: Go to console.groq.com and generate a free API key for Meta Llama 3 8B.

## Setup Instructions

### 1. Configure Environments

Copy the root `.env.example` into both individual project directories and replace the values:

```bash
cp .env.example express-api/.env
cp .env.example python-ai/.env
```

### 2. Run the Express Backend

```bash
cd express-api
npm install
node server.js
```
The Express server will start on `http://localhost:3000`.

### 3. Run the Python AI Service

```bash
cd python-ai
python -m venv venv
# On Windows: .\venv\Scripts\activate
# On Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
python main.py
```
The FastAPI AI service will start on `http://localhost:8000`.

### 4. Run the Streamlit UI

```bash
cd streamlit-ui
python -m venv venv
# On Windows: .\venv\Scripts\activate
# On Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```
The Interactive Web UI will open in your browser automatically at `http://localhost:8501`.

## API Endpoints

### `POST /api/ingest`
Uploads a PDF, chunks it in Python, and saves it.
- **Content-Type**: `multipart/form-data`
- **Body**: `document` (File), `subject` (String)

### `POST /api/generate-quiz`
Asks the LLM to generate MCQ, True/False, and Fill-in-the-blanks against the chunked document.
- **Content-Type**: `application/json`
- **Body**: `{ "documentId": "<mongo_doc_id>" }`

### `GET /api/quiz?topic=X&studentId=Y`
Fetches questions based dynamically on the student's recorded difficulty metric for that topic.

### `POST /api/submit-answer`
Submits an answer and adjusts the student's difficulty profile contextually.
- **Body**: `{ "studentId": "...", "questionId": "...", "selectedAnswer": "..." }`

## Adaptive Difficulty Logic
The Express system holds a `StudentPerformance` model. Correct answers increment a `performanceScore`, incorrect ones decrement it.
- `score > 2` -> serves "hard" questions.
- `score < -2` -> serves "easy" questions.
- otherwise -> serves "medium".
