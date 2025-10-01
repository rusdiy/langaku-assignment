from django.core.management import call_command
from rest_framework import status, viewsets
from rest_framework.decorators import api_view, action
from rest_framework.response import Response

from assignment.models import LearningRecord
from assignment.serializers import LearningRecordSerializer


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
                {"username": request.user.username}, status=status.HTTP_200_OK
            )
        else:
            return Response(
                {"error": "User not authenticated"}, status=status.HTTP_401_UNAUTHORIZED
            )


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
