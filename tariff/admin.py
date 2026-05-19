from typing import Any

from django import forms
from django.contrib import admin
from django.core.exceptions import ValidationError
from django.db.models import Q

from tariff.models import Tariff


class TariffForm(forms.ModelForm):  # type: ignore[type-arg]
    class Meta:
        model = Tariff
        fields = "__all__"

    def clean(self) -> dict[str, Any]:
        cleaned_data = super().clean()
        if cleaned_data:
            start_date = cleaned_data.get("start_date")
            finish_date = cleaned_data.get("finish_date")
        else:
            raise ValidationError("Не были переданы данные")

        # Проверка обязательности даты начала
        if not start_date:
            raise ValidationError("Дата начала действия обязательна.")

        # Проверка, что дата начала не позже даты окончания
        if finish_date and start_date > finish_date:
            raise ValidationError(
                "Дата начала действия не может быть позже даты окончания."
            )

        # Проверка на пересечение интервалов
        overlapping = Tariff.objects.all()

        # Исключаем текущую запись при редактировании
        if self.instance and self.instance.pk:
            overlapping = overlapping.exclude(pk=self.instance.pk)

        # Условие пересечения интервалов
        condition = Q(start_date__lte=finish_date) if finish_date else Q()
        condition &= Q(finish_date__gte=start_date) | Q(finish_date__isnull=True)

        if overlapping.filter(condition).exists():
            raise ValidationError(
                "Уже существует тариф с пересекающимся интервалом действия."
            )

        return cleaned_data


@admin.register(Tariff)
class TariffAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    form = TariffForm
    list_display = ("id", "rate", "start_date", "finish_date")
