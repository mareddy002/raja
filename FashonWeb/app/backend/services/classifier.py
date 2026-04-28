"""Image classification service using OpenAI GPT-4o-mini or Ollama."""

import base64
import json
import os
import re
from pathlib import Path
from typing import Dict, Optional

import requests

from app.backend.config import settings
from app.backend.schemas import ClassificationData
from app.backend.utils.exceptions import ClassificationError, ImageProcessingError
from app.backend.utils.logger import logger

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None


CLASSIFICATION_PROMPT = """You are a highly accurate fashion vision model specialized in garment classification.

Your task is to analyze the provided image STRICTLY based on visible evidence.

CRITICAL RULES:
* DO NOT guess unseen attributes
* DO NOT default to common items like "jacket"
* Identify culturally specific garments (e.g., saree, kurta) correctly
* If uncertain, return "unknown"
* Prioritize visual cues over assumptions

STEP-BY-STEP ANALYSIS:
1. Identify the garment silhouette and structure
2. Identify how it is worn (wrapped, stitched, layered, etc.)
3. Identify visible fabric texture (sheer, thick, knit, etc.)
4. Identify dominant color from the image
5. Identify pattern only if clearly visible

CONTROLLED CATEGORY OPTIONS:

Garment Type:
Dress, Shirt, T-shirt, Blouse, Skirt, Jeans, Trousers, Jacket, Coat, Saree, Kurta, Suit, Jumpsuit

Style:
Casual, Formal, Ethnic, Traditional, Elegant, Modern, Minimalist

Material:
Cotton, Silk, Denim, Leather, Wool, Linen, Polyester, Chiffon, Georgette, Satin, Unknown

Color Palette:
Monochrome, Pastel, Neutral, Bright, Muted, Cool tones, Warm tones

Pattern:
Solid, Floral, Striped, Printed, Embroidered, Unknown

Season:
Spring, Summer, Autumn, Winter, All-season

Occasion:
Casual, Formal, Party, Wedding, Festive, Daily wear

Consumer Profile:
Men, Women, Unisex

Trend Notes:
Slim fit, Flowing drape, Traditional wear, Minimalist, Contemporary ethnic

Location Context:
Indoor, Outdoor, Studio, Street, Unknown

OUTPUT FORMAT (STRICT JSON ONLY):

{
  "garment_type": "",
  "style": "",
  "material": "",
  "color": "",
  "color_palette": "",
  "pattern": "",
  "season": "",
  "occasion": "",
  "consumer_profile": "",
  "trend_notes": "",
  "location_context": "",
  "description": ""
}

DESCRIPTION RULES:
* Max 2 sentences
* Only visible facts
* No hallucination

Return ONLY JSON. No markdown, no explanation, no code blocks."""


class ImageProcessor:
    """Image encoding and validation."""

    @staticmethod
    def validate_image(file_path: str) -> None:
        """
        Validate image file.

        Args:
            file_path: Path to image file

        Raises:
            ImageProcessingError: If validation fails
        """
        path = Path(file_path)

        # Check file exists
        if not path.exists():
            raise ImageProcessingError("Image file not found", {"path": str(path)})

        # Check extension
        ext = path.suffix.lower()
        if ext not in settings.ALLOWED_IMAGE_EXTENSIONS:
            raise ImageProcessingError(
                f"Unsupported image format: {ext}",
                {"allowed": list(settings.ALLOWED_IMAGE_EXTENSIONS), "provided": ext}
            )

        # Check file size
        file_size = path.stat().st_size
        if file_size > settings.MAX_IMAGE_SIZE_BYTES:
            raise ImageProcessingError(
                f"Image size exceeds limit ({settings.MAX_IMAGE_SIZE_MB}MB)",
                {"max_size": settings.MAX_IMAGE_SIZE_MB, "actual_size_mb": file_size / (1024 * 1024)}
            )

    @staticmethod
    def encode_image(file_path: str) -> str:
        """
        Encode image to base64.

        Args:
            file_path: Path to image file

        Returns:
            Base64 encoded image string

        Raises:
            ImageProcessingError: If encoding fails
        """
        try:
            with open(file_path, "rb") as f:
                return base64.standard_b64encode(f.read()).decode("utf-8")
        except OSError as e:
            raise ImageProcessingError(f"Failed to read image: {e}", {"path": file_path})

    @staticmethod
    def get_media_type(file_path: str) -> str:
        """Get MIME type for image."""
        ext = Path(file_path).suffix.lower()
        media_types = {
            ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
            ".png": "image/png", ".gif": "image/gif", ".webp": "image/webp"
        }
        return media_types.get(ext, "image/jpeg")


class ClassificationService:
    """Service for classifying garment images using OpenAI, Ollama, or demo mode."""

    def __init__(self):
        """Initialize the classification service with appropriate provider."""
        self.demo_mode = False
        self.client = None
        self.provider = None

        # Check for demo mode override
        if settings.DEMO_MODE:
            self.demo_mode = True
            logger.info("Classification service initialized in DEMO MODE")
            return

        # Determine provider from settings
        provider = settings.LLM_PROVIDER.lower()

        # Initialize OpenAI provider
        if provider == "openai":
            if OpenAI is None:
                logger.warning("OpenAI library not available. Falling back to demo mode.")
                self.demo_mode = True
            elif not settings.OPENAI_API_KEY:
                logger.warning("No OpenAI API key provided. Falling back to demo mode.")
                self.demo_mode = True
            else:
                try:
                    self.client = OpenAI(api_key=settings.OPENAI_API_KEY)
                    self.provider = "openai"
                    logger.info("OpenAI client initialized successfully")
                except Exception as e:
                    logger.error(f"Failed to initialize OpenAI client: {e}")
                    self.demo_mode = True

        # Initialize Ollama provider
        elif provider == "ollama":
            try:
                # Test connection to Ollama
                response = requests.get(
                    f"{settings.OLLAMA_API_URL}/api/tags", timeout=5
                )
                if response.status_code == 200:
                    self.provider = "ollama"
                    logger.info(
                        f"Ollama client initialized: {settings.OLLAMA_API_URL} "
                        f"(model: {settings.OLLAMA_MODEL})"
                    )
                else:
                    logger.warning(
                        f"Ollama server returned status {response.status_code}. "
                        "Falling back to demo mode."
                    )
                    self.demo_mode = True
            except requests.exceptions.RequestException as e:
                logger.warning(f"Could not connect to Ollama at {settings.OLLAMA_API_URL}: {e}")
                logger.warning("Falling back to demo mode.")
                self.demo_mode = True

        # Default to demo mode if provider not recognized
        else:
            self.demo_mode = True
            logger.info(f"Unknown LLM provider '{provider}'. Using demo mode.")

    @staticmethod
    def get_demo_classification(image_path: str) -> ClassificationData:
        """Return a sample classification for demo mode following professional fashion expert guidelines."""
        sample_classifications = [
            ClassificationData(
                garment_type="dress",
                style="casual",
                material="cotton",
                color="white",
                color_palette="neutral",
                pattern="solid",
                season="summer",
                occasion="casual",
                consumer_profile="women",
                trend_notes="relaxed fit",
                location_context="urban",
                description="A timeless white cotton dress perfect for casual summer outings and everyday wear."
            ),
            ClassificationData(
                garment_type="jacket",
                style="formal",
                material="leather",
                color="black",
                color_palette="monochrome",
                pattern="solid",
                season="winter",
                occasion="formal",
                consumer_profile="men",
                trend_notes="slim fit",
                location_context="office",
                description="A sleek black leather jacket ideal for formal occasions and business settings."
            ),
            ClassificationData(
                garment_type="dress",
                style="formal",
                material="silk",
                color="wine",
                color_palette="warm tones",
                pattern="floral",
                season="autumn",
                occasion="party",
                consumer_profile="women",
                trend_notes="vintage revival",
                location_context="runway",
                description="An elegant wine-colored silk dress with floral details, perfect for special occasions."
            ),
            ClassificationData(
                garment_type="saree",
                style="formal",
                material="silk",
                color="blue",
                color_palette="cool tones",
                pattern="solid",
                season="all-season",
                occasion="formal",
                consumer_profile="women",
                trend_notes="traditional elegance",
                location_context="cultural",
                description="A stunning blue silk saree with traditional elegance, perfect for formal occasions and cultural celebrations."
            ),
        ]
        # Return a random sample
        import random
        return random.choice(sample_classifications)

    @staticmethod
    def extract_json(text: str) -> Dict:
        """
        Robustly extract JSON from model response.

        Args:
            text: Response text from model

        Returns:
            Parsed JSON dictionary

        Raises:
            ClassificationError: If JSON extraction fails
        """
        text = text.strip()

        # Strip markdown code fences
        text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.MULTILINE)
        text = re.sub(r"\s*```$", "", text, flags=re.MULTILINE)
        text = text.strip()

        # Try direct parse
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass

        # Try to find first {...} block
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError:
                pass

        raise ClassificationError(
            "Could not extract valid JSON from model response",
            {"response_excerpt": text[:200]}
        )

    @staticmethod
    def normalize_classification(data: Dict) -> ClassificationData:
        """
        Normalize and validate classification data.

        Args:
            data: Raw classification dictionary

        Returns:
            Validated ClassificationData schema

        Raises:
            ClassificationError: If validation fails
        """
        def clean(val):
            if val is None:
                return "unknown"
            s = str(val).strip()
            return s if s else "unknown"

        try:
            normalized = {
                "garment_type": clean(data.get("garment_type")),
                "style": clean(data.get("style")),
                "material": clean(data.get("material")),
                "color": clean(data.get("color")),
                "color_palette": clean(data.get("color_palette")),
                "pattern": clean(data.get("pattern")),
                "season": clean(data.get("season")),
                "occasion": clean(data.get("occasion")),
                "consumer_profile": clean(data.get("consumer_profile")),
                "trend_notes": clean(data.get("trend_notes")),
                "location_context": clean(data.get("location_context")),
                "description": clean(data.get("description")),
            }
            return ClassificationData(**normalized)
        except Exception as e:
            raise ClassificationError(f"Failed to normalize classification: {e}", {"data": data})

    def classify_with_openai(self, b64_image: str, media_type: str) -> ClassificationData:
        """
        Classify image using OpenAI GPT-4o-mini.

        Args:
            b64_image: Base64 encoded image
            media_type: MIME type of image

        Returns:
            Classification data

        Raises:
            ClassificationError: If classification fails
        """
        logger.debug(f"Calling OpenAI API with model {settings.OPENAI_MODEL}")

        try:
            response = self.client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                max_tokens=settings.OPENAI_MAX_TOKENS,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": CLASSIFICATION_PROMPT},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:{media_type};base64,{b64_image}",
                                    "detail": "low"
                                }
                            }
                        ]
                    }
                ]
            )

            response_text = response.choices[0].message.content
            raw_json = self.extract_json(response_text)
            classification = self.normalize_classification(raw_json)

            logger.debug(
                "OpenAI classification successful",
                extra={
                    "garment_type": classification.garment_type,
                    "tokens_used": response.usage.total_tokens
                }
            )

            return classification

        except ClassificationError:
            raise
        except Exception as e:
            logger.error(f"OpenAI classification failed: {e}")
            raise ClassificationError(f"OpenAI classification failed: {str(e)}")

    def classify_with_ollama(self, b64_image: str) -> ClassificationData:
        """
        Classify image using Ollama with vision-capable model (LLaVA).

        Args:
            b64_image: Base64 encoded image

        Returns:
            Classification data

        Raises:
            ClassificationError: If classification fails
        """
        logger.debug(f"Calling Ollama API at {settings.OLLAMA_API_URL} with model {settings.OLLAMA_MODEL}")

        try:
            response = requests.post(
                f"{settings.OLLAMA_API_URL}/api/generate",
                json={
                    "model": settings.OLLAMA_MODEL,
                    "prompt": CLASSIFICATION_PROMPT,
                    "stream": False,
                    "images": [b64_image],
                },
                timeout=60
            )

            if response.status_code != 200:
                logger.error(f"Ollama API returned status {response.status_code}: {response.text}")
                raise ClassificationError(
                    f"Ollama API error: {response.status_code}",
                    {"response": response.text[:200]}
                )

            response_json = response.json()
            response_text = response_json.get("response", "")

            if not response_text:
                logger.error("Ollama returned empty response")
                raise ClassificationError("Ollama returned empty response")

            raw_json = self.extract_json(response_text)
            classification = self.normalize_classification(raw_json)

            logger.debug(
                "Ollama classification successful",
                extra={"garment_type": classification.garment_type}
            )

            return classification

        except ClassificationError:
            raise
        except requests.exceptions.Timeout:
            logger.error("Ollama request timed out")
            raise ClassificationError("Ollama request timed out")
        except requests.exceptions.RequestException as e:
            logger.error(f"Ollama connection error: {e}")
            raise ClassificationError(f"Ollama connection error: {str(e)}")
        except Exception as e:
            logger.error(f"Ollama classification failed: {e}")
            raise ClassificationError(f"Ollama classification failed: {str(e)}")


    def classify_image(self, image_path: str) -> ClassificationData:
        """
        Classify a garment image using configured provider (OpenAI, Ollama, or demo).

        Args:
            image_path: Path to image file

        Returns:
            Validated ClassificationData

        Raises:
            ClassificationError: If classification fails
        """
        logger.info(f"Starting image classification", extra={"image_path": image_path})

        try:
            # Return demo classification if in demo mode
            if self.demo_mode:
                logger.debug("Demo mode active - returning sample classification")
                return self.get_demo_classification(image_path)

            # Validate and encode image
            ImageProcessor.validate_image(image_path)
            b64_image = ImageProcessor.encode_image(image_path)
            media_type = ImageProcessor.get_media_type(image_path)

            # Route to appropriate provider
            if self.provider == "openai":
                classification = self.classify_with_openai(b64_image, media_type)
            elif self.provider == "ollama":
                classification = self.classify_with_ollama(b64_image)
            else:
                # Fallback to demo if provider somehow not set
                logger.warning("No provider available, falling back to demo classification")
                return self.get_demo_classification(image_path)

            logger.info(
                "Image classification successful",
                extra={
                    "image_path": image_path,
                    "garment_type": classification.garment_type,
                    "provider": self.provider
                }
            )

            return classification

        except ClassificationError:
            raise
        except Exception as e:
            logger.error(f"Unexpected error during classification: {e}", extra={"image_path": image_path})
            raise ClassificationError(f"Classification failed: {str(e)}", {"image_path": image_path})


# Global instance
_classifier = None


def get_classifier() -> ClassificationService:
    """Get or create classifier instance."""
    global _classifier
    if _classifier is None:
        _classifier = ClassificationService()
    return _classifier
