from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.core.cache import cache
from django.db.models import Count, Q
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page

from .models import Note, Translation
from .serializers import (
    NoteSerializer, 
    NoteListSerializer,
    TranslationSerializer,
    TranslateRequestSerializer,
    TranslateResponseSerializer
)
from .translation_service import TranslationService
from .tasks import translate_note_async


class NoteViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Note CRUD operations
    """
    permission_classes = [IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'list':
            return NoteListSerializer
        return NoteSerializer
    
    def get_queryset(self):
        """Return notes for the authenticated user"""
        return Note.objects.filter(user=self.request.user).prefetch_related('translations')
    
    def perform_create(self, serializer):
        """Create note with authenticated user"""
        serializer.save(user=self.request.user)
    
    @action(detail=True, methods=['post'], url_path='translate')
    def translate(self, request, pk=None):
        """
        Translate a note to target language
        POST /api/notes/{id}/translate/
        Body: {"target_language": "hi", "async_processing": false}
        """
        note = self.get_object()
        
        # Validate request
        request_serializer = TranslateRequestSerializer(data=request.data)
        request_serializer.is_valid(raise_exception=True)
        
        target_language = request_serializer.validated_data['target_language']
        async_processing = request_serializer.validated_data.get('async_processing', False)
        
        # Check cache first (this allows fast responses when async task has cached result)
        cache_key = f"translation:{note.id}:{target_language}"
        cached_result = cache.get(cache_key)
        if cached_result:
            response_data = {
                'note_id': note.id,
                'original_text': note.text,
                'original_language': note.language,
                'translated_text': cached_result.get('translated_text'),
                'target_language': cached_result.get('target_language', target_language),
                'translation_id': cached_result.get('translation_id'),
                'cached': True,
                'processing_async': False
            }
            return Response(response_data, status=status.HTTP_200_OK)

        # Check if translation already exists in DB
        existing_translation = Translation.objects.filter(
            note=note,
            target_language=target_language
        ).first()

        if existing_translation:
            # Also populate cache for future quick responses
            try:
                cache.set(cache_key, {
                    'translation_id': existing_translation.id,
                    'translated_text': existing_translation.translated_text,
                    'target_language': target_language,
                }, timeout=60 * 60)
            except Exception:
                pass

            response_data = {
                'note_id': note.id,
                'original_text': note.text,
                'original_language': note.language,
                'translated_text': existing_translation.translated_text,
                'target_language': target_language,
                'translation_id': existing_translation.id,
                'cached': True,
                'processing_async': False
            }
            return Response(response_data, status=status.HTTP_200_OK)
        
        # Async processing
        if async_processing:
            task = translate_note_async.delay(note.id, target_language)
            return Response({
                'message': 'Translation queued for processing',
                'task_id': task.id,
                'note_id': note.id,
                'processing_async': True
            }, status=status.HTTP_202_ACCEPTED)
        
        # Synchronous translation
        try:
            translated_text, cached = TranslationService.translate(
                note.text,
                note.language,
                target_language
            )
            
            # Save translation
            translation = Translation.objects.create(
                note=note,
                translated_text=translated_text,
                target_language=target_language,
                translation_method='deep-translator'
            )
            
            response_data = {
                'note_id': note.id,
                'original_text': note.text,
                'original_language': note.language,
                'translated_text': translated_text,
                'target_language': target_language,
                'translation_id': translation.id,
                'cached': cached,
                'processing_async': False
            }
            
            return Response(response_data, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            return Response(
                {'error': f'Translation failed: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=True, methods=['get'], url_path='translations')
    def get_translations(self, request, pk=None):
        """
        Get all translations for a note
        GET /api/notes/{id}/translations/
        """
        note = self.get_object()
        translations = note.translations.all()
        serializer = TranslationSerializer(translations, many=True)
        return Response(serializer.data)


class AnalyticsViewSet(viewsets.ViewSet):
    """
    ViewSet for analytics endpoints
    """
    permission_classes = [IsAuthenticated]
    
    @method_decorator(cache_page(60 * 5))  # Cache for 5 minutes
    def list(self, request):
        """
        Get analytics statistics
        GET /api/stats/
        """
        user = request.user
        
        # Check cache first
        cache_key = f'analytics:user:{user.id}'
        cached_stats = cache.get(cache_key)
        
        if cached_stats:
            cached_stats['cached'] = True
            return Response(cached_stats)
        
        # Calculate statistics
        total_notes = Note.objects.filter(user=user).count()
        total_translations = Translation.objects.filter(note__user=user).count()
        
        # Notes by language
        notes_by_language = Note.objects.filter(user=user).values('language').annotate(
            count=Count('id')
        ).order_by('-count')
        
        # Translations by target language
        translations_by_language = Translation.objects.filter(
            note__user=user
        ).values('target_language').annotate(
            count=Count('id')
        ).order_by('-count')
        
        # Most translated notes
        most_translated_notes = Note.objects.filter(user=user).annotate(
            translation_count=Count('translations')
        ).filter(translation_count__gt=0).order_by('-translation_count')[:5]
        
        stats = {
            'total_notes': total_notes,
            'total_translations': total_translations,
            'notes_by_language': list(notes_by_language),
            'translations_by_language': list(translations_by_language),
            'most_translated_notes': [
                {
                    'id': note.id,
                    'title': note.title,
                    'translation_count': note.translation_count
                }
                for note in most_translated_notes
            ],
            'cached': False
        }
        
        # Cache for 5 minutes
        cache.set(cache_key, stats, timeout=300)
        
        return Response(stats)
    
    @action(detail=False, methods=['get'], url_path='global')
    def global_stats(self, request):
        """
        Get global statistics (admin only)
        GET /api/stats/global/
        """
        if not request.user.is_staff:
            return Response(
                {'error': 'Admin access required'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Global statistics
        total_notes = Note.objects.count()
        total_translations = Translation.objects.count()
        total_users = Note.objects.values('user').distinct().count()
        
        stats = {
            'total_notes': total_notes,
            'total_translations': total_translations,
            'total_users': total_users,
            'average_translations_per_note': (
                total_translations / total_notes if total_notes > 0 else 0
            ),
        }
        
        return Response(stats)
