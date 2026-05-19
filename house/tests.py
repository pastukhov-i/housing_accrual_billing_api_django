from datetime import date

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework.test import APITestCase

from house.models import House
from house.models import HouseParams


class HouseViewSetTests(APITestCase):
    def setUp(self) -> None:
        self.client = APIClient()
        # Дом с параметрами
        self.house1 = House.objects.create(name="Дом на Ленина, 15")

        self.params_active = HouseParams.objects.create(
            house=self.house1,
            start_date=date(2024, 1, 1),
            finish_date=date(2024, 6, 30),
            has_elevator=True,
        )

        self.params_infinite = HouseParams.objects.create(
            house=self.house1,
            start_date=date(2024, 7, 1),
            finish_date=None,  # бессрочно
            has_elevator=False,
        )

        self.params_old = HouseParams.objects.create(
            house=self.house1,
            start_date=date(2023, 1, 1),
            finish_date=date(2023, 12, 31),
            has_elevator=True,
        )

        # Дом без параметров
        self.house_empty = House.objects.create(name="Дом без параметров")

    def test_list_houses(self) -> None:
        """Получение списка всех домов — проверяет базовую работу API"""
        url = reverse("house-list")
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)

        # Проверяем структуру
        self.assertIn("id", response.data[0])
        self.assertIn("name", response.data[0])

    def test_get_all_params(self) -> None:
        """Получение всех параметров дома без фильтрации"""
        url = reverse("house-params", args=[self.house1.pk])
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 3)

    def test_filter_by_date_range(self) -> None:
        """Фильтрация параметров по диапазону дат — основной сценарий"""
        url = reverse("house-params", args=[self.house1.pk])
        response = self.client.get(
            f"{url}?start_date=2024-01-01&finish_date=2024-03-31"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["id"], self.params_active.pk)

    def test_filter_start_date_only(self) -> None:
        """Фильтрация только с from — поиск параметров, действующих с даты"""
        url = reverse("house-params", args=[self.house1.pk])
        response = self.client.get(f"{url}?start_date=2024-07-15")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["id"], self.params_infinite.pk)

    def test_filter_finish_date_only(self) -> None:
        """Фильтрация только с to — поиск параметров, начавшихся до даты"""
        url = reverse("house-params", args=[self.house1.pk])
        response = self.client.get(f"{url}?finish_date=2023-06-30")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["id"], self.params_old.pk)

    def test_infinite_param_always_found(self) -> None:
        """Бессрочный параметр должен находиться при любом start_date в будущем"""
        url = reverse("house-params", args=[self.house1.pk])
        response = self.client.get(f"{url}?start_date=2025-01-01")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertIsNone(response.data[0]["finish_date"])

    def test_empty_house_params(self) -> None:
        """Дом без параметров должен возвращать пустой список"""
        url = reverse("house-params", args=[self.house_empty.pk])
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, [])

    def test_nonexistent_house(self) -> None:
        """Запрос параметров несуществующего дома → 404"""
        url = reverse("house-params", args=[9999])
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_readonly_only(self) -> None:
        """ViewSet должен разрешать только GET-запросы"""
        # POST
        response_post = self.client.post(reverse("house-list"), {"name": "Test"})
        self.assertEqual(response_post.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

        # PUT
        response_put = self.client.put(
            reverse("house-detail", args=[self.house1.pk]), {"name": "Test"}
        )
        self.assertEqual(response_put.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

        # DELETE
        response_delete = self.client.delete(
            reverse("house-detail", args=[self.house1.pk])
        )
        self.assertEqual(
            response_delete.status_code, status.HTTP_405_METHOD_NOT_ALLOWED
        )
