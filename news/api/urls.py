from django.urls import path
from .views import PublisherArticleList, JournalistArticleList

urlpatterns = [
    path('publishers/<int:publisher_pk>/articles/', PublisherArticleList.as_view(), name='publisher-articles'),
    path('journalists/<int:journalist_pk>/articles/', JournalistArticleList.as_view(), name='journalist-articles'),
]
