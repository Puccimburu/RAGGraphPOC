"""
Database models and operations using SQLAlchemy.
"""

from sqlalchemy import create_engine, Column, Integer, String, Text, Float, DateTime, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
from config import Config

Base = declarative_base()
engine = create_engine(Config.DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)


class Document(Base):
    __tablename__ = "documents"
    
    id = Column(Integer, primary_key=True)
    doc_id = Column(String, unique=True, index=True)  # e.g., "SOW-2025-001"
    filename = Column(String)
    file_path = Column(String)
    text_content = Column(Text)
    entities = Column(JSON)  # Extracted entities
    page_count = Column(Integer)
    file_size = Column(Integer)
    uploaded_at = Column(DateTime, default=datetime.utcnow)


class Relationship(Base):
    __tablename__ = "relationships"
    
    id = Column(Integer, primary_key=True)
    source_doc = Column(String, index=True)
    target_doc = Column(String, index=True)
    relationship_type = Column(String)  # GOVERNED_BY, AMENDS, etc.
    category = Column(String)  # explicit, entity, temporal, financial, contextual
    evidence = Column(Text)
    confidence = Column(Float)
    entity = Column(String, nullable=True)  # For entity-based relationships
    detected_at = Column(DateTime, default=datetime.utcnow)


def init_database():
    """Create all tables."""
    Base.metadata.create_all(engine)


def get_db():
    """Get database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def save_document(db, doc_id: str, filename: str, file_path: str, 
                  text_content: str, entities: dict, metadata: dict):
    """Save document to database."""
    doc = Document(
        doc_id=doc_id,
        filename=filename,
        file_path=file_path,
        text_content=text_content,
        entities=entities,
        page_count=metadata.get('page_count', 0),
        file_size=metadata.get('file_size', 0)
    )
    db.add(doc)
    db.commit()
    return doc


def save_relationships(db, relationships: list):
    """Save multiple relationships to database."""
    for rel in relationships:
        relationship = Relationship(
            source_doc=rel['source'],
            target_doc=rel['target'],
            relationship_type=rel['type'],
            category=rel.get('category', 'unknown'),
            evidence=rel.get('evidence', ''),
            confidence=rel.get('confidence', 0),
            entity=rel.get('entity', None)
        )
        db.add(relationship)
    db.commit()


def get_all_documents(db):
    """Get all documents."""
    return db.query(Document).all()


def get_relationships_for_document(db, doc_id: str):
    """Get all relationships involving a document."""
    return db.query(Relationship).filter(
        (Relationship.source_doc == doc_id) | (Relationship.target_doc == doc_id)
    ).all()


def get_all_relationships(db):
    """Get all relationships."""
    return db.query(Relationship).all()