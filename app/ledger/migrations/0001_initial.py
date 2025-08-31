from __future__ import annotations

from django.db import migrations, models
import uuid
import django.utils.timezone


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("accounts", "0001_initial"),
        ("coins", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="WalletBalance",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        primary_key=True, default=uuid.uuid4, editable=False, serialize=False
                    ),
                ),
                ("balance", models.BigIntegerField(default=0)),
                ("updated_at", models.DateTimeField(default=django.utils.timezone.now)),
                (
                    "account",
                    models.ForeignKey(
                        on_delete=models.deletion.CASCADE,
                        related_name="balances",
                        to="accounts.account",
                    ),
                ),
                (
                    "coin",
                    models.ForeignKey(
                        on_delete=models.deletion.CASCADE, related_name="balances", to="coins.coin"
                    ),
                ),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(fields=["account", "coin"], name="uniq_account_coin"),
                ],
            },
        ),
        migrations.CreateModel(
            name="Transaction",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        primary_key=True, default=uuid.uuid4, editable=False, serialize=False
                    ),
                ),
                (
                    "kind",
                    models.CharField(
                        max_length=10, choices=[("MINT", "MINT"), ("TRANSFER", "TRANSFER")]
                    ),
                ),
                ("amount", models.BigIntegerField()),
                ("memo", models.TextField(null=True, blank=True)),
                ("created_at", models.DateTimeField(default=django.utils.timezone.now)),
                (
                    "coin",
                    models.ForeignKey(
                        on_delete=models.deletion.CASCADE,
                        related_name="transactions",
                        to="coins.coin",
                    ),
                ),
                (
                    "from_account",
                    models.ForeignKey(
                        null=True,
                        blank=True,
                        on_delete=models.deletion.SET_NULL,
                        related_name="outgoing",
                        to="accounts.account",
                    ),
                ),
                (
                    "to_account",
                    models.ForeignKey(
                        on_delete=models.deletion.PROTECT,
                        related_name="incoming",
                        to="accounts.account",
                    ),
                ),
            ],
        ),
    ]
