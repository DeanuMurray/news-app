from django.test import TestCase, Client, override_settings
from django.contrib.auth import get_user_model
from django.urls import reverse
from unittest.mock import patch

from .models import Publisher, Article, Newsletter

User = get_user_model()


# ---------------------------------------------------------------------------
# Model tests
# ---------------------------------------------------------------------------

class ArticleModelTests(TestCase):
    def setUp(self):
        self.journalist = User.objects.create_user(
            username='john', password='pass', role='journalist'
        )
        self.pub = Publisher.objects.create(name='Daily News')

    def test_article_str(self):
        article = Article.objects.create(
            title='My Headline', content='Body', author=self.journalist
        )
        self.assertEqual(str(article), 'My Headline')

    def test_publisher_str(self):
        self.assertEqual(str(self.pub), 'Daily News')

    def test_newsletter_str(self):
        nl = Newsletter.objects.create(
            title='Weekly Digest', content='Content', author=self.journalist
        )
        self.assertEqual(str(nl), 'Weekly Digest')

    def test_article_defaults_unapproved(self):
        article = Article.objects.create(
            title='Test', content='Test content',
            author=self.journalist, publisher=self.pub
        )
        self.assertFalse(article.approved)
        self.assertIsNone(article.approved_at)

    def test_article_approval_sets_flags(self):
        article = Article.objects.create(
            title='Test', content='Test', author=self.journalist, publisher=self.pub
        )
        article.approve()
        self.assertTrue(article.approved)
        self.assertIsNotNone(article.approved_at)

    def test_approve_idempotent(self):
        """Calling approve() twice should not change approved_at."""
        article = Article.objects.create(
            title='Test', content='Test', author=self.journalist
        )
        article.approve()
        first_time = article.approved_at
        article.approve()
        self.assertEqual(article.approved_at, first_time)


# ---------------------------------------------------------------------------
# Article list / detail view tests
# ---------------------------------------------------------------------------

class ArticleListViewTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.journalist = User.objects.create_user(
            username='j', password='pass', role='journalist'
        )
        self.pub = Publisher.objects.create(name='Daily')
        self.approved = Article.objects.create(
            title='Published', content='Body',
            author=self.journalist, publisher=self.pub, approved=True
        )
        self.pending = Article.objects.create(
            title='Pending', content='Body',
            author=self.journalist, publisher=self.pub, approved=False
        )

    def test_list_returns_200(self):
        resp = self.client.get(reverse('news:article_list'))
        self.assertEqual(resp.status_code, 200)

    def test_list_shows_approved_articles(self):
        resp = self.client.get(reverse('news:article_list'))
        self.assertContains(resp, 'Published')

    def test_list_hides_unapproved_articles(self):
        resp = self.client.get(reverse('news:article_list'))
        self.assertNotContains(resp, 'Pending')

    def test_detail_approved_returns_200(self):
        resp = self.client.get(reverse('news:article_detail', args=(self.approved.pk,)))
        self.assertEqual(resp.status_code, 200)

    def test_detail_unapproved_returns_404(self):
        resp = self.client.get(reverse('news:article_detail', args=(self.pending.pk,)))
        self.assertEqual(resp.status_code, 404)


# ---------------------------------------------------------------------------
# Create / My-articles view tests
# ---------------------------------------------------------------------------

class CreateArticleViewTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.journalist = User.objects.create_user(
            username='j', password='pass', role='journalist'
        )
        self.pub = Publisher.objects.create(name='Daily')
        self.pub.journalists.add(self.journalist)

    def test_create_requires_login(self):
        resp = self.client.get(reverse('news:create_article'))
        self.assertNotEqual(resp.status_code, 200)

    def test_journalist_get_form(self):
        self.client.login(username='j', password='pass')
        resp = self.client.get(reverse('news:create_article'))
        self.assertEqual(resp.status_code, 200)

    def test_journalist_submit_article(self):
        self.client.login(username='j', password='pass')
        resp = self.client.post(reverse('news:create_article'), {
            'title': 'New Article', 'content': 'Article body', 'publisher': self.pub.pk
        })
        self.assertTrue(Article.objects.filter(title='New Article').exists())

    def test_my_articles_requires_login(self):
        resp = self.client.get(reverse('news:my_articles'))
        self.assertNotEqual(resp.status_code, 200)

    def test_my_articles_shows_own_articles(self):
        Article.objects.create(
            title='My Piece', content='Body', author=self.journalist
        )
        self.client.login(username='j', password='pass')
        resp = self.client.get(reverse('news:my_articles'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'My Piece')


# ---------------------------------------------------------------------------
# Access-control tests
# ---------------------------------------------------------------------------

class ViewAccessControlTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.journalist = User.objects.create_user(
            username='john', password='pass', role='journalist'
        )
        self.editor = User.objects.create_user(
            username='ed', password='pass', role='editor'
        )
        self.reader = User.objects.create_user(
            username='r', password='pass', role='reader'
        )
        self.pub = Publisher.objects.create(name='Daily')
        self.article = Article.objects.create(
            title='Test', content='Test',
            author=self.journalist, publisher=self.pub, approved=False
        )

    def test_review_articles_reader_forbidden(self):
        self.client.login(username='r', password='pass')
        resp = self.client.get(reverse('news:review_list'))
        self.assertEqual(resp.status_code, 403)

    def test_review_articles_journalist_forbidden(self):
        self.client.login(username='john', password='pass')
        resp = self.client.get(reverse('news:review_list'))
        self.assertEqual(resp.status_code, 403)

    def test_review_articles_editor_allowed(self):
        self.client.login(username='ed', password='pass')
        resp = self.client.get(reverse('news:review_list'))
        self.assertEqual(resp.status_code, 200)

    def test_approve_article_reader_forbidden(self):
        self.client.login(username='r', password='pass')
        resp = self.client.get(
            reverse('news:approve_article', args=(self.article.pk,))
        )
        self.assertEqual(resp.status_code, 403)

    def test_approve_article_editor_can_get(self):
        self.client.login(username='ed', password='pass')
        resp = self.client.get(
            reverse('news:approve_article', args=(self.article.pk,))
        )
        self.assertEqual(resp.status_code, 200)

    def test_approve_article_post_approves(self):
        self.client.login(username='ed', password='pass')
        self.client.post(
            reverse('news:approve_article', args=(self.article.pk,))
        )
        self.article.refresh_from_db()
        self.assertTrue(self.article.approved)


# ---------------------------------------------------------------------------
# REST API tests
# ---------------------------------------------------------------------------

class ArticleAPITests(TestCase):
    def setUp(self):
        self.client = Client()
        self.journalist = User.objects.create_user(
            username='john', password='pass', role='journalist',
            email='john@example.com'
        )
        self.editor = User.objects.create_user(
            username='ed', password='pass', role='editor'
        )
        self.reader = User.objects.create_user(
            username='r', password='pass', role='reader',
            email='r@example.com'
        )
        self.pub = Publisher.objects.create(name='Daily')
        self.pub.journalists.add(self.journalist)

        self.a1 = Article.objects.create(
            title='Pub Article', content='Content',
            author=self.journalist, publisher=self.pub, approved=True
        )
        self.a2 = Article.objects.create(
            title='Personal Piece', content='Indie',
            author=self.journalist, approved=True
        )
        self.a_pending = Article.objects.create(
            title='Pending', content='Not approved',
            author=self.journalist, publisher=self.pub, approved=False
        )
        self.reader.subscriptions_publishers.add(self.pub)

    @staticmethod
    def _results(resp):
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
        a = Article.objects.create(
            title='To Approve', content='X',
            author=self.journalist, publisher=self.pub, approved=False
        )
        a.approve()
        self.assertTrue(mock_send.called)

    @override_settings(NEWS_NOTIFY_ENABLED=True)
    @patch('news.signals.send_mail')
    def test_approval_sends_to_subscribed_readers(self, mock_send):
        a = Article.objects.create(
            title='To Send', content='X',
            author=self.journalist, publisher=self.pub, approved=False
        )
        a.approve()
        self.assertTrue(mock_send.called)
        recipients = mock_send.call_args[0][3] if len(mock_send.call_args[0]) > 3 else []
        self.assertIn(self.reader.email, recipients)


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
