"""
FastAPI application for contract relationship detection.
"""

from fastapi import FastAPI, UploadFile, File, Depends, HTTPException
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from pathlib import Path
import shutil
from typing import List

from config import Config
from pdf_extractor import extract_text_from_pdf, extract_metadata_from_pdf
from relationship_detector import detect_relationships_batch, extract_entities_from_document
from database import (
    init_database, get_db, save_document, save_relationships,
    get_all_documents, get_relationships_for_document, get_all_relationships,
    Document, Relationship
)

# Initialize FastAPI
app = FastAPI(title="Contract GraphRAG API")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database
init_database()

@app.get("/health")
def health_check():
    """Health check endpoint."""
    return {"status": "ok", "message": "Contract GraphRAG API is running."}

@app.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    doc_id: str = None,
    db: Session = Depends(get_db)
):
    """
    Upload a PDF contract document.
    
    - Extracts text from PDF
    - Extracts entities using Gemini
    - Saves to database
    """
    
    # Generate doc_id if not provided
    if not doc_id:
        doc_id = Path(file.filename).stem
    
    # Save uploaded file
    file_path = Path(Config.UPLOAD_DIR) / file.filename
    with file_path.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    # Extract text
    print(f"[UPLOAD] Extracting text from {file.filename.encode('ascii', 'ignore').decode('ascii')}...")
    text_content = extract_text_from_pdf(str(file_path))

    if not text_content:
        print(f"[ERROR] Failed to extract text from {file.filename.encode('ascii', 'ignore').decode('ascii')}")
        raise HTTPException(status_code=400, detail="Failed to extract text from PDF")

    print(f"[UPLOAD] Extracted {len(text_content)} characters from {file.filename.encode('ascii', 'ignore').decode('ascii')}")

    # Extract metadata
    metadata = extract_metadata_from_pdf(str(file_path))

    # Extract entities using Gemini
    print(f"[GEMINI] Extracting entities from {file.filename.encode('ascii', 'ignore').decode('ascii')}...")
    entities = extract_entities_from_document(doc_id, text_content)
    print(f"[GEMINI] Extracted entities: {entities.get('document_type', 'unknown')} - Parties: {len(entities.get('parties', []))}")

    # Save to database
    save_document(
        db=db,
        doc_id=doc_id,
        filename=file.filename,
        file_path=str(file_path),
        text_content=text_content,
        entities=entities,
        metadata=metadata
    )

    print(f"[SUCCESS] Document '{doc_id.encode('ascii', 'ignore').decode('ascii')}' saved to database")

    return {
        "message": "Document uploaded successfully",
        "doc_id": doc_id,
        "filename": file.filename,
        "page_count": metadata.get('page_count', 0),
        "entities": entities
    }


@app.post("/detect-relationships")
async def detect_relationships(db: Session = Depends(get_db)):
    """
    Analyze all uploaded documents and detect relationships using Gemini.
    
    This processes all documents in the database and finds connections.
    """
    
    # Get all documents
    documents = get_all_documents(db)

    print(f"[ANALYZE] Starting relationship detection for {len(documents)} documents")

    if len(documents) < 2:
        print(f"[ANALYZE] Need at least 2 documents (found {len(documents)})")
        return {
            "message": "Need at least 2 documents to detect relationships",
            "document_count": len(documents)
        }

    # Prepare documents for Gemini
    doc_data = [
        {
            "doc_id": doc.doc_id,
            "text": doc.text_content
        }
        for doc in documents
    ]

    print(f"[GEMINI] Sending {len(documents)} documents to Gemini API for analysis...")

    # Call Gemini to detect relationships
    relationships = detect_relationships_batch(doc_data)

    print(f"[GEMINI] Received {len(relationships)} relationships from Gemini")

    # Save relationships to database
    if relationships:
        save_relationships(db, relationships)
        print(f"[SUCCESS] Saved {len(relationships)} relationships to database")
    else:
        print(f"[WARN] No relationships detected")

    return {
        "message": "Relationship detection complete",
        "document_count": len(documents),
        "relationships_found": len(relationships),
        "relationships": relationships
    }


@app.get("/documents")
async def list_documents(db: Session = Depends(get_db)):
    """List all uploaded documents."""
    documents = get_all_documents(db)
    
    return {
        "count": len(documents),
        "documents": [
            {
                "doc_id": doc.doc_id,
                "filename": doc.filename,
                "page_count": doc.page_count,
                "uploaded_at": doc.uploaded_at.isoformat(),
                "entities": doc.entities
            }
            for doc in documents
        ]
    }


@app.get("/relationships")
async def list_relationships(db: Session = Depends(get_db)):
    """Get all detected relationships."""
    relationships = get_all_relationships(db)
    
    return {
        "count": len(relationships),
        "relationships": [
            {
                "id": rel.id,
                "source": rel.source_doc,
                "target": rel.target_doc,
                "type": rel.relationship_type,
                "category": rel.category,
                "evidence": rel.evidence,
                "confidence": rel.confidence,
                "entity": rel.entity
            }
            for rel in relationships
        ]
    }


@app.get("/relationships/{doc_id}")
async def get_document_relationships(doc_id: str, db: Session = Depends(get_db)):
    """Get all relationships for a specific document."""
    relationships = get_relationships_for_document(db, doc_id)
    
    return {
        "doc_id": doc_id,
        "relationship_count": len(relationships),
        "relationships": [
            {
                "id": rel.id,
                "source": rel.source_doc,
                "target": rel.target_doc,
                "type": rel.relationship_type,
                "category": rel.category,
                "evidence": rel.evidence,
                "confidence": rel.confidence,
                "entity": rel.entity
            }
            for rel in relationships
        ]
    }


@app.get("/graph")
async def get_graph_data(db: Session = Depends(get_db)):
    """
    Get graph data in format suitable for visualization.
    Returns nodes and edges.
    """
    documents = get_all_documents(db)
    relationships = get_all_relationships(db)
    
    # Build nodes
    nodes = [
        {
            "id": doc.doc_id,
            "label": doc.doc_id,
            "filename": doc.filename,
            "type": doc.entities.get('document_type', 'unknown'),
            "entities": doc.entities
        }
        for doc in documents
    ]
    
    # Build edges
    edges = [
        {
            "from": rel.source_doc,
            "to": rel.target_doc,
            "type": rel.relationship_type,
            "category": rel.category,
            "evidence": rel.evidence,
            "confidence": rel.confidence,
            "entity": rel.entity
        }
        for rel in relationships
    ]
    
    return {
        "nodes": nodes,
        "edges": edges
    }


@app.delete("/reset")
async def reset_database(db: Session = Depends(get_db)):
    """Delete all documents and relationships (for testing)."""
    db.query(Relationship).delete()
    db.query(Document).delete()
    db.commit()
    
    return {"message": "Database reset complete"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)