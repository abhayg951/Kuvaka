from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Note, Translation


class UserSerializer(serializers.ModelSerializer):
    """Serializer for User model"""
    
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name']
        read_only_fields = ['id']


class TranslationSerializer(serializers.ModelSerializer):
    """Serializer for Translation model"""
    
    class Meta:
        model = Translation
        fields = [
            'id', 'note', 'translated_text', 'target_language', 
            'translated_at', 'translation_method'
        ]
        read_only_fields = ['id', 'translated_at']


class NoteSerializer(serializers.ModelSerializer):
    """Serializer for Note model with translations"""
    user = UserSerializer(read_only=True)
    translations = TranslationSerializer(many=True, read_only=True)
    translation_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Note
        fields = [
            'id', 'user', 'title', 'text', 'language', 
            'created_at', 'updated_at', 'translations', 'translation_count'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_translation_count(self, obj):
        """Get count of translations for this note"""
        return obj.translations.count()
    
    def create(self, validated_data):
        """Create note with authenticated user"""
        request = self.context.get('request')
        if request and hasattr(request, 'user'):
            validated_data['user'] = request.user
        return super().create(validated_data)


class NoteListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for listing notes"""
    user = serializers.StringRelatedField()
    translation_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Note
        fields = [
            'id', 'user', 'title', 'language', 
            'created_at', 'updated_at', 'translation_count'
        ]
        read_only_fields = fields
    
    def get_translation_count(self, obj):
        return obj.translations.count()


class TranslateRequestSerializer(serializers.Serializer):
    """Serializer for translation request"""
    target_language = serializers.ChoiceField(choices=Note.LANGUAGE_CHOICES)
    async_processing = serializers.BooleanField(default=False)


class TranslateResponseSerializer(serializers.Serializer):
    """Serializer for translation response"""
    note_id = serializers.IntegerField()
    original_text = serializers.CharField()
    original_language = serializers.CharField()
    translated_text = serializers.CharField()
    target_language = serializers.CharField()
    translation_id = serializers.IntegerField()
    cached = serializers.BooleanField(default=False)
    processing_async = serializers.BooleanField(default=False)
