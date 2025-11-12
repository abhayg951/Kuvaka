from django.contrib import admin
from .models import Note, Translation


@admin.register(Note)
class NoteAdmin(admin.ModelAdmin):
    list_display = ['title', 'user', 'language', 'created_at', 'updated_at']
    list_filter = ['language', 'created_at']
    search_fields = ['title', 'text']
    readonly_fields = ['created_at', 'updated_at']
    date_hierarchy = 'created_at'
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('user')


@admin.register(Translation)
class TranslationAdmin(admin.ModelAdmin):
    list_display = ['note', 'target_language', 'translation_method', 'translated_at']
    list_filter = ['target_language', 'translation_method', 'translated_at']
    search_fields = ['note__title', 'translated_text']
    readonly_fields = ['translated_at']
    date_hierarchy = 'translated_at'
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('note', 'note__user')
