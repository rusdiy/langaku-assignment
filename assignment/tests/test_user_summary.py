import datetime as dt

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from assignment.models import LearningRecord

User = get_user_model()


@pytest.fixture
def user(db):
    return User.objects.create_user(username="summary_user")


@pytest.fixture
def client():
    return APIClient()


def create_record(user, recorded_at, word_count, minutes, key, source="default"):
    LearningRecord.objects.create(
        user=user,
        recorded_at=recorded_at,
        word_count=word_count,
        study_minutes=minutes,
        idempotency_key=key,
        source=source,
    )


@pytest.mark.django_db
class TestUserSummary:
    def setup_method(self):
        self.url_name = "users-summary"

    def _url(self, user_id):
        return reverse(self.url_name, kwargs={"pk": user_id})

    def test_requires_authentication(self, client, user):
        params = {
            "from": "2025-10-01T00:00:00Z",
            "to": "2025-10-02T00:00:00Z",
            "granularity": "hour",
        }
        response = client.get(self._url(user.id), params)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_summary_returns_buckets_and_sma(self, client, user):
        headers = {"HTTP_X_USER_NAME": user.username}
        start = dt.datetime(2025, 10, 1, 0, 0, tzinfo=dt.timezone.utc)
        create_record(user, start + dt.timedelta(hours=1), 120, 30, "r1")
        create_record(user, start + dt.timedelta(hours=2), 60, 15, "r2")
        create_record(user, start + dt.timedelta(hours=4), 90, 20, "r3")

        params = {
            "from": start.isoformat(),
            "to": (start + dt.timedelta(hours=6)).isoformat(),
            "granularity": "hour",
            "sma_window": 2,
        }

        response = client.get(self._url(user.id), params, **headers)

        assert response.status_code == status.HTTP_200_OK
        body = response.json()
        assert body["user_id"] == user.id
        buckets = body["buckets"]
        assert len(buckets) == 6
        # first bucket empty
        assert buckets[0]["word_count"] == 0
        # second bucket has record
        assert buckets[1]["word_count"] == 120
        # SMA should be None for first bucket, 60 for third (avg of 120 and 0)?? Wait compute window of 2
        assert buckets[0]["word_count_sma"] is None
        assert buckets[1]["word_count_sma"] == 60.0
        assert buckets[2]["word_count_sma"] == 90.0
        assert buckets[3]["word_count_sma"] == 30.0
        assert buckets[4]["word_count_sma"] == 45.0

    def test_rejects_cross_user_access(self, client, user):
        other_user = User.objects.create_user(username="other")
        headers = {"HTTP_X_USER_NAME": user.username}
        params = {
            "from": "2025-10-01T00:00:00Z",
            "to": "2025-10-02T00:00:00Z",
            "granularity": "day",
        }
        response = client.get(self._url(other_user.id), params, **headers)
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_invalid_date_range(self, client, user):
        headers = {"HTTP_X_USER_NAME": user.username}
        params = {
            "from": "2025-10-02T00:00:00Z",
            "to": "2025-10-01T00:00:00Z",
            "granularity": "day",
        }
        response = client.get(self._url(user.id), params, **headers)
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "non_field_errors" in response.data
