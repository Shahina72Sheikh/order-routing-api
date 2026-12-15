
from rest_framework import serializers

from .models import Driver, Truck, Order, Assignment


class DriverSerializer(serializers.ModelSerializer):
    class Meta:
        model = Driver
        fields = "__all__"


class TruckSerializer(serializers.ModelSerializer):
    class Meta:
        model = Truck
        fields = "__all__"


class OrderSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = "__all__"

    def validate_weight_kg(self, value):
        if value <= 0:
            raise serializers.ValidationError(
                "Weight must be greater than zero."
            )
        return value

    def validate_volume_m3(self, value):
        if value <= 0:
            raise serializers.ValidationError(
                "Volume must be greater than zero."
            )
        return value

    def validate_priority(self, value):
        if value not in ["express", "standard"]:
            raise serializers.ValidationError(
                "Priority must be express or standard."
            )
        return value

    def validate(self, data):
        for field in ["pickup_lat", "drop_lat"]:
            if field in data and not -90 <= data[field] <= 90:
                raise serializers.ValidationError(
                    {field: "Latitude must be between -90 and 90."}
                )

        for field in ["pickup_lon", "drop_lon"]:
            if field in data and not -180 <= data[field] <= 180:
                raise serializers.ValidationError(
                    {field: "Longitude must be between -180 and 180."}
                )

        return data


class AssignmentSerializer(serializers.ModelSerializer):
    driver = DriverSerializer(read_only=True)
    truck = TruckSerializer(read_only=True)
    order = OrderSerializer(read_only=True)

    class Meta:
        model = Assignment
        fields = "__all__"
