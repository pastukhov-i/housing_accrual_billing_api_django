from typing import Any

from django.db.models import Q
from django.db.models import QuerySet
from django_filters import rest_framework as filters

from house.models import HouseParams


class HouseParamsFilter(filters.FilterSet):
    start_date = filters.DateFilter(
        method="filter_by_date_range",
        field_name="start_date",
        help_text="Параметр дома по времени (начало отчета)",
    )
    finish_date = filters.DateFilter(
        method="filter_by_date_range",
        field_name="finish_date",
        help_text="Параметр дома по времени (конец отчета)",
    )

    class Meta:
        model = HouseParams
        fields = (
            "start_date",
            "finish_date",
        )

    def filter_by_date_range(
        self, queryset: QuerySet[HouseParams], name: str, value: Any
    ) -> QuerySet[HouseParams]:
        start_date = self.form.cleaned_data.get("start_date")
        finish_date = self.form.cleaned_data.get("finish_date")

        if name == "finish_date" or (name == "start_date" and not finish_date):
            if start_date and finish_date:
                return queryset.filter(
                    Q(start_date__lte=finish_date)
                    & (Q(finish_date__gte=start_date) | Q(finish_date__isnull=True))
                )
            elif start_date:
                return queryset.filter(
                    Q(finish_date__gte=start_date) | Q(finish_date__isnull=True)
                )
            elif finish_date:
                return queryset.filter(start_date__lte=finish_date)

        return queryset
