from io import BytesIO

from PIL import Image
from django.contrib.auth.hashers import check_password, make_password
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from achievements.models import UserStamp
from places.models import Place
from .models import User


PASSWORD = "GeoStamp-test-2026"


class RegistrationTests(TestCase):
    def setUp(self):
        self.url = reverse("register_view")
        self.data = {
            "name": "new_user",
            "email": "new@example.com",
            "password": PASSWORD,
            "confirm_password": PASSWORD,
            "agreement": "on",
        }

    def test_registration_creates_user_and_session(self):
        response = self.client.post(self.url, self.data)
        self.assertRedirects(response, reverse("home"), fetch_redirect_response=False)
        user = User.objects.get(email=self.data["email"])
        self.assertEqual(user.name, self.data["name"])
        self.assertEqual(user.points, 0)
        self.assertNotEqual(user.password, PASSWORD)
        self.assertTrue(check_password(PASSWORD, user.password))
        self.assertEqual(self.client.session["user_id"], user.pk)
        self.assertEqual(self.client.session["user_name"], user.name)

    def test_registration_rejects_mismatched_passwords(self):
        response = self.client.post(self.url, {**self.data, "confirm_password": "different"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("confirm_password", response.context["reg"].errors)
        self.assertFalse(User.objects.exists())

    def test_registration_requires_agreement(self):
        data = self.data.copy()
        del data["agreement"]
        response = self.client.post(self.url, data)
        self.assertIn("agreement", response.context["reg"].errors)
        self.assertFalse(User.objects.exists())

    def test_registration_rejects_short_password(self):
        response = self.client.post(self.url, {
            **self.data, "password": "short", "confirm_password": "short",
        })
        self.assertIn("password", response.context["reg"].errors)
        self.assertFalse(User.objects.exists())

    def test_registration_rejects_duplicate_email_or_name(self):
        User.objects.create(
            name="existing", email="existing@example.com", password=make_password(PASSWORD),
        )
        for field, value in (("name", "existing"), ("email", "existing@example.com")):
            with self.subTest(field=field):
                response = self.client.post(self.url, {**self.data, field: value})
                self.assertIn(field, response.context["reg"].errors)
                self.assertEqual(User.objects.count(), 1)
                self.assertNotIn("user_id", self.client.session)


class AccountTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create(
            name="tester", email="tester@example.com",
            password=make_password(PASSWORD), email_confirmed=True, points=20,
        )

    def sign_in(self):
        # В проекте собственная авторизация через request.session.
        session = self.client.session
        session["user_id"] = self.user.pk
        session["user_name"] = self.user.name
        session.save()

    def test_login_with_correct_password(self):
        response = self.client.post(reverse("login_view"), {
            "email": self.user.email, "password": PASSWORD,
        })
        self.assertRedirects(response, reverse("home"), fetch_redirect_response=False)
        self.assertEqual(self.client.session["user_id"], self.user.pk)

    def test_login_rejects_wrong_credentials(self):
        for email, password in (
            (self.user.email, "wrong-password"), ("missing@example.com", PASSWORD),
        ):
            with self.subTest(email=email):
                response = self.client.post(reverse("login_view"), {
                    "email": email, "password": password,
                })
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.context["avt"].non_field_errors())
                self.assertNotIn("user_id", self.client.session)

    def test_logout_clears_session(self):
        self.sign_in()
        response = self.client.post(reverse("logout_view"))
        self.assertRedirects(response, reverse("home"), fetch_redirect_response=False)
        self.assertNotIn("user_id", self.client.session)
        self.assertNotIn("user_name", self.client.session)

    def test_logout_requires_post(self):
        self.sign_in()
        self.assertEqual(self.client.get(reverse("logout_view")).status_code, 405)
        self.assertEqual(self.client.session["user_id"], self.user.pk)

    def test_anonymous_cannot_open_profile(self):
        response = self.client.get(reverse("profile_view"))
        self.assertRedirects(response, reverse("login_view"), fetch_redirect_response=False)

    def test_profile_displays_points_rank_and_stamps(self):
        self.sign_in()
        User.objects.create(name="leader", email="leader@example.com", password="unused", points=50)
        place = Place.objects.create(name="Место", latitude=59.9, longitude=30.3)
        stamp = UserStamp.objects.create(user=self.user, place=place)
        response = self.client.get(reverse("profile_view"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["user"].pk, self.user.pk)
        self.assertEqual(response.context["user"].points, 20)
        self.assertEqual(response.context["rank"], 2)
        self.assertEqual(response.context["places_count"], 1)
        self.assertEqual(response.context["stamps"], [stamp])

    def test_change_password(self):
        self.sign_in()
        new_password = "new-GeoStamp-password"
        response = self.client.post(reverse("profile_view"), {
            "old_password": PASSWORD,
            "new_password": new_password,
            "confirm_password": new_password,
        })
        self.assertRedirects(response, reverse("profile_view"), fetch_redirect_response=False)
        self.user.refresh_from_db()
        self.assertTrue(check_password(new_password, self.user.password))
        self.assertFalse(check_password(PASSWORD, self.user.password))
        self.assertEqual(self.client.session["user_id"], self.user.pk)

    def test_change_password_rejects_wrong_old_password(self):
        self.sign_in()
        response = self.client.post(reverse("profile_view"), {
            "old_password": "wrong", "new_password": "new-password",
            "confirm_password": "new-password",
        })
        self.assertIn("old_password", response.context["password_form"].errors)
        self.user.refresh_from_db()
        self.assertTrue(check_password(PASSWORD, self.user.password))

    def test_change_email(self):
        self.sign_in()
        response = self.client.post(reverse("profile_view"), {
            "action": "change_email", "email": "changed@example.com",
            "current_password": PASSWORD,
        })
        self.assertRedirects(response, reverse("profile_view"), fetch_redirect_response=False)
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, "changed@example.com")
        self.assertFalse(self.user.email_confirmed)

    def test_change_email_rejects_occupied_address(self):
        self.sign_in()
        User.objects.create(name="other", email="busy@example.com", password="unused")
        response = self.client.post(reverse("profile_view"), {
            "action": "change_email", "email": "busy@example.com",
            "current_password": PASSWORD,
        })
        self.assertIn("email", response.context["email_form"].errors)
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, "tester@example.com")

    def test_change_email_rejects_wrong_password(self):
        self.sign_in()
        response = self.client.post(reverse("profile_view"), {
            "action": "change_email", "email": "changed@example.com",
            "current_password": "wrong",
        })
        self.assertIn("current_password", response.context["email_form"].errors)
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, "tester@example.com")

    def test_avatar_upload(self):
        self.sign_in()
        image = BytesIO()
        Image.new("RGB", (10, 10), "blue").save(image, format="PNG")
        upload = SimpleUploadedFile("avatar.png", image.getvalue(), content_type="image/png")
        response = self.client.post(reverse("upload_avatar"), {"avatar": upload})
        self.assertRedirects(response, reverse("profile_view"), fetch_redirect_response=False)
        self.user.refresh_from_db()
        self.assertTrue(self.user.avatar.name.startswith("avatars/"))
        self.assertTrue(self.user.avatar.storage.exists(self.user.avatar.name))
        self.user.avatar.delete(save=False)

    def test_avatar_rejects_non_image(self):
        self.sign_in()
        upload = SimpleUploadedFile("fake.png", b"not an image", content_type="image/png")
        response = self.client.post(reverse("upload_avatar"), {"avatar": upload})
        self.assertRedirects(response, reverse("profile_view"), fetch_redirect_response=False)
        self.user.refresh_from_db()
        self.assertFalse(self.user.avatar)

    def test_leaderboard_orders_users_and_handles_ties(self):
        User.objects.create(name="first", email="first@example.com", password="unused", points=40)
        User.objects.create(name="tie", email="tie@example.com", password="unused", points=40)
        response = self.client.get(reverse("leaderboard"))
        self.assertEqual(response.status_code, 200)
        leaders = list(response.context["leaders"])
        self.assertEqual([row["name"] for row in leaders], ["first", "tie", "tester"])
        self.assertEqual([row["rank"] for row in leaders], [1, 1, 3])