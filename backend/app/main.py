
import json
import uuid

from pathlib import Path
from fastapi import FastAPI, UploadFile, File, HTTPException

from app.ingestion.pdf_loader import extract_pdf
from app.ingestion.chunker import create_chunks

app = FastAPI(
    title="NEXUS AI",
    description="Multimodal Agentic Research Intelligence System",
    version="0.1.0"
)

BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "data" / "uploads"
PROCESSED_DIR = BASE_DIR / "data" / "processed"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)


@app.get("/")
def home():
    return {
        "project": "NEXUS AI",
        "message": "Welcome to NEXUS AI",
        "status": "Running"
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.post("/documents/upload")
async def upload_document(file: UploadFile = File(...)):

    if not file.filename or Path(file.filename).suffix.lower() != ".pdf":
        raise HTTPException(status_code=400, detail="Only PDF files are allowed.")

    content = await file.read()

    if not content:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")

    if len(content) > 20 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="PDF must be smaller than 20 MB.")

    if not content.startswith(b"%PDF-"):
        raise HTTPException(status_code=400, detail="Invalid PDF file.")

    document_id = str(uuid.uuid4())
    pdf_path = UPLOAD_DIR / f"{document_id}.pdf"

    pdf_path.write_bytes(content)

    try:
        pages = extract_pdf(str(pdf_path))

        if not pages:
            pdf_path.unlink(missing_ok=True)
            raise HTTPException(
                status_code=422,
                detail="No extractable text found. Scanned PDFs are not supported yet."
            )

        chunks = create_chunks(pages)

        result = {
            "document_id": document_id,
            "filename": Path(file.filename).name,
            "total_pages": len(pages),
            "total_chunks": len(chunks),
            "pages": pages,
            "chunks": chunks
        }

        json_path = PROCESSED_DIR / f"{document_id}.json"

        json_path.write_text(
            json.dumps(result, indent=4, ensure_ascii=False),
            encoding="utf-8"
        )

        return {
            "message": "PDF uploaded and processed successfully.",
            "document_id": document_id,
            "filename": result["filename"],
            "total_pages": result["total_pages"],
            "total_chunks": result["total_chunks"]
        }

    except HTTPException:
        raise

    except Exception as error:
        pdf_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=500,
            detail=f"PDF processing failed: {str(error)}"
        )


@app.get("/documents/{document_id}")
def get_document(document_id: str):

    try:
        uuid.UUID(document_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid document ID.")

    json_path = PROCESSED_DIR / f"{document_id}.json"

    if not json_path.exists():
        raise HTTPException(status_code=404, detail="Document not found.")

    return json.loads(json_path.read_text(encoding="utf-8"))


@app.get("/documents/{document_id}/chunks")
def get_document_chunks(document_id: str):

    try:
        uuid.UUID(document_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid document ID.")

    json_path = PROCESSED_DIR / f"{document_id}.json"

    if not json_path.exists():
        raise HTTPException(status_code=404, detail="Document not found.")

    data = json.loads(json_path.read_text(encoding="utf-8"))

    return {
        "document_id": document_id,
        "total_chunks": data["total_chunks"],
        "chunks": data["chunks"]
    }
