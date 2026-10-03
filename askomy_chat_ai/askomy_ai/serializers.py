from rest_framework import serializers
from .models import *



class chat_instruction_serializers(serializers.ModelSerializer):
    class Meta:
        model = chat_instruction
        fields = '__all__'

class chat_title_serializers(serializers.ModelSerializer):
    class Meta:
        model = chat_title
        fields = '__all__'

class chat_history_serializers(serializers.ModelSerializer):
    class Meta:
        model = chat_history
        fields = '__all__'

