from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ServicioViewSet, CitaViewSet

# Crear un router para los ViewSets
router = DefaultRouter()
router.register(r'servicios', ServicioViewSet, basename='servicio')
router.register(r'citas', CitaViewSet, basename='cita')

# Las URLs de la API se generan automáticamente por el router
urlpatterns = [
    path('api/', include(router.urls)),
]





