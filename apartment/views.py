from rest_framework import status
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response

from apartment.exceptions import AccrualValidationError
from apartment.models import Apartment
from apartment.serializers import AccrualRequestSerializer
from apartment.serializers import AccrualResponseSerializer
from apartment.serializers import ApartmentSerializer
from apartment.services import AccrualCalculator


class ApartmentViewSet(viewsets.ReadOnlyModelViewSet):  # type: ignore[type-arg]
    queryset = Apartment.objects.all()
    serializer_class = ApartmentSerializer

    @action(
        detail=True,
        methods=["get"],
        url_path="accrual",
        url_name="accrual",
        serializer_class=AccrualResponseSerializer,
    )
    def accrual(self, request: Request, pk: int) -> Response:
        # Валидация входных параметров
        request_serializer = AccrualRequestSerializer(data=request.query_params)
        if not request_serializer.is_valid():
            return Response(
                {
                    "error": "Неверные параметры запроса",
                    "details": request_serializer.errors,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        year = request_serializer.validated_data["year"]
        month = request_serializer.validated_data["month"]

        # Выполняем расчёт
        try:
            calculator = AccrualCalculator(apartment_id=int(pk), year=year, month=month)
            result = calculator.calculate()

            return Response(
                self.serializer_class({"total": result}).data,  # type: ignore[arg-type]
                status=status.HTTP_200_OK,
            )

        except AccrualValidationError as e:
            return Response(
                {"error": str(e), "details": e.errors},
                status=status.HTTP_422_UNPROCESSABLE_ENTITY,
            )
        except ValueError:
            return Response(
                {"error": "Ошибка при обработке данных", "details": []},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
