from django.db import models


class Tariff(models.Model):
    rate = models.DecimalField(
        max_digits=10, decimal_places=2, verbose_name="Плата за руб/м²/мес"
    )
    start_date = models.DateField(null=False, verbose_name="Дата начала")
    finish_date = models.DateField(null=True, blank=True, verbose_name="Дата окончания")

    class Meta:
        db_table = "tariffs"
        verbose_name = "Тариф"
        verbose_name_plural = "Тарифы"

    def __str__(self) -> str:
        return f"{self.rate}"
