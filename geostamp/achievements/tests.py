from django.test import TestCase

from places.models import Place, Review, Visit
from places.services import create_place_visit, create_review
from users.models import User
from .models import Achievement, UserAchievement, UserStamp
from .services import award_review_achievements, award_stamp_achievements, give_stamp


class AchievementTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create(
            name="collector", email="collector@example.com", password="unused",
        )
        cls.place = Place.objects.create(
            name="Первое место", latitude=59.9, longitude=30.3, secret_key="01234567", stamp_image="stamps/first.png",
        )
        cls.second_place = Place.objects.create(
            name="Второе место", latitude=59.8, longitude=30.4, secret_key="12345678", stamp_image="stamps/second.png",
        )

    def achievement(self, code, condition, threshold=1, reward=50, active=True):
        return Achievement.objects.create(
            code=code, title=code, description="Тестовое достижение",
            condition=condition, threshold=threshold, reward_points=reward,
            is_active=active,
        )

    def test_stamp_is_issued_only_once_per_place(self):
        first, created = give_stamp(self.user, self.place)
        self.assertTrue(created)
        second, created = give_stamp(self.user, self.place)
        self.assertFalse(created)
        self.assertEqual(first.pk, second.pk)
        self.assertEqual(UserStamp.objects.count(), 1)

    def test_stamp_achievement_requires_threshold(self):
        achievement = self.achievement("two-stamps", Achievement.Condition.STAMPS, threshold=2)
        give_stamp(self.user, self.place)
        award_stamp_achievements(self.user)
        self.assertFalse(UserAchievement.objects.exists())
        self.user.refresh_from_db()
        self.assertEqual(self.user.points, 0)
        give_stamp(self.user, self.second_place)
        award_stamp_achievements(self.user)
        self.assertTrue(UserAchievement.objects.filter(user=self.user, achievement=achievement).exists())
        self.user.refresh_from_db()
        self.assertEqual(self.user.points, 50)

    def test_stamp_achievement_and_reward_are_not_duplicated(self):
        self.achievement("first-stamp", Achievement.Condition.STAMPS)
        give_stamp(self.user, self.place)
        award_stamp_achievements(self.user)
        award_stamp_achievements(self.user)
        self.user.refresh_from_db()
        self.assertEqual(UserAchievement.objects.count(), 1)
        self.assertEqual(self.user.points, 50)

    def test_inactive_achievement_is_not_awarded(self):
        self.achievement("inactive", Achievement.Condition.STAMPS, active=False)
        give_stamp(self.user, self.place)
        award_stamp_achievements(self.user)
        self.assertFalse(UserAchievement.objects.exists())
        self.user.refresh_from_db()
        self.assertEqual(self.user.points, 0)

    def test_stamp_achievement_is_awarded_during_checkin(self):
        achievement = self.achievement("first-visit", Achievement.Condition.STAMPS)
        create_place_visit(self.place, self.user, self.place.secret_key)
        self.assertTrue(UserAchievement.objects.filter(user=self.user, achievement=achievement).exists())
        self.user.refresh_from_db()
        self.assertEqual(self.user.points, 60)  # 10 за визит + 50 за достижение

    def test_review_achievement_is_awarded_during_review_creation(self):
        achievement = self.achievement("first-review", Achievement.Condition.REVIEWS, reward=30)
        Visit.objects.create(user=self.user, place=self.place)
        create_review(self.user, self.place, 5, "Отлично")
        self.assertTrue(UserAchievement.objects.filter(user=self.user, achievement=achievement).exists())
        self.user.refresh_from_db()
        self.assertEqual(self.user.points, 30)
        award_review_achievements(self.user)
        self.user.refresh_from_db()
        self.assertEqual(self.user.points, 30)
        self.assertEqual(UserAchievement.objects.count(), 1)

    def test_review_achievement_counts_only_users_own_reviews(self):
        self.achievement("two-reviews", Achievement.Condition.REVIEWS, threshold=2)
        other = User.objects.create(name="other", email="other@example.com", password="unused")
        Review.objects.create(user=self.user, place=self.place, rating=4)
        Review.objects.create(user=other, place=self.second_place, rating=5)
        award_review_achievements(self.user)
        self.assertFalse(UserAchievement.objects.exists())
        self.user.refresh_from_db()
        self.assertEqual(self.user.points, 0)
        Review.objects.create(user=self.user, place=self.second_place, rating=5)
        award_review_achievements(self.user)
        self.assertEqual(UserAchievement.objects.filter(user=self.user).count(), 1)

    def test_stamp_does_not_award_review_achievement(self):
        self.achievement("review-only", Achievement.Condition.REVIEWS)
        give_stamp(self.user, self.place)
        award_stamp_achievements(self.user)
        self.assertFalse(UserAchievement.objects.exists())