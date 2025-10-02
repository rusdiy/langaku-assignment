from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.shortcuts import get_object_or_404
from rest_framework import status, viewsets
from rest_framework.decorators import api_view, action
from rest_framework.response import Response

from assignment.models import LearningRecord
from assignment.serializers import LearningRecordSerializer, UserSummaryQuerySerializer
from assignment.services.summaries import SummaryRequest, build_summary

User = get_user_model()


@api_view(["POST"])
def initialize_data(request):
    try:
        file_name = request.data.get("file", "MOCK_DATA.json")
        print(f"Initializing data from {file_name}")
        call_command("init_data", file=file_name)
        return Response(
            {"message": f"Data initialized successfully from {file_name}"},
            status=status.HTTP_200_OK,
        )
    except Exception as e:
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class UserViewSet(viewsets.ViewSet):
    """
    ViewSet for user-related operations.
    """

    @action(detail=False, methods=["get"])
    def me(self, request):
        """
        Returns the username of the logged-in user.
        """
        if request.user.is_authenticated:
            return Response(
                {
                    "username": request.user.username,
                    "id": request.user.id,
                }, status=status.HTTP_200_OK
            )
        else:
            return Response(
                {"error": "User not authenticated"}, status=status.HTTP_401_UNAUTHORIZED
            )

    @action(detail=True, methods=["get"], url_path="summary")
    def summary(self, request, pk=None):
        """Return aggregated study summary and SMA buckets for the requested window."""
        if not request.user.is_authenticated:
            return Response(
                {"detail": "Authentication required via X-User-NAME header."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        try:
            user_id = int(pk) if pk is not None else request.user.id
        except (TypeError, ValueError):
            return Response({"detail": "Invalid user id"}, status=status.HTTP_400_BAD_REQUEST)

        if user_id != request.user.id:
            return Response(
                {"detail": "You can only view your own summary."},
                status=status.HTTP_403_FORBIDDEN,
            )

        get_object_or_404(User, pk=user_id)

        query_serializer = UserSummaryQuerySerializer(data=request.query_params)
        query_serializer.is_valid(raise_exception=True)
        params = query_serializer.validated_data

        summary = build_summary(
            SummaryRequest(
                user_id=user_id,
                start=params["start"],
                end=params["end"],
                granularity=params["granularity"],
                sma_window=params.get("sma_window", 3),
            )
        )
        return Response(summary, status=status.HTTP_200_OK)


class LearningRecordViewSet(viewsets.ViewSet):
    """Create learning records while honoring client-provided idempotency keys."""

    def list(self, request):
        return Response(
            {"detail": "Listing learning records not implemented yet."},
            status=status.HTTP_501_NOT_IMPLEMENTED,
        )

    def create(self, request):
        if not request.user.is_authenticated:
            return Response(
                {"detail": "Authentication required via X-User-NAME header."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        serializer = LearningRecordSerializer(
            data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        validated = serializer.validated_data

        existing = LearningRecord.objects.filter(
            user=request.user,
            source=validated.get("source"),
            idempotency_key=validated.get("idempotency_key"),
        ).first()
        if existing:
            response_serializer = LearningRecordSerializer(
                existing, context={"request": request}
            )
            response = Response(response_serializer.data, status=status.HTTP_200_OK)
            response["X-Idempotent-Replay"] = "true"
            return response

        record = serializer.save()
        response_serializer = LearningRecordSerializer(
            record, context={"request": request}
        )
        return Response(response_serializer.data, status=status.HTTP_201_CREATED)
