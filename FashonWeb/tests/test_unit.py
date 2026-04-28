"""Unit tests for classification service and utilities."""

import json
import pytest

from app.backend.schemas import ClassificationData
from app.backend.services.classifier import ClassificationService
from app.backend.utils.exceptions import ClassificationError, ImageProcessingError


class TestClassificationService:
    """Unit tests for ClassificationService."""

    def test_extract_json_plain(self):
        """Test extracting plain JSON."""
        service = ClassificationService.__new__(ClassificationService)
        text = '{"garment_type": "dress", "color": "red"}'
        result = service.extract_json(text)
        assert result["garment_type"] == "dress"
        assert result["color"] == "red"

    def test_extract_json_with_markdown_fences(self):
        """Test extracting JSON with markdown code fences."""
        service = ClassificationService.__new__(ClassificationService)
        text = '```json\n{"garment_type": "jacket"}\n```'
        result = service.extract_json(text)
        assert result["garment_type"] == "jacket"

    def test_extract_json_with_plain_fences(self):
        """Test extracting JSON with plain code fences."""
        service = ClassificationService.__new__(ClassificationService)
        text = '```\n{"color": "blue"}\n```'
        result = service.extract_json(text)
        assert result["color"] == "blue"

    def test_extract_json_embedded_in_text(self):
        """Test extracting JSON embedded in text."""
        service = ClassificationService.__new__(ClassificationService)
        text = 'Here is the result: {"garment_type": "trousers"} Hope that helps!'
        result = service.extract_json(text)
        assert result["garment_type"] == "trousers"

    def test_extract_json_with_whitespace(self):
        """Test extracting JSON with surrounding whitespace."""
        service = ClassificationService.__new__(ClassificationService)
        text = '   \n  {"season": "summer"}  \n  '
        result = service.extract_json(text)
        assert result["season"] == "summer"

    def test_extract_json_invalid(self):
        """Test that invalid JSON raises ClassificationError."""
        service = ClassificationService.__new__(ClassificationService)
        with pytest.raises(ClassificationError):
            service.extract_json("This is not JSON at all.")

    def test_extract_json_malformed(self):
        """Test that malformed JSON raises ClassificationError."""
        service = ClassificationService.__new__(ClassificationService)
        with pytest.raises(ClassificationError):
            service.extract_json('{"key": }')

    def test_normalize_classification_complete(self):
        """Test normalizing complete classification data."""
        service = ClassificationService.__new__(ClassificationService)
        data = {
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
            "description": "A white dress"
        }
        result = service.normalize_classification(data)
        assert isinstance(result, ClassificationData)
        assert result.garment_type == "dress"
        assert result.color == "white"

    def test_normalize_classification_with_missing_fields(self):
        """Test normalizing classification with missing fields."""
        service = ClassificationService.__new__(ClassificationService)
        data = {
            "garment_type": "dress",
            "color": "red"
        }
        result = service.normalize_classification(data)
        assert result.garment_type == "dress"
        assert result.color == "red"
        assert result.style == "unknown"  # Missing field should be "unknown"
        assert result.material == "unknown"

    def test_normalize_classification_with_none_and_empty_strings(self):
        """Test normalizing classification with None and empty strings."""
        service = ClassificationService.__new__(ClassificationService)
        data = {
            "garment_type": None,
            "style": "",
            "color": "   ",
        }
        result = service.normalize_classification(data)
        assert result.garment_type == "unknown"
        assert result.style == "unknown"
        assert result.color == "unknown"


class TestClassificationSchema:
    """Unit tests for ClassificationData schema."""

    def test_classification_data_valid(self):
        """Test creating valid ClassificationData."""
        data = ClassificationData(
            garment_type="dress",
            style="casual",
            material="cotton",
            color="white",
            pattern="solid",
            season="summer",
            occasion="casual",
            consumer_profile="young",
            trend_notes="trendy",
            location_context="urban",
            description="A dress"
        )
        assert data.garment_type == "dress"
        assert data.color == "white"

    def test_classification_data_json_schema(self):
        """Test ClassificationData JSON schema generation."""
        schema = ClassificationData.model_json_schema()
        assert "properties" in schema
        assert "garment_type" in schema["properties"]
        assert "required" in schema
        assert len(schema["required"]) == 11
