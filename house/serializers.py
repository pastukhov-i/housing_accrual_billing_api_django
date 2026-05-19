from rest_framework import serializers

from house.models import House
from house.models import HouseParams


class HouseSerializer(serializers.ModelSerializer[House]):
    class Meta:
        model = House
        fields = "__all__"


class HouseParamsSerializer(serializers.ModelSerializer[HouseParams]):
    house = HouseSerializer(read_only=True)

    class Meta:
        model = HouseParams
        fields = "__all__"
