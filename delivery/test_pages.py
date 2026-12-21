import pytest
from django.urls import reverse

@pytest.mark.django_db
def test_index_page(client):
    response = client.get(reverse("index"))

    assert response.status_code == 200
    assert response.templates[0].name == "delivery/index.html"
    assert b"Welcome | Jobify" in response.content
    assert b'href="/open_signin"' in response.content


@pytest.mark.django_db
def test_signin_page(client):
    response = client.get(reverse("open_signin"))

    assert response.status_code == 200
    assert response.templates[0].name == "delivery/signin.html"
    assert b"Sign In to Jobify" in response.content
    assert b'action="/signin" method="post"' in response.content
    assert b'name="username"' in response.content
    assert b'name="password"' in response.content


@pytest.mark.django_db
def test_signup_page(client):
    response = client.get(reverse("open_signup"))

    assert response.status_code == 200