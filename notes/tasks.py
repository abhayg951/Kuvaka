from celery import shared_task
from django.core.cache import cache
from .models import Note, Translation
from .translation_service import TranslationService
import logging

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def translate_note_async(self, note_id, target_language):
    """
    Celery task to translate a note asynchronously
    """
    try:
        # Get the note
        note = Note.objects.get(id=note_id)
        
        # Check if translation already exists
        existing_translation = Translation.objects.filter(
            note=note,
            target_language=target_language
        ).first()
        
        if existing_translation:
            logger.info(f"Translation already exists for note {note_id} to {target_language}")
            return {
                'success': True,
                'translation_id': existing_translation.id,
                'cached': True
            }
        
        # Perform translation
        translated_text, cached = TranslationService.translate(
            note.text,
            note.language,
            target_language
        )
        
        # Save translation to database
        translation = Translation.objects.create(
            note=note,
            translated_text=translated_text,
            target_language=target_language,
            translation_method='deep-translator-async'
        )
        # Cache the translation result for quick retrieval by the API
        try:
            cache_key = f"translation:{note.id}:{target_language}"
            cache.set(cache_key, {
                'translation_id': translation.id,
                'translated_text': translated_text,
                'target_language': target_language,
            }, timeout=60 * 60)  # cache for 1 hour
            logger.info(f"Cached translation under key {cache_key}")
        except Exception:
            logger.exception("Failed to write translation to cache")
        
        logger.info(f"Successfully translated note {note_id} to {target_language}")
        
        return {
            'success': True,
            'translation_id': translation.id,
            'cached': cached
        }
        
    except Note.DoesNotExist:
        logger.error(f"Note {note_id} not found")
        return {'success': False, 'error': 'Note not found'}
        
    except Exception as e:
        logger.error(f"Translation failed for note {note_id}: {str(e)}")
        # Retry the task
        raise self.retry(exc=e, countdown=60)


@shared_task
def cleanup_old_cache():
    """
    Periodic task to cleanup old cache entries
    This should be run via Celery Beat
    """
    # This is a placeholder - Redis handles TTL automatically
    logger.info("Cache cleanup task executed")
    return {'success': True}


@shared_task
def generate_translation_report():
    """
    Generate a periodic report of translation statistics
    """
    from django.db.models import Count
    
    total_notes = Note.objects.count()
    total_translations = Translation.objects.count()
    
    # Translations by language
    by_language = Translation.objects.values('target_language').annotate(
        count=Count('id')
    ).order_by('-count')
    
    # Notes by language
    notes_by_language = Note.objects.values('language').annotate(
        count=Count('id')
    ).order_by('-count')
    
    report = {
        'total_notes': total_notes,
        'total_translations': total_translations,
        'translations_by_language': list(by_language),
        'notes_by_language': list(notes_by_language),
    }
    
    logger.info(f"Translation report generated: {report}")
    return report
