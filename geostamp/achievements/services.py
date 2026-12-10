from django.db.models import F
from users.models import User
from places.models import Review
from .models import Achievement, UserAchievement, UserStamp


def award_stamp_achievements(user):
    stamp_count = UserStamp.objects.filter(user=user).count()

    achievements = Achievement.objects.filter(
        is_active=True,
        condition=Achievement.Condition.STAMPS,
        threshold__lte=stamp_count,
    )

    for achievement in achievements:
        _, created = UserAchievement.objects.get_or_create(
            user=user,
            achievement=achievement,
        )
        if created:
            User.objects.filter(pk=user.pk).update(
                points=F("points") + achievement.reward_points
            )

def give_stamp(user, place):
    stamp, created = UserStamp.objects.get_or_create(user=user, place=place)
    return stamp, created


def award_review_achievements(user):
    review_count = Review.objects.filter(user=user).count()

    achievements = Achievement.objects.filter(
        is_active=True,
        condition=Achievement.Condition.REVIEWS,
        threshold__lte=review_count,
    )

    for achievement in achievements:
        _, created = UserAchievement.objects.get_or_create(
            user=user,
            achievement=achievement,
        )

        if created:
            User.objects.filter(pk=user.pk).update(
                points=F("points") + achievement.reward_points
            )
