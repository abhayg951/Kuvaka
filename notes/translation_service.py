from deep_translator import GoogleTranslator
from django.core.cache import cache
import hashlib


class TranslationService:
    """
    Service class to handle text translation with caching
    """
    
    # Language code mapping for deep-translator
    LANGUAGE_MAP = {
        'en': 'en',
        'hi': 'hi',
        'es': 'es',
        'fr': 'fr',
        'de': 'de',
        'zh-cn': 'zh-CN',
        'zh': 'zh-CN',
        'ar': 'ar',
        'ja': 'ja',
        'pt': 'pt',
        'ru': 'ru',
    }
    
    @staticmethod
    def generate_cache_key(text, source_lang, target_lang):
        """Generate a unique cache key for translation"""
        text_hash = hashlib.md5(text.encode('utf-8')).hexdigest()
        return f"translation:{source_lang}:{target_lang}:{text_hash}"
    
    @classmethod
    def translate(cls, text, source_language, target_language):
        """
        Translate text from source language to target language
        Returns tuple: (translated_text, cached)
        """
        # Check if translation is cached
        cache_key = cls.generate_cache_key(text, source_language, target_language)
        cached_translation = cache.get(cache_key)
        
        if cached_translation:
            return cached_translation, True
        
        # If same language, return original text
        if source_language == target_language:
            cache.set(cache_key, text, timeout=3600)
            return text, False
        
        try:
            # Map language codes
            source = cls.LANGUAGE_MAP.get(source_language.lower(), source_language)
            target = cls.LANGUAGE_MAP.get(target_language.lower(), target_language)
            
            # Perform translation
            translator = GoogleTranslator(source=source, target=target)
            translated_text = translator.translate(text)
            
            # Cache the translation for 1 hour
            cache.set(cache_key, translated_text, timeout=3600)
            
            return translated_text, False
            
        except Exception as e:
            raise Exception(f"Translation failed: {str(e)}")
    
    @classmethod
    def get_supported_languages(cls):
        """Get list of supported languages"""
        return list(cls.LANGUAGE_MAP.keys())
