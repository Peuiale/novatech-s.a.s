from rest_framework import mixins, viewsets
from rest_framework.permissions import IsAuthenticated
from accounts.models import User

from .models import Incident
from .permissions import IsAnalystOrAdminForUpdate
from .serializers import (
    IncidentCreateSerializer,
    IncidentManagementReadSerializer,
    IncidentReadSerializer,
    IncidentUpdateSerializer,
)


class IncidentViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    http_method_names = ["get", "post", "patch", "head", "options"]
    permission_classes = [IsAuthenticated, IsAnalystOrAdminForUpdate]

    """se modifica el queryset para que los empleados solo puedan ver sus propios incidentes"""
    def get_queryset(self):
        queryset = Incident.objects.select_related("reporter").order_by("id")
        user = self.request.user
        if user.role == User.Role.EMPLOYEE:
            return queryset.filter(reporter=user)
        return queryset
    
    """se vuelve a ajustar el serializador ya que al realizar pruebas se siguen observando la notas internas en la respuesta de la API para los empleados"""
    def get_serializer_class(self):
        if self.action == "create":
            return IncidentCreateSerializer
        if self.action == "partial_update":
            return IncidentUpdateSerializer

        if self.request.user.role == User.Role.EMPLOYEE:
            return IncidentReadSerializer

        return IncidentManagementReadSerializer

    def perform_create(self, serializer):
        serializer.save(
            reporter=self.request.user,
            status=Incident.Status.OPEN,
            severity=Incident.Severity.LOW,
            internal_notes="",
        )
