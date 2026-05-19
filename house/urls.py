from rest_framework.routers import DefaultRouter

from house.views import HouseViewSet

router = DefaultRouter()
router.register(r"", HouseViewSet, basename="house")

urlpatterns = router.urls
