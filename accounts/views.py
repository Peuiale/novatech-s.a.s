import hashlib
import math
import time

from django.contrib.auth import get_user_model
from django.core.cache import cache
from rest_framework import mixins, status, viewsets
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView

from incidents.permissions import IsAdminRole

from .serializers import UserSerializer

User = get_user_model()
LOGIN_ATTEMPT_LIMIT = 5
LOGIN_WINDOW_SECONDS = 60


def _login_cache_keys(request):
    client_ip = request.META.get("REMOTE_ADDR", "")
    # La clave usa un hash para no guardar la IP en claro en la caché.
    ip_hash = hashlib.sha256(client_ip.encode("utf-8")).hexdigest()
    counter_key = f"accounts:login-failures:{ip_hash}"
    return counter_key, f"{counter_key}:window-start"


class LoginView(TokenObtainPairView):
    def post(self, request, *args, **kwargs):
        counter_key, window_start_key = _login_cache_keys(request)
        attempts = cache.get(counter_key, 0)
        if attempts >= LOGIN_ATTEMPT_LIMIT:
            # La ventana empieza con el primer fallo; Retry-After indica lo que resta.
            window_start = cache.get(window_start_key, time.time())
            retry_after = max(
                1,
                math.ceil(
                    window_start + LOGIN_WINDOW_SECONDS - time.time()
                ),
            )
            return Response(
                {"detail": "Demasiados intentos de inicio de sesión. Inténtalo más tarde."},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
                headers={"Retry-After": str(retry_after)},
            )

        try:
            response = super().post(request, *args, **kwargs)
        except AuthenticationFailed:
            # SimpleJWT lanza la excepción en credenciales inválidas antes de devolver
            # una respuesta, así que se registra el fallo aquí y luego se relanza.
            now = time.time()
            if cache.add(counter_key, 1, timeout=LOGIN_WINDOW_SECONDS):
                cache.set(window_start_key, now, timeout=LOGIN_WINDOW_SECONDS)
            else:
                try:
                    cache.incr(counter_key)
                except ValueError:
                    # La clave pudo expirar entre la lectura del contador y el incremento.
                    if not cache.add(counter_key, 1, timeout=LOGIN_WINDOW_SECONDS):
                        cache.incr(counter_key)
                    cache.set(window_start_key, now, timeout=LOGIN_WINDOW_SECONDS)
                if cache.get(window_start_key) is None:
                    cache.set(window_start_key, now, timeout=LOGIN_WINDOW_SECONDS)
            raise
        if response.status_code == status.HTTP_200_OK:
            # Un acceso correcto antes del bloqueo limpia los fallos previos de esa IP.
            cache.delete_many([counter_key, window_start_key])
        return response


class UserViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    http_method_names = ["get", "post", "put", "patch", "head", "options"]
    permission_classes = [IsAuthenticated, IsAdminRole]
    serializer_class = UserSerializer
    queryset = User.objects.order_by("id")
