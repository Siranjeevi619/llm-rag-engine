import os
from fastapi import FastAPI, UploadFile, File, HTTPException
from pydantic import BaseModel, Field
from dotenv import load_dotenv
import fitz  # PyMuPDF
from typing import List

# LangChain specific imports
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_groq import ChatGroq
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import JsonOutputParser

load_dotenv()

app = FastAPI(title="Peblo AI Service")


llm = ChatGroq(
    model="llama-3.1-8b-instant",
    temperature=0.2,
)

class GenerateRequest(BaseModel):
    text_chunks: list[str]

# Define the expected Pydantic schema for LangChain's Output Parser
class QuizQuestion(BaseModel):
    type: str = Field(description="Must be 'MCQ', 'TRUE_FALSE', or 'FILL_IN_BLANK'")
    difficulty: str = Field(description="Must be 'easy', 'medium', or 'hard'")
    questionText: str = Field(description="The question prompt")
    options: List[str] = Field(description="Array of options, e.g. ['A', 'B', 'C', 'D']. Empty for FILL_IN_BLANK")
    correctAnswer: str = Field(description="The correct answer string")

# LangChain JSON output parser
parser = JsonOutputParser(pydantic_object=QuizQuestion)


@app.post("/extract")
async def extract_pdf(file: UploadFile = File(...)):
    """Extracts text from an uploaded PDF file and returns chunks using LangChain text splitters."""
    if not file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
    
    try:
        content = await file.read()
        doc = fitz.open(stream=content, filetype="pdf")
        text = ""
        for page in doc:
            text += page.get_text() + "\n"
        doc.close()
        
        # Use LangChain to intelligently chunk the text
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=100,
            length_function=len,
            is_separator_regex=False,
        )
        
        chunks = text_splitter.split_text(text)
        
        return {"chunks": chunks}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/generate")
async def generate_quiz(request: GenerateRequest):
    """Generates quiz questions using LangChain and Groq LLM from text chunks."""
    all_questions = []
    
    # LangChain prompt template
    prompt_template = PromptTemplate(
        template="""You are an expert educational content creator. Based on the following text chunk, generate exactly 3 questions: 
1 Multiple Choice Question (MCQ), 1 True/False question, and 1 Fill in the blank question.

{format_instructions}

Text chunk:
\"\"\"
{text_chunk}
\"\"\"
""",
        input_variables=["text_chunk"],
        partial_variables={"format_instructions": parser.get_format_instructions()},
    )
    
    # LCEL (LangChain Expression Language) Chain
    chain = prompt_template | llm | parser

    for idx, chunk in enumerate(request.text_chunks):
        try:
            # Invoke the chain to return the structured JSON directly
            questions = chain.invoke({"text_chunk": chunk})
            
            # Ensure we have a list of questions
            if isinstance(questions, dict):
                # If it's a single question wrap it in a list
                if 'questionText' in questions:
                    questions = [questions]
                # If it's a dict containing a list (sometimes happens with JsonOutputParser)
                elif any(isinstance(v, list) for v in questions.values()):
                    for v in questions.values():
                        if isinstance(v, list) and len(v) > 0 and 'questionText' in v[0]:
                            questions = v
                            break

            if not isinstance(questions, list):
                print(f"Warning: Unexpected format for chunk {idx}: {type(questions)}")
                continue

            # Add metadata about which chunk index it came from to help Express correlate
            for q in questions:
                q['chunkIndex'] = idx
                
            all_questions.extend(questions)
            
        except Exception as e:
            print(f"Error generating for chunk {idx}: {str(e)}")
            # If the error is an Authentication error, we should probably stop early
            if "authentication" in str(e).lower() or "401" in str(e):
                raise HTTPException(status_code=401, detail="Invalid Groq API Key. Please update your .env file.")
            continue
            
    if not all_questions:
        raise HTTPException(status_code=500, detail="Failed to generate any questions. Check server logs or API key.")
        
    return {"questions": all_questions}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
