"""Integration tests for API endpoints and database operations."""

import json
import pytest
from fastapi import status
from sqlalchemy.orm import Session

from app.backend.models import Annotation, Garment


class TestGarmentEndpoints:
    """Integration tests for garment endpoints."""

    def test_get_all_garments_empty(self, client):
        """Test getting all garments when database is empty."""
        response = client.get("/api/all")
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["items"] == []
        assert data["total"] == 0
        assert data["limit"] == 100
        assert data["offset"] == 0

    def test_get_all_garments_with_data(self, client, sample_garments):
        """Test getting all garments with data."""
        response = client.get("/api/all")
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert len(data["items"]) == 3
        assert data["total"] == 3

    def test_get_all_garments_pagination(self, client, sample_garments):
        """Test pagination of garments."""
        response = client.get("/api/all?limit=2&offset=0")
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert len(data["items"]) == 2
        assert data["limit"] == 2
        assert data["offset"] == 0

    def test_get_garment_by_id(self, client, sample_garment):
        """Test getting a specific garment."""
        response = client.get(f"/api/garment/{sample_garment.id}")
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["id"] == sample_garment.id
        assert data["garment_type"] == "dress"
        assert data["color"] == "white"

    def test_get_garment_not_found(self, client):
        """Test getting non-existent garment returns 404."""
        response = client.get("/api/garment/999")
        assert response.status_code == status.HTTP_404_NOT_FOUND


class TestSearchEndpoint:
    """Integration tests for search endpoint."""

    def test_search_empty_query(self, client, sample_garments):
        """Test search with no filters returns all garments."""
        response = client.get("/api/search")
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["total"] == 3

    def test_search_by_garment_type(self, client, sample_garments):
        """Test filtering by garment type."""
        response = client.get("/api/search?garment_type=dress")
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert len(data["items"]) == 1
        assert data["items"][0]["garment_type"] == "dress"

    def test_search_by_color(self, client, sample_garments):
        """Test filtering by color."""
        response = client.get("/api/search?color=black")
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert len(data["items"]) == 1
        assert data["items"][0]["color"] == "black"

    def test_search_by_multiple_filters(self, client, sample_garments):
        """Test filtering by multiple attributes."""
        response = client.get("/api/search?garment_type=dress&color=white&style=casual")
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert len(data["items"]) == 1

    def test_search_full_text(self, client, sample_garments):
        """Test full-text search in description."""
        response = client.get("/api/search?q=cotton")
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert len(data["items"]) >= 1

    def test_search_no_results(self, client, sample_garments):
        """Test search with no matching results."""
        response = client.get("/api/search?color=purple")
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert len(data["items"]) == 0


class TestFilterValuesEndpoint:
    """Integration tests for filter values endpoint."""

    def test_get_filter_values_empty(self, client):
        """Test getting filter values from empty database."""
        response = client.get("/api/filters")
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["garment_types"] == []
        assert data["colors"] == []

    def test_get_filter_values_with_data(self, client, sample_garments):
        """Test getting filter values from populated database."""
        response = client.get("/api/filters")
        assert response.status_code == status.HTTP_200_OK
        data = response.json()

        assert len(data["garment_types"]) == 3
        assert "dress" in data["garment_types"]
        assert "jacket" in data["garment_types"]

        assert len(data["colors"]) == 3
        assert "white" in data["colors"]
        assert "black" in data["colors"]


class TestAnnotationEndpoints:
    """Integration tests for annotation endpoints."""

    def test_add_annotation(self, client, sample_garment):
        """Test adding an annotation to a garment."""
        response = client.post(
            f"/api/annotate/{sample_garment.id}",
            json={
                "tags": "spring, trending",
                "notes": "Great for casual outings"
            }
        )
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["garment_id"] == sample_garment.id
        assert data["tags"] == "spring, trending"
        assert data["notes"] == "Great for casual outings"

    def test_add_annotation_to_nonexistent_garment(self, client):
        """Test adding annotation to non-existent garment returns 404."""
        response = client.post(
            "/api/annotate/999",
            json={"tags": "test"}
        )
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_get_annotations(self, client, sample_garment, sample_annotation):
        """Test getting annotations for a garment."""
        response = client.get(f"/api/garment/{sample_garment.id}/annotations")
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert len(data) == 1
        assert data[0]["tags"] == "designer-favorite, spring-collection"

    def test_get_annotations_none(self, client, sample_garment):
        """Test getting annotations when none exist."""
        response = client.get(f"/api/garment/{sample_garment.id}/annotations")
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data == []


class TestDeleteEndpoint:
    """Integration tests for delete endpoint."""

    def test_delete_garment(self, client, sample_garment):
        """Test soft deleting a garment."""
        garment_id = sample_garment.id
        response = client.delete(f"/api/garment/{garment_id}")
        assert response.status_code == status.HTTP_204_NO_CONTENT

    def test_delete_nonexistent_garment(self, client):
        """Test deleting non-existent garment returns 404."""
        response = client.delete("/api/garment/999")
        assert response.status_code == status.HTTP_404_NOT_FOUND


class TestDatabaseConstraints:
    """Integration tests for database constraints and relationships."""

    def test_garment_annotation_cascade(self, client, db: Session, sample_garment):
        """Test that deleting garment cascades to annotations."""
        # Add annotation
        annotation = Annotation(
            garment_id=sample_garment.id,
            tags="test",
            notes="test note"
        )
        db.add(annotation)
        db.commit()

        # Delete garment
        db.delete(sample_garment)
        db.commit()

        # Verify annotation is also deleted
        remaining_annotations = db.query(Annotation).filter_by(
            garment_id=sample_garment.id
        ).all()
        assert len(remaining_annotations) == 0
