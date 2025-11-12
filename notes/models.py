from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class Note(models.Model):
    """
    Model to store user notes with language information
    """
    LANGUAGE_CHOICES = [
        ('en', 'English'),
        ('hi', 'Hindi'),
        ('es', 'Spanish'),
        ('fr', 'French'),
        ('de', 'German'),
        ('zh', 'Chinese'),
        ('ar', 'Arabic'),
        ('ja', 'Japanese'),
        ('pt', 'Portuguese'),
        ('ru', 'Russian'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notes')
    title = models.CharField(max_length=255)
    text = models.TextField()
    language = models.CharField(max_length=10, choices=LANGUAGE_CHOICES, default='en')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['-created_at']),
            models.Index(fields=['language']),
        ]
    
    def __str__(self):
        return f"{self.title} ({self.language})"


class Translation(models.Model):
    """
    Model to store translations of notes
    """
    note = models.ForeignKey(Note, on_delete=models.CASCADE, related_name='translations')
    translated_text = models.TextField()
    target_language = models.CharField(max_length=10, choices=Note.LANGUAGE_CHOICES)
    translated_at = models.DateTimeField(auto_now_add=True)
    translation_method = models.CharField(
        max_length=50, 
        default='deep-translator',
        help_text="Translation service/method used"
    )
    
    class Meta:
        ordering = ['-translated_at']
        unique_together = ['note', 'target_language']
        indexes = [
            models.Index(fields=['note', 'target_language']),
        ]
    
    def __str__(self):
        return f"Translation of '{self.note.title}' to {self.target_language}"
