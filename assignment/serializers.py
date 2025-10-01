from django.utils import timezone
from rest_framework import serializers

from assignment.models import LearningRecord


class LearningRecordSerializer(serializers.ModelSerializer):
    recorded_at = serializers.DateTimeField(required=False, allow_null=True)

    class Meta:
        model = LearningRecord
        fields = [
            "id",
            "user",
            "source",
            "word_count",
            "study_minutes",
            "recorded_at",
            "idempotency_key",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "user", "created_at", "updated_at"]

    def validate_word_count(self, value: int) -> int:
        if value < 0:
            raise serializers.ValidationError("word_count must be non-negative")
        return value

    def validate_study_minutes(self, value: int) -> int:
        if value < 0:
            raise serializers.ValidationError("study_minutes must be non-negative")
        return value

    def validate(self, attrs):
        if not attrs.get("idempotency_key"):
            raise serializers.ValidationError({"idempotency_key": "This field is required."})

        if not attrs.get("source"):
            attrs["source"] = "default"

        if not attrs.get("recorded_at"):
            attrs["recorded_at"] = timezone.now()
        return attrs

    def create(self, validated_data):
        user = self.context["request"].user
        validated_data["user"] = user
        return super().create(validated_data)
