from django.db import models


class User(models.Model):
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=30, unique=True, null=False)
    email = models.EmailField(max_length=50, unique=True, null=False)

    password = models.CharField(max_length=128, null=False)

    email_confirmed = models.BooleanField(default=False)
    registered_on = models.DateTimeField(auto_now_add=True)
    points = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.name} ({self.email})"
