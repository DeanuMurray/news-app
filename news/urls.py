from django.urls import path
from . import views

app_name = 'news'

urlpatterns = [
    path('', views.article_list, name='article_list'),
    path('<int:pk>/', views.article_detail, name='article_detail'),
    path('my-articles/', views.my_articles, name='my_articles'),
    path('create/', views.create_article, name='create_article'),
    path('review/', views.review_articles, name='review_list'),
    path('approve/<int:pk>/', views.approve_article, name='approve_article'),
]
