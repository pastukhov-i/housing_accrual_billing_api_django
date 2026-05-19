from django.db import models


class House(models.Model):
    name = models.CharField(max_length=100, verbose_name="Название дома")
    address = models.CharField(max_length=100, verbose_name="Адрес")

    class Meta:
        db_table = "houses"
        verbose_name = "Дом"
        verbose_name_plural = "Дома"

    def __str__(self) -> str:
        return f"{self.name}, адрес: {self.address}"


class HouseParams(models.Model):
    start_date = models.DateField(null=False, verbose_name="Дата начала")
    finish_date = models.DateField(null=True, blank=True, verbose_name="Дата окончания")
    has_elevator = models.BooleanField(default=False, verbose_name="Наличие лифта")

    house = models.ForeignKey(House, on_delete=models.CASCADE, verbose_name="Дом")

    class Meta:
        db_table = "house_params"
        verbose_name = "Параметры для дома"
        verbose_name_plural = "Параметры для домов"

    def __str__(self) -> str:
        return f"{self.house.name}, адрес: {self.house.address}"
