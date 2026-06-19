import os
os.environ["PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION"] = "python"
import torch
from fastapi import FastAPI, File, UploadFile, HTTPException, Form
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import pypdfium2 as pdfium
import uvicorn
import os
import json
from extractor import process_pdf
from matcher import heuristic_key_value_grouping, query_fields

app = FastAPI(title="Datasheet Extraction Backend")

# Ensure necessary directories exist
os.makedirs("uploads", exist_ok=True)
os.makedirs("frontend", exist_ok=True)

# Mount frontend
app.mount("/app", StaticFiles(directory="frontend", html=True), name="frontend")

@app.get("/")
def read_root():
    return {"message": "Datasheet Extraction Backend API"}

@app.post("/extract")
async def extract_pdf(file: UploadFile = File(...)):
    file_path = f"uploads/{file.filename}"
    with open(file_path, "wb") as f:
        f.write(await file.read())
        
    try:
        # Run extraction
        document_data = process_pdf(file_path)
        
        # Group into key-value pairs
        extracted_pairs = heuristic_key_value_grouping(document_data)
        
        # Save pairs for later querying (in a real app, this goes to a DB)
        with open(f"uploads/{file.filename}.json", "w") as f:
            json.dump(extracted_pairs, f)
            
        pdf = pdfium.PdfDocument(file_path)
        page_count = len(pdf)
        return {"status": "success", "filename": file.filename, "extracted_pairs_count": len(extracted_pairs), "page_count": page_count}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/query")
async def query_document(document_id: str = Form(...), queries: str = Form(...)):
    # queries is a comma-separated string of queries
    file_path = f"uploads/{document_id}.json"
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Document not found or not extracted yet.")
        
    with open(file_path, "r") as f:
        extracted_pairs = json.load(f)
        
    query_list = [q.strip() for q in queries.split(",") if q.strip()]
    results = query_fields(extracted_pairs, query_list)
    
    # Integrate human-in-the-loop feedback overrides
    feedback_file = "uploads/feedback_log.json"
    overrides = {}
    if os.path.exists(feedback_file):
        with open(feedback_file, "r") as f:
            try:
                feedback_data = json.load(f)
                for fb in feedback_data:
                    # Only apply feedback for the same document
                    if fb["document_id"] == document_id:
                        overrides[fb["query"].lower()] = fb
            except Exception:
                pass
                
    for res in results:
        q_lower = res["query"].lower()
        if q_lower in overrides:
            fb = overrides[q_lower]
            res["human_verified"] = True
            if not fb["is_correct"] and fb.get("corrected_value"):
                res["extracted_value"] = fb["corrected_value"]
                if fb.get("corrected_key"):
                    res["matched_key"] = fb["corrected_key"]
                res["confidence"]["overall_score"] = 1.0 # Force 100% confidence for human corrections
            elif fb["is_correct"]:
                res["confidence"]["overall_score"] = 1.0 # Force 100% confidence for human verifications
    
    return {"document_id": document_id, "results": results}

from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class FeedbackItem(BaseModel):
    document_id: str
    query: str
    matched_key: str
    extracted_value: str
    corrected_key: Optional[str] = None
    corrected_value: Optional[str] = None
    is_correct: bool

@app.post("/feedback")
async def submit_feedback(feedback: FeedbackItem):
    feedback_file = "uploads/feedback_log.json"
    feedback_data = []
    
    if os.path.exists(feedback_file):
        with open(feedback_file, "r") as f:
            try:
                feedback_data = json.load(f)
            except json.JSONDecodeError:
                pass
                
    feedback_entry = feedback.dict()
    feedback_entry["timestamp"] = datetime.now().isoformat()
    feedback_data.append(feedback_entry)
    
    with open(feedback_file, "w") as f:
        json.dump(feedback_data, f, indent=2)
        
    return {"status": "feedback received", "recorded": True}

@app.get("/document/{document_id}/page/{page_num}")
async def get_document_page(document_id: str, page_num: int):
    file_path = f"uploads/{document_id}"
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="PDF not found")
        
    pdf = pdfium.PdfDocument(file_path)
    if page_num < 1 or page_num > len(pdf):
        raise HTTPException(status_code=400, detail="Invalid page number")
        
    page = pdf[page_num - 1]
    pil_image = page.render(scale=1).to_pil()
    
    temp_file = f"uploads/{document_id}_page_{page_num}.png"
    pil_image.save(temp_file)
    return FileResponse(temp_file)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
