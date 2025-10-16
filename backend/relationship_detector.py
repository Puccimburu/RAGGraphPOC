"""
Use Gemini API to detect relationships between documents.
"""

import google.generativeai as genai
from config import Config
import json
from typing import List, Dict

# Configure Gemini
genai.configure(api_key=Config.GEMINI_API_KEY)

# Use Gemini 1.5 Flash model (latest available)
model = genai.GenerativeModel('gemini-2.0-flash')


def detect_relationships_batch(documents: List[Dict[str, str]]) -> List[Dict]:
    """
    Detect relationships between multiple documents using Gemini.
    
    Args:
        documents: List of {doc_id, text} dictionaries
        
    Returns:
        List of relationship dictionaries
    """
    
    # Build the prompt for Gemini
    prompt = f"""
You are a contract analysis AI. Analyze the following {len(documents)} contract documents and identify ALL relationships between them.

For each relationship you find, return a JSON object with:
- source: source document ID
- target: target document ID  
- type: relationship type (GOVERNED_BY, AMENDS, REFERENCES, SHARED_ENTITY, SAME_DATE, MODIFIES_FEE, DEPENDS_ON, etc.)
- evidence: the exact text that proves this relationship
- confidence: confidence score (0-100)
- category: explicit, entity, temporal, financial, or contextual

IMPORTANT RELATIONSHIP TYPES TO DETECT:

1. EXPLICIT REFERENCES:
   - "governed by [document]" → GOVERNED_BY
   - "modifies [document]" or "amends [document]" → AMENDS
   - "per [document]" or "under [document]" → REFERENCES

2. ENTITY CO-OCCURRENCE:
   - Same project name mentioned → SHARED_PROJECT
   - Same person signing → SAME_SIGNER
   - Same company/party → SAME_PARTY

3. TEMPORAL:
   - Same effective date → CONCURRENT
   - Sequential dates → PRECEDES

4. FINANCIAL:
   - Fee change mentioned → MODIFIES_FEE
   - Timeline extension → EXTENDS_TIMELINE

5. CONTEXTUAL (requires reasoning):
   - Dependencies mentioned → DEPENDS_ON
   - Enablement → ENABLED_BY

Documents to analyze:
"""
    
    # Add each document
    for doc in documents:
        prompt += f"\n\n--- DOCUMENT: {doc['doc_id']} ---\n"
        # Limit text to first 8000 chars to stay within token limits
        prompt += doc['text'][:8000]
    
    prompt += """

Return ONLY a valid JSON array of relationships. Example format:
[
  {
    "source": "SOW-2025-001",
    "target": "MSA",
    "type": "GOVERNED_BY",
    "evidence": "governed by the Master Services Agreement",
    "confidence": 98,
    "category": "explicit"
  }
]

Return empty array [] if no relationships found.
"""
    
    try:
        # Call Gemini API
        response = model.generate_content(prompt)
        response_text = response.text.strip()
        
        # Extract JSON from response (handle markdown code blocks)
        if "```json" in response_text:
            response_text = response_text.split("```json")[1].split("```")[0].strip()
        elif "```" in response_text:
            response_text = response_text.split("```")[1].split("```")[0].strip()
        
        # Parse JSON
        relationships = json.loads(response_text)
        
        return relationships
        
    except json.JSONDecodeError as e:
        print(f"Failed to parse Gemini response as JSON: {e}")
        print(f"Response was: {response_text}")
        return []
    except Exception as e:
        print(f"Error calling Gemini API: {e}")
        return []


def extract_entities_from_document(doc_id: str, text: str) -> Dict:
    """
    Extract entities from a single document using Gemini.
    
    Returns:
        dict: Extracted entities (parties, people, dates, amounts, projects)
    """
    
    prompt = f"""
Extract key entities from this contract document. Return ONLY valid JSON.

Document ID: {doc_id}

Text (first 6000 chars):
{text[:6000]}

Return a JSON object with these fields:
{{
  "document_id": "document identifier or number",
  "document_type": "MSA, SOW, Amendment, NDA, etc.",
  "parties": ["company names that are parties to contract"],
  "people": ["names of individuals mentioned/signing"],
  "dates": ["key dates in YYYY-MM-DD format"],
  "amounts": ["financial amounts mentioned"],
  "projects": ["project or platform names mentioned"],
  "locations": ["addresses or locations mentioned"]
}}

Return valid JSON only.
"""
    
    try:
        response = model.generate_content(prompt)
        response_text = response.text.strip()
        
        # Extract JSON
        if "```json" in response_text:
            response_text = response_text.split("```json")[1].split("```")[0].strip()
        elif "```" in response_text:
            response_text = response_text.split("```")[1].split("```")[0].strip()
        
        entities = json.loads(response_text)
        return entities
        
    except Exception as e:
        print(f"Error extracting entities: {e}")
        return {
            "document_id": doc_id,
            "document_type": "unknown",
            "parties": [],
            "people": [],
            "dates": [],
            "amounts": [],
            "projects": [],
            "locations": []
        }