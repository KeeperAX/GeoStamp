from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from achievements.models import UserStamp
from users.models import User
from .models import Place, PlacePhoto, Review, Visit, generate_place_code
from .places_forms import PlaceVisitForm, ReviewForm
from .services import create_place_visit, create_review, update_place_rating


class PlaceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create(
            name="visitor", email="visitor@example.com", password="unused",
        )
        cls.other = User.objects.create(
            name="other", email="other@example.com", password="unused",
        )
        cls.place = Place.objects.create(
            name="Тестовое заведение", address="Тестовая улица, 1",
            latitude=59.9, longitude=30.3, secret_key="01234567",
        )

    def sign_in(self):
        session = self.client.session
        session["user_id"] = self.user.pk
        session["user_name"] = self.user.name
        session.save()

    def test_code_has_eight_digits(self):
        self.assertRegex(generate_place_code(), r"^[0-9]{8}$")

    def test_visit_form_preserves_leading_zero(self):
        form = PlaceVisitForm({"secret_key": "01234567"})
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["secret_key"], "01234567")

    def test_visit_form_rejects_invalid_format(self):
        for code in ("1234567", "123456789", "abcdefgh", ""):
            with self.subTest(code=code):
                self.assertFalse(PlaceVisitForm({"secret_key": code}).is_valid())

    def test_first_visit_creates_stamp_and_adds_points(self):
        visit, created = create_place_visit(self.place, self.user, "01234567")
        self.assertTrue(created)
        self.assertEqual(visit.user_id, self.user.pk)
        self.assertEqual(visit.place_id, self.place.pk)
        self.assertEqual(visit.visit_date, timezone.localdate())
        self.user.refresh_from_db()
        self.assertEqual(self.user.points, 10)
        self.assertTrue(UserStamp.objects.filter(user=self.user, place=self.place).exists())

    def test_wrong_code_does_not_create_visit_or_award_points(self):
        with self.assertRaises(ValidationError):
            create_place_visit(self.place, self.user, "87654321")
        self.user.refresh_from_db()
        self.assertEqual(self.user.points, 0)
        self.assertFalse(Visit.objects.exists())
        self.assertFalse(UserStamp.objects.exists())

    def test_same_day_visit_is_rejected(self):
        create_place_visit(self.place, self.user, self.place.secret_key)
        with self.assertRaises(ValidationError):
            create_place_visit(self.place, self.user, self.place.secret_key)
        self.user.refresh_from_db()
        self.assertEqual(self.user.points, 10)
        self.assertEqual(Visit.objects.count(), 1)
        self.assertEqual(UserStamp.objects.count(), 1)

    def test_next_day_visit_adds_points_but_not_another_stamp(self):
        visit, _ = create_place_visit(self.place, self.user, self.place.secret_key)
        Visit.objects.filter(pk=visit.pk).update(visit_date=timezone.localdate() - timedelta(days=1))
        _, created = create_place_visit(self.place, self.user, self.place.secret_key)
        self.assertFalse(created)
        self.user.refresh_from_db()
        self.assertEqual(self.user.points, 20)
        self.assertEqual(Visit.objects.count(), 2)
        self.assertEqual(UserStamp.objects.count(), 1)

    def test_two_users_can_visit_the_same_place_today(self):
        for user in (self.user, self.other):
            create_place_visit(self.place, user, self.place.secret_key)
        self.assertEqual(Visit.objects.count(), 2)
        self.assertEqual(UserStamp.objects.count(), 2)

    def test_daily_visit_database_constraint(self):
        Visit.objects.create(user=self.user, place=self.place)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Visit.objects.create(user=self.user, place=self.place)
        self.assertEqual(Visit.objects.count(), 1)

    def test_checkin_requires_authentication(self):
        response = self.client.post(reverse("checkin_place_form", args=[self.place.pk]), {
            "secret_key": self.place.secret_key,
        })
        self.assertRedirects(response, reverse("home"), fetch_redirect_response=False)
        self.assertFalse(Visit.objects.exists())

    def test_checkin_requires_post(self):
        response = self.client.get(reverse("checkin_place_form", args=[self.place.pk]))
        self.assertEqual(response.status_code, 405)

    def test_checkin_creates_visit_through_http(self):
        self.sign_in()
        response = self.client.post(reverse("checkin_place_form", args=[self.place.pk]), {
            "secret_key": self.place.secret_key,
        })
        self.assertRedirects(response, reverse("home"), fetch_redirect_response=False)
        self.assertTrue(Visit.objects.filter(user=self.user, place=self.place).exists())
        self.user.refresh_from_db()
        self.assertEqual(self.user.points, 10)

    def test_review_requires_visit(self):
        with self.assertRaises(ValidationError):
            create_review(self.user, self.place, 5, "Хорошее место")
        self.assertFalse(Review.objects.exists())
        self.place.refresh_from_db()
        self.assertEqual(self.place.rating, 0.0)

    def test_review_after_visit_updates_rating(self):
        Visit.objects.create(user=self.user, place=self.place)
        review = create_review(self.user, self.place, 4, "Хорошее место")
        self.assertEqual(review.rating, 4)
        self.assertEqual(review.text, "Хорошее место")
        self.place.refresh_from_db()
        self.assertEqual(self.place.rating, 4.0)

    def test_only_one_review_can_be_created_per_user_and_place(self):
        Visit.objects.create(user=self.user, place=self.place)
        create_review(self.user, self.place, 4, "Первый отзыв")
        with self.assertRaises(ValidationError):
            create_review(self.user, self.place, 5, "Второй отзыв")
        self.assertEqual(Review.objects.count(), 1)
        self.place.refresh_from_db()
        self.assertEqual(self.place.rating, 4.0)

    def test_review_rating_is_rounded(self):
        third = User.objects.create(name="third", email="third@example.com", password="unused")
        for user, rating in ((self.user, 5), (self.other, 5), (third, 3)):
            Visit.objects.create(user=user, place=self.place)
            create_review(user, self.place, rating)
        self.place.refresh_from_db()
        self.assertEqual(self.place.rating, 4.3)

    def test_review_form_rejects_invalid_rating_and_long_text(self):
        for rating in ("0", "6", "abc", ""):
            with self.subTest(rating=rating):
                self.assertFalse(ReviewForm({"rating": rating, "text": ""}).is_valid())
        self.assertFalse(ReviewForm({"rating": "5", "text": "a" * 1001}).is_valid())
        self.assertTrue(ReviewForm({"rating": "5", "text": ""}).is_valid())

    def test_review_rating_database_constraint(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Review.objects.create(user=self.user, place=self.place, rating=6)

    def test_empty_reviews_reset_rating_to_zero(self):
        self.place.rating = 3.5
        self.place.save(update_fields=["rating"])
        update_place_rating(self.place)
        self.place.refresh_from_db()
        self.assertEqual(self.place.rating, 0.0)

    def test_anonymous_cannot_publish_review(self):
        Visit.objects.create(user=self.user, place=self.place)
        response = self.client.post(reverse("add_review_form", args=[self.place.pk]), {
            "rating": 5, "text": "Отзыв",
        })
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Review.objects.exists())

    def test_review_without_visit_is_rejected_through_http(self):
        self.sign_in()
        response = self.client.post(reverse("add_review_form", args=[self.place.pk]), {
            "rating": 5, "text": "Отзыв",
        })
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Review.objects.exists())

    def test_review_can_be_published_and_edited_through_http(self):
        self.sign_in()
        Visit.objects.create(user=self.user, place=self.place)
        url = reverse("add_review_form", args=[self.place.pk])
        card_url = f"{reverse('home')}?place={self.place.pk}"
        response = self.client.post(url, {"rating": 4, "text": "Первый текст"})
        self.assertRedirects(response, card_url, fetch_redirect_response=False)
        review = Review.objects.get(user=self.user, place=self.place)
        self.assertEqual(review.rating, 4)
        response = self.client.post(url, {"rating": 5, "text": "Новый текст"})
        self.assertRedirects(response, card_url, fetch_redirect_response=False)
        self.assertEqual(Review.objects.count(), 1)
        review.refresh_from_db()
        self.assertEqual(review.rating, 5)
        self.assertEqual(review.text, "Новый текст")
        self.place.refresh_from_db()
        self.assertEqual(self.place.rating, 5.0)

    def test_home_page_loads(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "home.html")

    def test_places_api_returns_map_data_without_secret(self):
        response = self.client.get(reverse("places_api"))
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["id"], self.place.pk)
        self.assertEqual(data[0]["name"], self.place.name)
        self.assertEqual(data[0]["lat"], self.place.latitude)
        self.assertEqual(data[0]["lon"], self.place.longitude)
        self.assertNotIn("secret_key", data[0])

    def test_detail_api_has_user_specific_flags(self):
        url = reverse("place_detail_api", args=[self.place.pk])
        data = self.client.get(url).json()
        self.assertFalse(data["is_authenticated"])
        self.assertFalse(data["has_visited"])
        self.assertFalse(data["has_reviewed"])
        self.sign_in()
        Visit.objects.create(user=self.user, place=self.place)
        data = self.client.get(url).json()
        self.assertTrue(data["is_authenticated"])
        self.assertTrue(data["has_visited"])
        self.assertFalse(data["has_reviewed"])
        create_review(self.user, self.place, 5, "Мой отзыв")
        data = self.client.get(url).json()
        self.assertTrue(data["has_reviewed"])
        self.assertIn("Ваш отзыв", data["reviews_html"])
        self.assertNotIn("secret_key", data)

    def test_detail_api_displays_own_review_first(self):
        self.sign_in()
        Review.objects.create(user=self.user, place=self.place, rating=4, text="OWN_TEXT")
        Review.objects.create(user=self.other, place=self.place, rating=5, text="OTHER_TEXT")
        html = self.client.get(reverse("place_detail_api", args=[self.place.pk])).json()["reviews_html"]
        self.assertLess(html.index("OWN_TEXT"), html.index("OTHER_TEXT"))
        self.assertEqual(html.count("OTHER_TEXT"), 1)

    def test_detail_api_returns_not_found_for_missing_place(self):
        response = self.client.get(reverse("place_detail_api", args=[self.place.pk + 1000]))
        self.assertEqual(response.status_code, 404)

    def test_place_photos_are_sorted_by_order(self):
        second = PlacePhoto.objects.create(place=self.place, image="places/b.png", order=2)
        first = PlacePhoto.objects.create(place=self.place, image="places/a.png", order=1)
        data = self.client.get(reverse("place_detail_api", args=[self.place.pk])).json()
        self.assertEqual([photo["id"] for photo in data["photos"]], [first.pk, second.pk])