from rest_framework import serializers


class UniqueEntryMixin:
    """
    Миксин для проверки уникальности записи в моделях с пользователем и
    связанным объектом.
    """
    def validate_unique_entry(self, model, field_name, message):
        """
        Проверяет, существует ли уже запись с таким пользователем и
        связанным объектом.
        """
        user = self.context['request'].user
        entry = self.initial_data[field_name]
        if model.objects.filter(user=user, **{field_name: entry}).exists():
            raise serializers.ValidationError(message)
        return self.initial_data


class SelfReferenceMixin:
    """
    Миксин для проверки, что пользователь не ссылается на самого себя.
    """
    def validate_self_reference(self, field_name, message):
        """
        Проверяет, что пользователь не пытается ссылаться на самого себя.
        """
        user = self.context['request'].user
        if user == self.initial_data[field_name]:
            raise serializers.ValidationError(message)
        return self.initial_data
