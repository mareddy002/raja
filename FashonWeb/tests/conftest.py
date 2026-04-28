"""Pytest configuration and shared fixtures for all tests."""

import json
import os
import sys
from pathlib import Path
from typing import Generator
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

# Add backend to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "app" / "backend"))

from app.backend.database import Base, get_db
from app.backend.main import app
from app.backend.models import Annotation, Garment


@pytest.fixture(scope="function")
def db() -> Generator[Session, None, None]:
    """Get a database session for testing with the actual database."""
    from sqlalchemy import delete
    from app.backend.database import SessionLocal
    
    session = SessionLocal()
    
    try:
        yield session
    finally:
        # Clean up after test
        session.execute(delete(Annotation))
        session.execute(delete(Garment))
        session.commit()
        session.close()


@pytest.fixture(scope="session", autouse=True)
def setup_test_database():
    """Set up the test database before running tests."""
    from app.backend.database import init_db as real_init_db
    # Initialize the actual database with tables
    real_init_db()
    yield


@pytest.fixture(scope="function")
def client():
    """Create a TestClient with the actual database."""
    # Create TestClient (will use the actual database)
    test_client = TestClient(app)
    
    yield test_client
    
    # Clean up data after each test
    # Clear all tables
    from sqlalchemy import delete
    from app.backend.models import Garment, Annotation
    from app.backend.database import get_db, SessionLocal
    
    session = SessionLocal()
    try:
        session.execute(delete(Annotation))
        session.execute(delete(Garment))
        session.commit()
    finally:
        session.close()


@pytest.fixture
def sample_garment(db: Session) -> Garment:
    """Create a sample garment for testing."""
    garment = Garment(
        filename="sample_dress.jpg",
        image_path="abc123def456.jpg",
        garment_type="dress",
        style="casual",
        material="cotton",
        color="white",
        pattern="solid",
        season="summer",
        occasion="casual",
        consumer_profile="young professionals",
        trend_notes="eco-friendly sustainable fashion",
        location_context="urban market",
        description="A simple white cotton dress perfect for summer casual occasions.",
        raw_json=json.dumps({
            "garment_type": "dress",
            "style": "casual",
            "material": "cotton",
            "color": "white",
            "pattern": "solid",
            "season": "summer",
            "occasion": "casual",
            "consumer_profile": "young professionals",
            "trend_notes": "eco-friendly sustainable fashion",
            "location_context": "urban market",
            "description": "A simple white cotton dress perfect for summer casual occasions."
        })
    )
    db.add(garment)
    db.commit()
    db.refresh(garment)
    return garment


@pytest.fixture
def sample_garments(db: Session) -> list:
    """Create multiple sample garments for testing filters and search."""
    garments_data = [
        {
            "filename": "dress1.jpg",
            "image_path": "dress1.jpg",
            "garment_type": "dress",
            "style": "casual",
            "material": "cotton",
            "color": "white",
            "pattern": "solid",
            "season": "summer",
            "occasion": "casual",
            "consumer_profile": "young professionals",
            "trend_notes": "trending",
            "location_context": "urban",
            "description": "White cotton dress"
        },
        {
            "filename": "jacket1.jpg",
            "image_path": "jacket1.jpg",
            "garment_type": "jacket",
            "style": "formal",
            "material": "wool",
            "color": "black",
            "pattern": "solid",
            "season": "winter",
            "occasion": "work",
            "consumer_profile": "professionals",
            "trend_notes": "classic",
            "location_context": "office",
            "description": "Black wool jacket"
        },
        {
            "filename": "shirt1.jpg",
            "image_path": "shirt1.jpg",
            "garment_type": "shirt",
            "style": "casual",
            "material": "linen",
            "color": "blue",
            "pattern": "striped",
            "season": "spring",
            "occasion": "casual",
            "consumer_profile": "everyone",
            "trend_notes": "minimalist",
            "location_context": "beach",
            "description": "Blue striped linen shirt"
        },
    ]

    garments = []
    for data in garments_data:
        garment = Garment(**data)
        db.add(garment)
        garments.append(garment)

    db.commit()
    for g in garments:
        db.refresh(g)

    return garments


@pytest.fixture
def sample_annotation(db: Session, sample_garment: Garment) -> Annotation:
    """Create a sample annotation for testing."""
    annotation = Annotation(
        garment_id=sample_garment.id,
        tags="designer-favorite, spring-collection",
        notes="Looks great with the matching jacket"
    )
    db.add(annotation)
    db.commit()
    db.refresh(annotation)
    return annotation


@pytest.fixture
def mock_classifier():
    """Mock the classifier service to avoid calling OpenAI API."""
    from app.backend.schemas import ClassificationData

    classifier_mock = MagicMock()
    classifier_mock.classify_image.return_value = ClassificationData(
        garment_type="dress",
        style="casual",
        material="cotton",
        color="white",
        pattern="solid",
        season="summer",
        occasion="casual",
        consumer_profile="young professionals",
        trend_notes="eco-friendly",
        location_context="urban",
        description="A simple white cotton dress"
    )
    return classifier_mock


@pytest.fixture
def mock_openai_client():
    """Mock the OpenAI client."""
    mock_client = MagicMock()
    mock_response = MagicMock()
    mock_choice = MagicMock()
    mock_message = MagicMock()

    mock_message.content = json.dumps({
        "garment_type": "dress",
        "style": "casual",
        "material": "cotton",
        "color": "white",
        "pattern": "solid",
        "season": "summer",
        "occasion": "casual",
        "consumer_profile": "young professionals",
        "trend_notes": "eco-friendly",
        "location_context": "urban",
        "description": "A simple white cotton dress"
    })
    mock_choice.message = mock_message
    mock_response.choices = [mock_choice]
    mock_response.usage.total_tokens = 150

    mock_client.chat.completions.create.return_value = mock_response

    return mock_client
