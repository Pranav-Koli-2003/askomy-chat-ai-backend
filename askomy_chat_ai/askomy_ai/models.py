from django.db import models

class chat_instruction(models.Model):
    user_instruction_id = models.IntegerField()
    temperature_instruction = models.FloatField(default=0.5)
    system_instruction = models.TextField(default="You are a helpful assistant. Give accurate, concise, short summary type responses.")
    user_system_instruction = models.TextField(default='.')

 #   def __str__(self):
 #       return self.user_instruction_id


class chat_history(models.Model):
    user_chat_id = models.IntegerField()
    chat_history_title_id = models.IntegerField()
    user_chat_prompt = models.TextField()
    askomy_chat_response = models.TextField()

    def __str__(self):
        return self.user_chat_prompt

class chat_title(models.Model):
    user_chat_title_id = models.IntegerField()
    chat_title = models.CharField(max_length=250,default="Greeting")

    def __str__(self):  
        return self.chat_title

