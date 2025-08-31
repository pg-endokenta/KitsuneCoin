from __future__ import annotations

from rest_framework import serializers


class RegisterSerializer(serializers.Serializer):
    password = serializers.CharField(min_length=6, max_length=128)


class LoginSerializer(serializers.Serializer):
    uuid = serializers.UUIDField()
    password = serializers.CharField()


class CreateCoinSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=200)


class MintSerializer(serializers.Serializer):
    amount = serializers.IntegerField(min_value=1)
    memo = serializers.CharField(required=False, allow_blank=True, allow_null=True)


class TransferSerializer(serializers.Serializer):
    coin_id = serializers.UUIDField()
    from_account = serializers.UUIDField()
    to_account = serializers.UUIDField()
    amount = serializers.IntegerField(min_value=1)
    memo = serializers.CharField(required=False, allow_blank=True, allow_null=True)


class WalletQuerySerializer(serializers.Serializer):
    account_id = serializers.UUIDField()


class TransactionsQuerySerializer(serializers.Serializer):
    account_id = serializers.UUIDField()
    limit = serializers.IntegerField(required=False, default=50, min_value=1, max_value=200)


class ProfileUpdateSerializer(serializers.Serializer):
    display_name = serializers.CharField(min_length=1, max_length=200)
