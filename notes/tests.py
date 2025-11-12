from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from notes.models import Note, Translation
from notes.translation_service import TranslationService


class NoteModelTest(TestCase):
    """Test Note model"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
    
    def test_note_creation(self):
        """Test creating a note"""
        note = Note.objects.create(
            user=self.user,
            title='Test Note',
            text='This is a test note',
            language='en'
        )
        self.assertEqual(note.title, 'Test Note')
        self.assertEqual(note.user, self.user)
        self.assertEqual(note.language, 'en')
    
    def test_note_str(self):
        """Test note string representation"""
        note = Note.objects.create(
            user=self.user,
            title='Test Note',
            text='This is a test note',
            language='en'
        )
        self.assertEqual(str(note), 'Test Note (en)')


class TranslationModelTest(TestCase):
    """Test Translation model"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        self.note = Note.objects.create(
            user=self.user,
            title='Test Note',
            text='Hello World',
            language='en'
        )
    
    def test_translation_creation(self):
        """Test creating a translation"""
        translation = Translation.objects.create(
            note=self.note,
            translated_text='नमस्ते दुनिया',
            target_language='hi'
        )
        self.assertEqual(translation.note, self.note)
        self.assertEqual(translation.target_language, 'hi')
    
    def test_unique_translation_constraint(self):
        """Test that duplicate translations are not allowed"""
        Translation.objects.create(
            note=self.note,
            translated_text='नमस्ते दुनिया',
            target_language='hi'
        )
        # This should raise an IntegrityError due to unique_together constraint
        with self.assertRaises(Exception):
            Translation.objects.create(
                note=self.note,
                translated_text='नमस्ते संसार',
                target_language='hi'
            )


class NoteAPITest(APITestCase):
    """Test Notes API endpoints"""
    
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        
        # Get JWT token
        response = self.client.post('/api/token/', {
            'username': 'testuser',
            'password': 'testpass123'
        })
        self.token = response.data['access']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.token}')
    
    def test_create_note(self):
        """Test creating a note via API"""
        data = {
            'title': 'API Test Note',
            'text': 'This is an API test',
            'language': 'en'
        }
        response = self.client.post('/api/notes/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['title'], 'API Test Note')
    
    def test_list_notes(self):
        """Test listing notes via API"""
        Note.objects.create(
            user=self.user,
            title='Test Note 1',
            text='Text 1',
            language='en'
        )
        response = self.client.get('/api/notes/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreater(response.data['count'], 0)
    
    def test_get_note_detail(self):
        """Test getting single note via API"""
        note = Note.objects.create(
            user=self.user,
            title='Test Note',
            text='Test Text',
            language='en'
        )
        response = self.client.get(f'/api/notes/{note.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['title'], 'Test Note')
    
    def test_update_note(self):
        """Test updating a note via API"""
        note = Note.objects.create(
            user=self.user,
            title='Old Title',
            text='Old Text',
            language='en'
        )
        data = {
            'title': 'New Title',
            'text': 'New Text',
            'language': 'en'
        }
        response = self.client.put(f'/api/notes/{note.id}/', data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['title'], 'New Title')
    
    def test_delete_note(self):
        """Test deleting a note via API"""
        note = Note.objects.create(
            user=self.user,
            title='Test Note',
            text='Test Text',
            language='en'
        )
        response = self.client.delete(f'/api/notes/{note.id}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Note.objects.filter(id=note.id).exists())
    
    def test_unauthorized_access(self):
        """Test that unauthorized requests are rejected"""
        self.client.credentials()  # Remove authentication
        response = self.client.get('/api/notes/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class TranslationServiceTest(TestCase):
    """Test TranslationService"""
    
    def test_cache_key_generation(self):
        """Test cache key generation"""
        key = TranslationService.generate_cache_key('Hello', 'en', 'hi')
        self.assertIn('translation:en:hi:', key)
    
    def test_same_language_translation(self):
        """Test translation with same source and target language"""
        text = 'Hello World'
        translated, cached = TranslationService.translate(text, 'en', 'en')
        self.assertEqual(translated, text)
    
    def test_supported_languages(self):
        """Test getting supported languages"""
        languages = TranslationService.get_supported_languages()
        self.assertIn('en', languages)
        self.assertIn('hi', languages)
        self.assertIn('es', languages)


class AnalyticsAPITest(APITestCase):
    """Test Analytics API endpoints"""
    
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        
        # Get JWT token
        response = self.client.post('/api/token/', {
            'username': 'testuser',
            'password': 'testpass123'
        })
        self.token = response.data['access']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.token}')
        
        # Create test data
        self.note = Note.objects.create(
            user=self.user,
            title='Test Note',
            text='Test Text',
            language='en'
        )
        Translation.objects.create(
            note=self.note,
            translated_text='Texto de prueba',
            target_language='es'
        )
    
    def test_get_user_statistics(self):
        """Test getting user statistics"""
        response = self.client.get('/api/stats/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('total_notes', response.data)
        self.assertIn('total_translations', response.data)
        self.assertEqual(response.data['total_notes'], 1)
        self.assertEqual(response.data['total_translations'], 1)
    
    def test_unauthorized_analytics_access(self):
        """Test that unauthorized requests are rejected"""
        self.client.credentials()  # Remove authentication
        response = self.client.get('/api/stats/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
