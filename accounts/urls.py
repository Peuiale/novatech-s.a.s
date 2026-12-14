from rest_framework.routers import SimpleRouter

from .views import UserViewSet

router = SimpleRouter(trailing_slash=True)
router.register("usuarios", UserViewSet, basename="user")

urlpatterns = router.urls
