from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone


class User(AbstractUser):
    """Application-specific user model ready for future profile fields."""

    pass


class LearningRecord(models.Model):
    """Tracks study activity per user for later aggregation."""

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="learning_records",
    )
    source = models.CharField(max_length=64, default="default")
    word_count = models.PositiveIntegerField()
    study_minutes = models.PositiveIntegerField()
    recorded_at = models.DateTimeField(default=timezone.now, db_index=True)
    idempotency_key = models.CharField(max_length=128)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-recorded_at", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=("user", "source", "idempotency_key"),
                name="learningrecord_user_source_unique_key",
            )
        ]
        indexes = [
            models.Index(fields=("user", "recorded_at")),
        ]

    def __str__(self) -> str:
        return f"LearningRecord(user={self.user_id}, idempotency={self.idempotency_key})"
