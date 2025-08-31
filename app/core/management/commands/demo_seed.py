from __future__ import annotations

from django.core.management.base import BaseCommand

from app.accounts.models import Account, AccountMember, User
from app.accounts.passwords import hash_password
from app.ledger.services import create_coin, mint, transfer


class Command(BaseCommand):
    help = "Seed demo data: user, coin, mint, transfer"

    def handle(self, *args, **options):
        user = User.objects.create(password_hash=hash_password("demo"))
        user_acc = Account.objects.create(kind="USER")
        AccountMember.objects.create(account=user_acc, user=user, role="owner")
        self.stdout.write(self.style.SUCCESS(f"Demo user UUID: {user.id} / password: demo"))

        coin = create_coin(str(user.id), "Demo Coin", "DEMO", None)
        self.stdout.write(self.style.SUCCESS(f"Created coin {coin.name} ({coin.id})"))

        mint(coin_id=str(coin.id), actor_user_id=str(user.id), amount=1_000)
        self.stdout.write(self.style.SUCCESS("Minted 1,000 to ISSUER"))

        # Create another user to receive transfer
        recv = User.objects.create(password_hash=hash_password("demo"))
        recv_acc = Account.objects.create(kind="USER")
        AccountMember.objects.create(account=recv_acc, user=recv, role="owner")

        transfer(
            coin_id=str(coin.id),
            actor_user_id=str(user.id),
            from_account=str(coin.issuer_account_id),
            to_account=str(recv_acc.id),
            amount=250,
            memo="demo airdrop",
        )
        self.stdout.write(self.style.SUCCESS("Transferred 250 to second user"))
