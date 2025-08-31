from __future__ import annotations

from django.db import migrations, models
import uuid
import django.utils.timezone


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("accounts", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="Coin",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        primary_key=True, default=uuid.uuid4, editable=False, serialize=False
                    ),
                ),
                ("name", models.TextField()),
                ("ticker", models.CharField(max_length=8, unique=True)),
                ("decimals", models.SmallIntegerField(default=0)),
                ("supply_cap", models.BigIntegerField(null=True, blank=True)),
                ("created_at", models.DateTimeField(default=django.utils.timezone.now)),
                (
                    "issuer_account",
                    models.OneToOneField(
                        on_delete=models.deletion.PROTECT,
                        related_name="issued_coin",
                        to="accounts.account",
                    ),
                ),
            ],
        ),
    ]
