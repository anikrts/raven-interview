# Datasheet Backend Assignment

A large part of working at Raven is to extract knowledge and insights from a factory plant's documentation. In this example, you are going to extract structured fields from a process datasheet.

These structured fields can then be used for other applications like search, technical bid evaluation and more.

## Context

A process datasheet is a structured technical document that spells out what the equipment does and under what conditions (flows, temperatures, pressures, materials, etc). See the PDF files in the repo.

You can imagine a search agent using the knowledge in form of queries:
- What is the material for impeller in pump P300228?
- For P300228, what fluid is pumped, and what are the nominal and maximum flow rates?
- For P300228, whether the pump will corrode / erode over time?
- For P600173, what estimated efficiency of the motor?

Extracting process datasheets requires a few challenges: handling complex layouts, performance curves and more. In this assignment, you are going to work with a few simplified datasheets to extract relevant information.

## What You'll Build

1. **Extraction pipeline** — ingest a datasheet PDF, produce structured fields with citations.
2. **HITL feedback loop** — a web interface to review/correct extractions and explain how feedback will be used to improve the pipeline (can be manual or automated).

## Inputs Provided

Four datasheets: - `pds-P718.pdf`, `pds-P818.pdf`, `pds-P300228.pdf`, `pds-P600173.pdf`

## Output Schema

You are free to define the output schema on your own. However, note that it must be:
- generic enough to support a wide variety of fields
- generic enough to support a wide variety of use cases

Prefer schemas that balance flexibility with queryability and provenance.

## Logistics

- **Time:** 24 hours.
- **Tools:** Anything.
- **Stack:** Anything.
- **Submission:** Create a private fork of this github repo, and share it with the evaluator at the end of the task.

In your submission, present:
- A recorded demo of the appplication
- A write-up explaining: architecture, trade-offs, evaluation and cost metrics, future improvements.

If you are unsure, ask questions to clarify whether something is allowed.

## Evaluation Criteria

You will be evaluated on the following metrics:
- Extraction quality: accuracy, coverage
- Reliability and cost: cost per doc, understanding of failure modes
- Human-in-the-loop: how feedback is used to improve results and how ergonomic is it to provide feedback
- Communication: conciseness, clarity and the ability to explain yourself.

We are not expecting production-grade accuracy or model training. We care most about engineering judgment, system design, reliability, evaluation, and thoughtful trade-offs.

## What We're Not Looking For

Do not invest effort in:
- Authentication
- Deployment
- Fancy UI: beyond ergonomics for HITL interface

---

## Assignment Submission Write-up

### Architecture
- **Backend:** FastAPI handles file uploads and coordinates the extraction pipeline.
- **Extraction Pipeline:** I used PaddleOCR and PPStructure to extract text and tables. To pair keys and values, I implemented an anchor-based spatial heuristic that matches bounding boxes based on proximity.
- **Query Matching:** I used `jina-embeddings-v3` to encode the extracted keys. When a query comes in, it's matched against these keys using cosine similarity to find the best pair.
- **Frontend:** Built with React and Vite. It lets users upload PDFs, run queries, and see the extracted results with bounding box overlays on the original document.
- **HITL Feedback Loop:** Added inline editing to the query results. Users can click thumbs up if the extraction is correct, or edit the value directly. This gets sent back to `POST /feedback` and appended to a local `feedback_log.json`.

### Trade-offs
- **Heuristics vs LLMs:** I went with spatial heuristics instead of sending text to an LLM. It's much faster, costs nothing in API fees, and avoids hallucination issues. However, a significant **weakness** is that the current spatial anchor logic relies on a pre-decided, hardcoded list of known keywords (like "flowrate", "pressure", etc.) to identify keys. This means it lacks the generalized zero-shot extraction capabilities of an LLM for entirely unexpected fields.
- **Local JSON vs Database:** I used a simple JSON file for the feedback log to keep the project lightweight and avoid setting up a database for the assignment scope.
- **OCR vs Native PDF Text:** Converting PDFs to images and running OCR handles weird layouts and scanned docs better than standard text extraction libraries like pdfplumber, even though it's heavier on compute.

### Evaluation and Cost Metrics
- **Cost Metrics:** Since everything runs locally (PaddleOCR, Jina Embeddings), the variable cost per document is $0.
- **Latency:** OCR takes a few seconds per page depending on CPU.
- **Accuracy Evaluation:** We can track the ratio of correct extractions vs manual corrections in the feedback logs to measure real-world accuracy over time.

### Future Improvements
- **Fine-Tuning:** The feedback data can be used to fine-tune the Jina embedding model to better map custom queries to document keys, or to tweak the spatial search radiuses.
- **LLM Fallback:** Could wire up an LLM strictly as a fallback for low-confidence OCR reads or highly complex tables.
- **Database:** Move the feedback log to Postgres and build a small admin view to review and accept corrections.

### Setup & Run Instructions

**Backend**
1. Navigate to the `backend` directory.
2. Install dependencies: `pip install -r ../requirements.txt`
3. Run the FastAPI server: `python main.py`
*(Note: the first run will download the PaddleOCR models which takes a few minutes).*

**Frontend**
1. Navigate to the `frontend-vite` directory.
2. Install dependencies: `npm install`
3. Start the dev server: `npm run dev`
4. Open the displayed `localhost` URL in your browser.