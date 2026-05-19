from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response

from house.filters import HouseParamsFilter
from house.models import House
from house.models import HouseParams
from house.serializers import HouseParamsSerializer
from house.serializers import HouseSerializer


class HouseViewSet(viewsets.ReadOnlyModelViewSet):  # type: ignore[type-arg]
    queryset = House.objects.all()
    serializer_class = HouseSerializer

    @action(
        methods=["get"],
        detail=True,
        url_path="params",
        url_name="params",
        serializer_class=HouseParamsSerializer,
    )
    def get_house_params(self, request: Request, pk: int) -> Response:
        house = self.get_object()

        house_params = HouseParams.objects.filter(house=house)

        filtered_house_params = HouseParamsFilter(
            request.query_params, queryset=house_params
        ).qs

        return Response(self.serializer_class(filtered_house_params, many=True).data)
