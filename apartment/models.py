from django.db import models

from house.models import House


class Apartment(models.Model):
    label = models.CharField(max_length=10, verbose_name="Номер помещения")
    house = models.ForeignKey(House, on_delete=models.CASCADE)

    class Meta:
        db_table = "apartments"
        verbose_name = "Помещение"
        verbose_name_plural = "Помещения"

    def __str__(self) -> str:
        return f"Адрес: {self.house.address}, номер помещения: {self.label}"


class ApartmentParams(models.Model):
    start_date = models.DateField(null=False, verbose_name="Дата начала")
    finish_date = models.DateField(null=True, blank=True, verbose_name="Дата окончания")
    area = models.DecimalField(
        max_digits=20, decimal_places=2, verbose_name="Площадь помещения"
    )

    apartment = models.ForeignKey(Apartment, on_delete=models.CASCADE)

    class Meta:
        db_table = "apartment_params"
        verbose_name = "Параметры для помещения"
        verbose_name_plural = "Параметры для помещений"

    def __str__(self) -> str:
        return f"Адрес: {self.apartment.house.address}, номер помещения: {self.apartment.label}"
