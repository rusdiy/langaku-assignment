from django.utils import timezone
from datetime import timezone as dt_timezone
from rest_framework import serializers

from assignment.models import LearningRecord
from assignment.services.utils import parse_iso8601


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

    def validate_recorded_at(self, value):
        if value is None:
            return value
        if isinstance(value, str):
            value = parse_iso8601(value)
        if timezone.is_naive(value):
            value = timezone.make_aware(value, dt_timezone.utc)
        else:
            value = value.astimezone(dt_timezone.utc)
        return value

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


class UserSummaryQuerySerializer(serializers.Serializer):
    start = serializers.CharField(required=True)
    end = serializers.CharField(required=True)
    granularity = serializers.ChoiceField(choices=["hour", "day", "month"])
    sma_window = serializers.IntegerField(required=False, min_value=1, max_value=168, default=3)

    def to_internal_value(self, data):
        mutable = data.copy() if hasattr(data, "copy") else dict(data)
        if "from" in data and "start" not in mutable:
            mutable["start"] = data["from"]
        if "to" in data and "end" not in mutable:
            mutable["end"] = data["to"]
        return super().to_internal_value(mutable)

    def validate_start(self, value: str):
        return parse_iso8601(value)

    def validate_end(self, value: str):
        return parse_iso8601(value)

    def validate(self, attrs):
        start = attrs["start"]
        end = attrs["end"]
        if end <= start:
            raise serializers.ValidationError({"non_field_errors": ["'to' must be after 'from'"]})
        return attrs
