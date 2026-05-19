from calendar import monthrange
from datetime import date
from datetime import timedelta
from decimal import Decimal
from decimal import ROUND_HALF_UP

from django.db.models import Q

from apartment.exceptions import AccrualValidationError
from apartment.models import Apartment
from apartment.models import ApartmentParams
from tariff.models import Tariff


class AccrualCalculator:
    def __init__(self, apartment_id: int, year: int, month: int):
        self.apartment_id = apartment_id
        self.year = year
        self.month = month
        self.days_in_month: int = monthrange(year, month)[1]
        self.current_apartment_params: ApartmentParams | None = None
        self.current_tariff: Tariff | None = None

    def calculate(self) -> Decimal:
        # Проверяем существование помещения
        try:
            apartment = Apartment.objects.select_related("house").get(
                pk=self.apartment_id
            )
        except Apartment.DoesNotExist:
            raise AccrualValidationError(
                f"Помещение с id={self.apartment_id} не найдено",
                errors=[f"Помещение с id={self.apartment_id} не найдено"],
            )

        # Получаем все дни месяца
        month_start = date(self.year, self.month, 1)
        month_end = date(self.year, self.month, self.days_in_month)

        # Рассчитываем для каждого дня
        total = Decimal("0.00")
        errors = []

        current_date = month_start
        while current_date <= month_end:
            try:
                daily_accrual = self._calculate_day(current_date, apartment)
                total += daily_accrual
            except AccrualValidationError as e:
                errors.extend(e.errors)

            current_date += timedelta(days=1)

        # Если есть ошибки — выбрасываем исключение
        if errors:
            raise AccrualValidationError(
                "Обнаружены ошибки при расчёте начислений", errors=errors
            )

        # Округляем итоговую сумму
        total_rounded = total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        return total_rounded

    def _calculate_day(self, target_date: date, apartment: Apartment) -> Decimal:
        # 1. Получаем площадь на этот день

        if not (
            self.current_apartment_params
            and self.current_apartment_params.start_date <= target_date
            and (
                (
                    self.current_apartment_params.finish_date
                    and target_date <= self.current_apartment_params.finish_date
                )
                or self.current_apartment_params.finish_date is None
            )
        ):
            apartment_params = ApartmentParams.objects.filter(
                apartment=apartment, start_date__lte=target_date
            ).filter(Q(finish_date__gte=target_date) | Q(finish_date__isnull=True))

            params_count = apartment_params.count()
            if params_count == 0:
                raise AccrualValidationError(
                    f"На {target_date} отсутствуют параметры площади",
                    errors=[
                        f"На {target_date} отсутствуют параметры площади помещения"
                    ],
                )

            self.current_apartment_params = apartment_params.first()

        if self.current_apartment_params:
            area = self.current_apartment_params.area
        else:
            raise ValueError

        if not (
            self.current_tariff
            and self.current_tariff.start_date <= target_date
            and (
                (
                    self.current_tariff.finish_date
                    and target_date <= self.current_tariff.finish_date
                )
                or self.current_tariff.finish_date is None
            )
        ):
            tariffs = Tariff.objects.filter(start_date__lte=target_date).filter(
                Q(finish_date__gte=target_date) | Q(finish_date__isnull=True)
            )

            tariff_count = tariffs.count()
            if tariff_count == 0:
                raise AccrualValidationError(
                    f"На {target_date} отсутствует тариф",
                    errors=[
                        f"На {target_date} отсутствует действующий тариф (нет ставки)"
                    ],
                )

            self.current_tariff = tariffs.first()

        if self.current_tariff:
            rate = self.current_tariff.rate
        else:
            raise ValueError

        # 3. Рассчитываем начисление за день
        days_in_month = Decimal(str(self.days_in_month))
        daily_rate = rate / days_in_month
        daily_accrual = area * daily_rate

        return daily_accrual
