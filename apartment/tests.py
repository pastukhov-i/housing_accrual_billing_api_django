from datetime import date
from decimal import Decimal
from decimal import ROUND_HALF_UP

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework.test import APITestCase

from apartment.models import Apartment
from apartment.models import ApartmentParams
from house.models import House
from tariff.models import Tariff


class AccrualCalculationTests(APITestCase):
    def setUp(self) -> None:
        self.client = APIClient()

        self.house = House.objects.create(name="Тестовый дом")

        self.apartment = Apartment.objects.create(house=self.house, label=42)

        self.apartment_params = ApartmentParams.objects.create(
            apartment=self.apartment,
            start_date=date(2026, 1, 1),
            finish_date=date(2026, 12, 31),
            area=Decimal("50.00"),
        )

        self.tariff1 = Tariff.objects.create(
            rate=Decimal("300.00"),
            start_date=date(2026, 1, 1),
            finish_date=date(2026, 2, 28),
        )

        self.tariff2 = Tariff.objects.create(
            rate=Decimal("350.00"), start_date=date(2026, 3, 1), finish_date=None
        )

    def test_successful_accrual_calculation(self) -> None:
        """Тест успешного расчёта начислений за май 2026"""
        url = reverse("apartment-accrual", args=[self.apartment.pk])
        response = self.client.get(f"{url}?year=2026&month=5")

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Проверяем, что ответ содержит только поле total
        self.assertIn("total", response.data)
        self.assertEqual(len(response.data), 1)  # Только одно поле

        # Проверяем правильность расчёта
        expected_total = (
            Decimal("350.00") / Decimal("31") * Decimal("50.00") * Decimal("31")
        ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        self.assertEqual(Decimal(response.data["total"]), expected_total)

    def test_successful_accrual_with_different_tariff(self) -> None:
        """Тест успешного расчёта с другим тарифом"""
        # Меняем тариф
        self.tariff2.rate = Decimal("400.00")
        self.tariff2.save()

        url = reverse("apartment-accrual", args=[self.apartment.pk])
        response = self.client.get(f"{url}?year=2026&month=5")

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Проверяем правильность расчёта
        expected_total = (
            Decimal("400.00") / Decimal("31") * Decimal("50.00") * Decimal("31")
        ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        self.assertEqual(Decimal(response.data["total"]), expected_total)

    def test_missing_area_params(self) -> None:
        """Тест ошибки при отсутствии параметров площади"""
        # Удаляем параметры площади
        self.apartment_params.delete()

        url = reverse("apartment-accrual", args=[self.apartment.pk])
        response = self.client.get(f"{url}?year=2026&month=5")

        self.assertEqual(response.status_code, status.HTTP_422_UNPROCESSABLE_ENTITY)

        # Проверяем формат ошибки
        self.assertIn("error", response.data)
        self.assertIn("details", response.data)
        self.assertIsInstance(response.data["details"], list)
        self.assertTrue(len(response.data["details"]) > 0)
        self.assertIn("отсутствуют параметры площади", response.data["details"][0])

    def test_missing_tariff(self) -> None:
        """Тест ошибки при отсутствии тарифа"""
        # Удаляем все тарифы
        Tariff.objects.all().delete()

        url = reverse("apartment-accrual", args=[self.apartment.pk])
        response = self.client.get(f"{url}?year=2026&month=5")

        self.assertEqual(response.status_code, status.HTTP_422_UNPROCESSABLE_ENTITY)
        self.assertIn("отсутствует действующий тариф", response.data["details"][0])

    def test_invalid_parameters(self) -> None:
        """Тест невалидных параметров"""
        url = reverse("apartment-accrual", args=[self.apartment.pk])

        # Неверный месяц
        response = self.client.get(f"{url}?year=2026&month=13")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("error", response.data)
        self.assertIn("details", response.data)

        # Неверный год
        response = self.client.get(f"{url}?year=1800&month=5")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        # Отсутствуют параметры
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_nonexistent_apartment(self) -> None:
        """Тест для несуществующего помещения"""
        url = reverse("apartment-accrual", args=[9999])
        response = self.client.get(f"{url}?year=2026&month=5")

        self.assertEqual(response.status_code, status.HTTP_422_UNPROCESSABLE_ENTITY)
        self.assertIn("не найдено", response.data["details"][0])

    def test_tariff_change_during_month(self) -> None:
        """Тест смены тарифа в середине месяца"""
        # Создаём тарифы с разными ставками
        Tariff.objects.all().delete()

        Tariff.objects.create(
            rate=Decimal("300.00"),
            start_date=date(2026, 5, 1),
            finish_date=date(2026, 5, 15),
        )

        Tariff.objects.create(
            rate=Decimal("350.00"), start_date=date(2026, 5, 16), finish_date=None
        )

        url = reverse("apartment-accrual", args=[self.apartment.pk])
        response = self.client.get(f"{url}?year=2026&month=5")

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Ручной расчёт ожидаемой суммы
        # 15 дней по 300: 300/31 * 50 * 15
        # 16 дней по 350: 350/31 * 50 * 16
        expected = (
            Decimal("300") / Decimal("31") * Decimal("50") * Decimal("15")
            + Decimal("350") / Decimal("31") * Decimal("50") * Decimal("16")
        ).quantize(Decimal("0.01"))

        self.assertEqual(Decimal(response.data["total"]), expected)

    def test_area_change_during_month(self) -> None:
        """Тест изменения площади в середине месяца"""
        # Меняем параметры площади
        self.apartment_params.finish_date = date(2026, 5, 15)
        self.apartment_params.save()

        ApartmentParams.objects.create(
            apartment=self.apartment,
            start_date=date(2026, 5, 16),
            finish_date=None,
            area=Decimal("60.00"),
        )

        url = reverse("apartment-accrual", args=[self.apartment.pk])
        response = self.client.get(f"{url}?year=2026&month=5")

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Ручной расчёт ожидаемой суммы
        # 15 дней площадь 50: 350/31 * 50 * 15
        # 16 дней площадь 60: 350/31 * 60 * 16
        expected = (
            Decimal("350") / Decimal("31") * Decimal("50") * Decimal("15")
            + Decimal("350") / Decimal("31") * Decimal("60") * Decimal("16")
        ).quantize(Decimal("0.01"))

        self.assertEqual(Decimal(response.data["total"]), expected)
