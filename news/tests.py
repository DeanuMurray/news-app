from django.test import TestCase, Client, override_settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from .models import Publisher, Article, Newsletter
from django.urls import reverse
from unittest.mock import patch
import json

User = get_user_model()


class ArticleModelTests(TestCase):
    def setUp(self):
        self.journalist = User.objects.create_user(username='john', password='pass', role='journalist')
        self.pub = Publisher.objects.create(name='Daily')

    def test_article_creation(self):
        article = Article.objects.create(title='Test', content='Test content', author=self.journalist, publisher=self.pub)
        self.assertFalse(article.approved)
        self.assertIsNone(article.approved_at)

    def test_article_approval(self):
        article = Article.objects.create(title='Test', content='Test', author=self.journalist, publisher=self.pub)
        article.approve()
        self.assertTrue(article.approved)
        self.assertIsNotNone(article.approved_at)


class ArticleAPITests(TestCase):
    def setUp(self):
        self.client = Client()
        # create users
        self.journalist = User.objects.create_user(username='john', password='pass', role='journalist', email='john@example.com')
        self.editor = User.objects.create_user(username='ed', password='pass', role='editor')
        self.reader = User.objects.create_user(username='r', password='pass', role='reader', email='r@example.com')

        # publisher and relations
        self.pub = Publisher.objects.create(name='Daily')
        self.pub.journalists.add(self.journalist)

        # articles
        self.a1 = Article.objects.create(title='Pub Article', content='Content', author=self.journalist, publisher=self.pub, approved=True)
        self.a2 = Article.objects.create(title='Personal Piece', content='Indie', author=self.journalist, approved=True)
        self.a_pending = Article.objects.create(title='Pending', content='Not approved', author=self.journalist, publisher=self.pub, approved=False)

        # reader subscribes to publisher
        self.reader.subscriptions_publishers.add(self.pub)

    @staticmethod
    def _results(resp):
        """Return the article list from either a paginated or bare JSON response."""
        body = resp.json()
        if isinstance(body, dict) and 'results' in body:
            return body['results']
        return body

    def test_get_publisher_articles(self):
        url = reverse('news-api:publisher-articles', args=(self.pub.pk,))
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        data = self._results(resp)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['title'], 'Pub Article')

    def test_get_publisher_articles_excludes_pending(self):
        url = reverse('news-api:publisher-articles', args=(self.pub.pk,))
        resp = self.client.get(url)
        titles = [d['title'] for d in self._results(resp)]
        self.assertNotIn('Pending', titles)

    def test_get_journalist_articles(self):
        url = reverse('news-api:journalist-articles', args=(self.journalist.pk,))
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        data = self._results(resp)
        self.assertEqual(len(data), 2)
        titles = {d['title'] for d in data}
        self.assertIn('Pub Article', titles)
        self.assertIn('Personal Piece', titles)

    def test_get_journalist_articles_excludes_pending(self):
        url = reverse('news-api:journalist-articles', args=(self.journalist.pk,))
        resp = self.client.get(url)
        titles = [d['title'] for d in self._results(resp)]
        self.assertNotIn('Pending', titles)

    @override_settings(NEWS_NOTIFY_ENABLED=True)
    @patch('news.signals.send_mail')
    def test_approval_triggers_email(self, mock_send):
        # create an unapproved article and approve it
        a = Article.objects.create(title='To Approve', content='X', author=self.journalist, publisher=self.pub, approved=False)
        a.approve()
        # send_mail should have been called for subscribers
        self.assertTrue(mock_send.called)

    @override_settings(NEWS_NOTIFY_ENABLED=True)
    @patch('news.signals.send_mail')
    def test_approval_sends_to_subscribed_readers(self, mock_send):
        # reader is subscribed to publisher
        a = Article.objects.create(title='To Send', content='X', author=self.journalist, publisher=self.pub, approved=False)
        a.approve()
        # email should be sent to reader
        self.assertTrue(mock_send.called)
        call_kwargs = mock_send.call_args[1] if mock_send.call_args[1] else {}
        recipients = mock_send.call_args[0][3] if len(mock_send.call_args[0]) > 3 else []
        self.assertIn(self.reader.email, recipients)


class ViewAccessControlTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.journalist = User.objects.create_user(username='john', password='pass', role='journalist')
        self.editor = User.objects.create_user(username='ed', password='pass', role='editor')
        self.reader = User.objects.create_user(username='r', password='pass', role='reader')
        self.pub = Publisher.objects.create(name='Daily')
        self.article = Article.objects.create(title='Test', content='Test', author=self.journalist, publisher=self.pub, approved=False)

    def test_review_articles_requires_editor(self):
        # Reader should not access
        self.client.login(username='r', password='pass')
        resp = self.client.get(reverse('news:review_list'))
        self.assertEqual(resp.status_code, 403)
        self.client.logout()

        # Journalist should not access
        self.client.login(username='john', password='pass')
        resp = self.client.get(reverse('news:review_list'))
        self.assertEqual(resp.status_code, 403)
        self.client.logout()

        # Editor should access
        self.client.login(username='ed', password='pass')
        resp = self.client.get(reverse('news:review_list'))
        self.assertEqual(resp.status_code, 200)

    def test_approve_article_requires_editor(self):
        self.client.login(username='r', password='pass')
        resp = self.client.get(reverse('news:approve_article', args=(self.article.pk,)))
        self.assertEqual(resp.status_code, 403)
