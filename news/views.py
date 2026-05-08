from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from .models import Article, Publisher
from .forms import ArticleForm


def _require_editor(user):
    """Raise PermissionDenied for authenticated non-editors."""
    if not user.is_authenticated:
        return
    if user.role != 'editor':
        raise PermissionDenied


def article_list(request):
    """Display all approved articles for readers to browse."""
    articles = Article.objects.filter(approved=True).select_related('author', 'publisher').order_by('-approved_at')
    return render(request, 'news/article_list.html', {'articles': articles})


def article_detail(request, pk):
    """Display a single approved article."""
    article = get_object_or_404(Article, pk=pk, approved=True)
    return render(request, 'news/article_detail.html', {'article': article})


@login_required
def my_articles(request):
    """Show a journalist their own submitted articles."""
    articles = Article.objects.filter(author=request.user).order_by('-created_at')
    return render(request, 'news/my_articles.html', {'articles': articles})


@login_required
def review_articles(request):
    """Show editors the queue of unapproved articles."""
    _require_editor(request.user)
    pending = Article.objects.filter(approved=False).select_related('author', 'publisher')
    return render(request, 'news/review_list.html', {'pending': pending})


@login_required
def approve_article(request, pk):
    """Allow an editor to approve a single article."""
    _require_editor(request.user)
    a = get_object_or_404(Article, pk=pk)
    if request.method == 'POST':
        a.approve()
        return redirect('news:review_list')
    return render(request, 'news/approve_confirm.html', {'article': a})


@login_required
def create_article(request):
    """Allow a journalist to submit a new article."""
    if request.method == 'POST':
        form = ArticleForm(request.POST)
        if form.is_valid():
            article = form.save(commit=False)
            article.author = request.user
            article.save()
            return redirect('news:my_articles')
    else:
        form = ArticleForm()
    return render(request, 'news/article_form.html', {'form': form})
