from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.timezone import now
from django.views.decorators.http import require_http_methods, require_POST

from core.constants import POSTS_BY_PAGE

from .forms import CommentForm, PostForm, ProfileForm
from .models import Category, Comment, Post


def published_posts():
    return Q(
        is_published=True,
        pub_date__lte=now(),
        category__is_published=True,
    )


def paginate_posts(request, posts):
    posts = (
        posts.select_related('author', 'category', 'location')
        .annotate(comment_count=Count('comments'))
        .order_by('-pub_date', '-pk')
    )
    return Paginator(posts, POSTS_BY_PAGE).get_page(request.GET.get('page'))


def visible_post_or_404(user, post_id):
    visibility = published_posts()
    if user.is_authenticated:
        visibility |= Q(author=user)
    return get_object_or_404(
        Post.objects.select_related('author', 'category', 'location'),
        visibility, pk=post_id,
    )


def index(request):
    page_obj = paginate_posts(
        request, Post.objects.filter(published_posts())
    )
    return render(request, 'blog/index.html', {'page_obj': page_obj})


def category_posts(request, category_slug):
    category = get_object_or_404(
        Category, slug=category_slug, is_published=True
    )
    page_obj = paginate_posts(
        request, category.posts.filter(published_posts())
    )
    return render(request, 'blog/category.html', {
        'category': category,
        'page_obj': page_obj,
    })


def profile(request, username):
    profile_user = get_object_or_404(get_user_model(), username=username)
    posts = profile_user.posts.all()
    if request.user != profile_user:
        posts = posts.filter(published_posts())
    return render(request, 'blog/profile.html', {
        'profile': profile_user,
        'page_obj': paginate_posts(request, posts),
    })


@login_required
@require_http_methods(['GET', 'HEAD', 'POST'])
def edit_profile(request):
    form = ProfileForm(
        request.POST if request.method == 'POST' else None,
        instance=request.user,
    )
    if form.is_valid():
        profile_user = form.save()
        return redirect('blog:profile', username=profile_user.username)
    return render(request, 'blog/user.html', {'form': form})


def render_post_detail(request, post, form):
    return render(request, 'blog/detail.html', {
        'post': post,
        'form': form,
        'comments': post.comments.select_related('author'),
    })


def post_detail(request, post_id):
    post = visible_post_or_404(request.user, post_id)
    return render_post_detail(request, post, CommentForm())


@login_required
@require_http_methods(['GET', 'HEAD', 'POST'])
def create_post(request):
    form = PostForm(
        request.POST if request.method == 'POST' else None,
        request.FILES if request.method == 'POST' else None,
        instance=Post(author=request.user),
    )
    if form.is_valid():
        form.save()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/create.html', {'form': form})


@login_required
@require_http_methods(['GET', 'HEAD', 'POST'])
def edit_post(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    if post.author_id != request.user.pk:
        return redirect('blog:post_detail', post_id=post_id)
    form = PostForm(
        request.POST if request.method == 'POST' else None,
        request.FILES if request.method == 'POST' else None,
        instance=post,
    )
    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/create.html', {'form': form})


@login_required
@require_http_methods(['GET', 'HEAD', 'POST'])
def delete_post(request, post_id):
    post = get_object_or_404(
        Post.objects.select_related('location'), pk=post_id
    )
    if post.author_id != request.user.pk:
        return redirect('blog:post_detail', post_id=post_id)
    if request.method == 'POST':
        post.delete()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/create.html', {
        'form': PostForm(instance=post),
    })


@login_required
@require_POST
def add_comment(request, post_id):
    post = visible_post_or_404(request.user, post_id)
    form = CommentForm(
        request.POST,
        instance=Comment(post=post, author=request.user),
    )
    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post_id)
    return render_post_detail(request, post, form)


@login_required
@require_http_methods(['GET', 'HEAD', 'POST'])
def edit_comment(request, post_id, comment_id):
    post = visible_post_or_404(request.user, post_id)
    comment = get_object_or_404(post.comments, pk=comment_id)
    if comment.author_id != request.user.pk:
        return redirect('blog:post_detail', post_id=post_id)
    form = CommentForm(
        request.POST if request.method == 'POST' else None,
        instance=comment,
    )
    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/comment.html', {
        'form': form,
        'comment': comment,
    })


@login_required
@require_http_methods(['GET', 'HEAD', 'POST'])
def delete_comment(request, post_id, comment_id):
    post = visible_post_or_404(request.user, post_id)
    comment = get_object_or_404(post.comments, pk=comment_id)
    if comment.author_id != request.user.pk:
        return redirect('blog:post_detail', post_id=post_id)
    if request.method == 'POST':
        comment.delete()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/comment.html', {'comment': comment})
