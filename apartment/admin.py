from typing import Any

from django import forms
from django.contrib import admin
from django.core.exceptions import ValidationError
from django.db.models import Q

from apartment.models import Apartment
from apartment.models import ApartmentParams


class ApartmentParamsForm(forms.ModelForm):  # type: ignore[type-arg]
    class Meta:
        model = ApartmentParams
        fields = "__all__"

    def clean(self) -> dict[str, Any]:
        cleaned_data = super().clean()
        if cleaned_data:
            start_date = cleaned_data.get("start_date")
            finish_date = cleaned_data.get("finish_date")
            apartment = cleaned_data.get("apartment")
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
        if apartment and apartment.pk:
            overlapping = ApartmentParams.objects.filter(apartment=apartment)

            # Исключаем текущую запись при редактировании
            if self.instance and self.instance.pk:
                overlapping = overlapping.exclude(pk=self.instance.pk)

            # Условие пересечения интервалов
            condition = Q(start_date__lte=finish_date) if finish_date else Q()
            condition &= Q(finish_date__gte=start_date) | Q(finish_date__isnull=True)

            if overlapping.filter(condition).exists():
                raise ValidationError(
                    "Для данного помещения уже существуют параметры с пересекающимся интервалом действия."
                )

        return cleaned_data


class ApartmentParamsInline(admin.TabularInline):  # type: ignore[type-arg]
    model = ApartmentParams
    form = ApartmentParamsForm
    extra = 1


@admin.register(Apartment)
class ApartmentAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    list_display = (
        "id",
        "get_house_info",
        "label",
    )
    inlines = (ApartmentParamsInline,)

    @admin.display(description="Адрес дома", ordering="house__name")
    def get_house_info(self, obj: Apartment) -> str:
        return f"{obj.house.name}, {obj.house.address}"


@admin.register(ApartmentParams)
class ApartmentParamsAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    form = ApartmentParamsForm
    list_display = (
        "id",
        "get_house_info",
        "start_date",
        "finish_date",
        "area",
    )

    @admin.display(description="Адрес дома", ordering="house__name")
    def get_house_info(self, obj: ApartmentParams) -> str:
        return f"{obj.apartment.house.name}, {obj.apartment.house.address}, номер помещения: {obj.apartment.label}"
