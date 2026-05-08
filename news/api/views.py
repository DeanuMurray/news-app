from rest_framework import generics, permissions
from news.models import Article, Publisher
from .serializers import ArticleSerializer


class PublisherArticleList(generics.ListAPIView):
    serializer_class = ArticleSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        publisher_id = self.kwargs.get('publisher_pk')
        return Article.objects.filter(publisher__id=publisher_id, approved=True).order_by('-approved_at')


class JournalistArticleList(generics.ListAPIView):
    serializer_class = ArticleSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        journalist_id = self.kwargs.get('journalist_pk')
        return Article.objects.filter(author__id=journalist_id, approved=True).order_by('-approved_at')
