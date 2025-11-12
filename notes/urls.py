from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import NoteViewSet, AnalyticsViewSet

router = DefaultRouter()
router.register(r'notes', NoteViewSet, basename='note')
router.register(r'stats', AnalyticsViewSet, basename='stats')

urlpatterns = [
    path('', include(router.urls)),
]
