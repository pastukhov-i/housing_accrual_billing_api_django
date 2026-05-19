from datetime import date
from typing import Any

from rest_framework import serializers

from apartment.models import Apartment


class ApartmentSerializer(serializers.ModelSerializer[Apartment]):
    class Meta:
        model = Apartment
        fields = "__all__"


class AccrualResponseSerializer(serializers.Serializer):  # type: ignore[type-arg]
    total = serializers.DecimalField(max_digits=15, decimal_places=2)


class AccrualRequestSerializer(serializers.Serializer):  # type: ignore[type-arg]
    year = serializers.IntegerField(min_value=2000, max_value=2100)
    month = serializers.IntegerField(min_value=1, max_value=12)

    def validate(self, data: dict[str, Any]) -> dict[str, Any]:
        try:
            date(data["year"], data["month"], 1)
        except ValueError:
            raise serializers.ValidationError("Некорректная комбинация года и месяца")
        return data
