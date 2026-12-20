import pytest
from django.contrib import admin
from django.urls import reverse
from django.utils.timezone import localtime, now

from blog.models import Category, Comment, Location, Post


pytestmark = pytest.mark.django_db


def test_blog_models_registered_in_admin():
    assert all(
        admin.site.is_registered(model)
        for model in (Category, Location, Post, Comment)
    )


def test_author_controls_visibility_without_overriding_moderation(
    user, user_client, another_user_client,
):
    post = Post.objects.create(
        author=user, title='Публикация', text='Текст', pub_date=now(),
    )
    detail_url = reverse('blog:post_detail', args=[post.pk])
    edit_url = reverse('blog:edit_post', args=[post.pk])
    data = {
        'title': post.title,
        'text': post.text,
        'pub_date': localtime(post.pub_date).strftime('%Y-%m-%dT%H:%M:%S'),
    }

    assert another_user_client.post(edit_url, data).url == detail_url
    post.refresh_from_db()
    assert post.is_author_published

    assert user_client.post(edit_url, data).url == detail_url
    post.refresh_from_db()
    assert not post.is_author_published
    assert another_user_client.get(detail_url).status_code == 404
    assert post not in another_user_client.get(
        reverse('blog:index')
    ).context['page_obj']
    assert 'Пост снят с публикации автором' in user_client.get(
        detail_url
    ).content.decode()

    data.update(is_author_published='on', is_published='on')
    Post.objects.filter(pk=post.pk).update(is_published=False)
    assert user_client.post(edit_url, data).url == detail_url
    post.refresh_from_db()
    assert post.is_author_published
    assert not post.is_published
    assert another_user_client.get(detail_url).status_code == 404


def test_post_can_be_created_without_category_and_survives_category_removal(
    user, user_client, client, published_category,
):
    response = user_client.post(reverse('blog:create_post'), {
        'title': 'Публикация без категории',
        'text': 'Текст',
        'pub_date': localtime(now()).strftime('%Y-%m-%dT%H:%M:%S'),
    })
    assert response.url == reverse('blog:profile', args=[user.username])
    post = Post.objects.get(author=user)
    assert post.category is None

    post.category = published_category
    post.save(update_fields=['category'])
    published_category.delete()
    response = client.get(reverse('blog:post_detail', args=[post.pk]))
    assert response.status_code == 200
    assert 'не указана' in response.content.decode()
    assert 'категория снята' not in response.content.decode()
    assert post in client.get(reverse('blog:index')).context['page_obj']


def test_invalid_login_keeps_form_error_and_destination(client, django_user_model):
    django_user_model.objects.create_user('reader', password='TestPassword42')
    login_url = reverse('login')
    next_url = reverse('blog:create_post')
    data = {'username': 'reader', 'password': 'wrong', 'next': next_url}
    response = client.post(login_url, data)
    assert response.status_code == 200
    errors = response.context['form'].non_field_errors()
    assert errors and str(errors[0]) in response.content.decode()
    assert response.context['next'] == next_url
    assert '_auth_user_id' not in client.session

    data['password'] = 'TestPassword42'
    assert client.post(login_url, data).url == next_url
