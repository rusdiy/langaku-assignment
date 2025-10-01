import datetime as dt

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from assignment.models import LearningRecord

User = get_user_model()


@pytest.mark.django_db
class TestLearningRecordCreate:
    def setup_method(self):
        self.client = APIClient()
        self.user = User.objects.create_user(username="records_user")
        self.url = reverse("records-list")
        self.headers = {"HTTP_X_USER_NAME": self.user.username}

    def test_create_learning_record_success(self):
        recorded_at = dt.datetime(2025, 10, 1, 9, 0, tzinfo=dt.timezone.utc)
        payload = {
            "source": "anki",
            "word_count": 120,
            "study_minutes": 45,
            "recorded_at": recorded_at.isoformat(),
            "idempotency_key": "upload-123",
        }

        response = self.client.post(self.url, payload, format="json", **self.headers)

        assert response.status_code == status.HTTP_201_CREATED
        assert response.data["user"] == self.user.id
        assert response.data["source"] == "anki"
        assert response.data["word_count"] == 120
        assert response.data["study_minutes"] == 45
        assert response.data["idempotency_key"] == "upload-123"
        stored = LearningRecord.objects.get()
        assert stored.recorded_at == recorded_at

    def test_create_learning_record_defaults_recorded_at(self):
        payload = {
            "word_count": 50,
            "study_minutes": 15,
            "idempotency_key": "defaults-1",
        }

        before = timezone.now()
        response = self.client.post(self.url, payload, format="json", **self.headers)
        after = timezone.now()

        assert response.status_code == status.HTTP_201_CREATED
        stored = LearningRecord.objects.get()
        assert before <= stored.recorded_at <= after

    def test_duplicate_idempotency_returns_existing_record(self):
        payload = {
            "word_count": 75,
            "study_minutes": 20,
            "idempotency_key": "dup-1",
        }

        first = self.client.post(self.url, payload, format="json", **self.headers)
        second = self.client.post(self.url, payload, format="json", **self.headers)

        assert first.status_code == status.HTTP_201_CREATED
        assert second.status_code == status.HTTP_200_OK
        assert second["X-Idempotent-Replay"] == "true"
        assert LearningRecord.objects.count() == 1
        assert first.data["id"] == second.data["id"]

    def test_missing_idempotency_key_rejected(self):
        payload = {
            "word_count": 10,
            "study_minutes": 5,
        }

        response = self.client.post(self.url, payload, format="json", **self.headers)

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "idempotency_key" in response.data

    def test_unauthenticated_request_rejected(self):
        payload = {
            "word_count": 20,
            "study_minutes": 5,
            "idempotency_key": "no-user",
        }

        response = self.client.post(self.url, payload, format="json")

        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        assert response.data["detail"].startswith("Authentication required")

    def test_negative_word_count_validation(self):
        payload = {
            "word_count": -1,
            "study_minutes": 5,
            "idempotency_key": "negative",
        }

        response = self.client.post(self.url, payload, format="json", **self.headers)

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "word_count" in response.data
