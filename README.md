# Contract GraphRAG System

Automatically detect and map relationships between contract documents using Google Gemini AI.

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Set up Gemini API key in `.env`:
```
GEMINI_API_KEY=your_key_here
```

3. Run the server:
```bash
python main.py
```

## Usage

### 1. Upload Documents
```bash
curl -X POST "http://localhost:8000/upload" \
  -F "file=@MSA.pdf" \
  -F "doc_id=MSA"
```

### 2. Detect Relationships
```bash
curl -X POST "http://localhost:8000/detect-relationships"
```

### 3. Get Graph Data
```bash
curl "http://localhost:8000/graph"
```

## API Endpoints

- `POST /upload` - Upload a PDF document
- `POST /detect-relationships` - Analyze all documents and detect relationships
- `GET /documents` - List all documents
- `GET /relationships` - List all relationships
- `GET /relationships/{doc_id}` - Get relationships for specific document
- `GET /graph` - Get graph data (nodes and edges)
- `DELETE /reset` - Reset database