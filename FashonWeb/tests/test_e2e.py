"""End-to-end tests covering full workflow: upload → classify → search."""

import io
import json
import pytest
from fastapi import status
from unittest.mock import patch, MagicMock

from app.backend.schemas import ClassificationData


class TestUploadWorkflow:
    """E2E tests for image upload and classification workflow."""

    def test_upload_and_retrieve(self, client):
        """Test uploading an image and retrieving it."""
        # Create a mock image file
        image_data = b"fake image data"
        files = {"file": ("test.jpg", io.BytesIO(image_data), "image/jpeg")}

        with patch("app.backend.services.classifier.ClassificationService.classify_image") as mock_classify:
            mock_classify.return_value = ClassificationData(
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
                description="A white cotton dress"
            )

            response = client.post("/api/upload", files=files)

        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert "id" in data
        assert data["classification"]["garment_type"] == "dress"
        assert data["classification"]["color"] == "white"

    def test_upload_invalid_file_type(self, client):
        """Test uploading invalid file type."""
        files = {"file": ("test.txt", io.BytesIO(b"not an image"), "text/plain")}
        response = client.post("/api/upload", files=files)
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_upload_then_search(self, client):
        """Test full workflow: upload then search."""
        image_data = b"fake image 1"
        files = {"file": ("dress1.jpg", io.BytesIO(image_data), "image/jpeg")}

        with patch("app.backend.services.classifier.ClassificationService.classify_image") as mock_classify:
            mock_classify.return_value = ClassificationData(
                garment_type="dress",
                style="casual",
                material="cotton",
                color="red",
                pattern="striped",
                season="summer",
                occasion="casual",
                consumer_profile="women",
                trend_notes="trendy",
                location_context="beach",
                description="A red striped dress"
            )

            upload_response = client.post("/api/upload", files=files)

        assert upload_response.status_code == status.HTTP_201_CREATED
        garment_id = upload_response.json()["id"]

        # Now search for the uploaded garment
        search_response = client.get("/api/search?color=red")
        assert search_response.status_code == status.HTTP_200_OK
        search_data = search_response.json()
        assert len(search_data["items"]) >= 1
        assert search_data["items"][0]["color"] == "red"

    def test_upload_annotate_retrieve(self, client):
        """Test uploading, annotating, and retrieving."""
        image_data = b"fake jacket"
        files = {"file": ("jacket.jpg", io.BytesIO(image_data), "image/jpeg")}

        with patch("app.backend.services.classifier.ClassificationService.classify_image") as mock_classify:
            mock_classify.return_value = ClassificationData(
                garment_type="jacket",
                style="formal",
                material="wool",
                color="black",
                pattern="solid",
                season="winter",
                occasion="work",
                consumer_profile="professionals",
                trend_notes="classic",
                location_context="office",
                description="A black wool jacket"
            )

            upload_response = client.post("/api/upload", files=files)

        garment_id = upload_response.json()["id"]

        # Add annotation
        annotation_response = client.post(
            f"/api/annotate/{garment_id}",
            json={
                "tags": "favorite, winter",
                "notes": "Perfect for presentations"
            }
        )
        assert annotation_response.status_code == status.HTTP_201_CREATED

        # Retrieve and verify
        get_response = client.get(f"/api/garment/{garment_id}")
        assert get_response.status_code == status.HTTP_200_OK
        garment = get_response.json()
        assert len(garment["annotations"]) == 1
        assert garment["annotations"][0]["tags"] == "favorite, winter"


class TestMultipleUploads:
    """E2E tests with multiple uploads."""

    def test_multiple_uploads_and_filter(self, client):
        """Test uploading multiple items and filtering."""
        test_items = [
            ("dress", "white", "summer"),
            ("jacket", "black", "winter"),
            ("shirt", "blue", "spring"),
        ]

        uploaded_ids = []

        for garment_type, color, season in test_items:
            image_data = f"image of {garment_type}".encode()
            files = {"file": (f"{garment_type}.jpg", io.BytesIO(image_data), "image/jpeg")}

            with patch("app.backend.services.classifier.ClassificationService.classify_image") as mock_classify:
                mock_classify.return_value = ClassificationData(
                    garment_type=garment_type,
                    style="casual",
                    material="fabric",
                    color=color,
                    pattern="solid",
                    season=season,
                    occasion="casual",
                    consumer_profile="all",
                    trend_notes="nice",
                    location_context="anywhere",
                    description=f"A {color} {garment_type}"
                )

                response = client.post("/api/upload", files=files)

            assert response.status_code == status.HTTP_201_CREATED
            uploaded_ids.append(response.json()["id"])

        # Verify all were uploaded
        all_response = client.get("/api/all")
        assert all_response.status_code == status.HTTP_200_OK
        assert all_response.json()["total"] >= 3

        # Filter by color
        white_response = client.get("/api/search?color=white")
        assert white_response.status_code == status.HTTP_200_OK
        assert len([g for g in white_response.json()["items"] if g["color"] == "white"]) >= 1

        # Filter by season
        winter_response = client.get("/api/search?season=winter")
        assert winter_response.status_code == status.HTTP_200_OK
        assert len([g for g in winter_response.json()["items"] if g["season"] == "winter"]) >= 1


class TestErrorHandling:
    """E2E tests for error scenarios."""

    def test_upload_missing_file(self, client):
        """Test upload endpoint with missing file."""
        response = client.post("/api/upload")
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_search_invalid_parameters(self, client, sample_garments):
        """Test search with invalid pagination parameters."""
        response = client.get("/api/search?limit=1000")  # Exceeds max
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_annotate_invalid_json(self, client, sample_garment):
        """Test annotation with invalid request body."""
        response = client.post(
            f"/api/annotate/{sample_garment.id}",
            json={"invalid_field": "value"}
        )
        # Should still work with empty tags/notes
        assert response.status_code in [status.HTTP_201_CREATED, status.HTTP_422_UNPROCESSABLE_ENTITY]
