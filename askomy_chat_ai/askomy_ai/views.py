import os , json

from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.http import StreamingHttpResponse

from rest_framework.decorators import api_view, permission_classes, APIView
from rest_framework.permissions import AllowAny, IsAuthenticated, IsAdminUser, IsAuthenticatedOrReadOnly

from rest_framework.response import Response
from rest_framework import status

from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.authentication import JWTAuthentication

from django.contrib.auth.models import User

from datetime import datetime

from .models import *

from .serializers import *

from google import genai
from google.genai import types

from dotenv import load_dotenv


# get .env file api key
load_dotenv()

# gemini api key use 

client = genai.Client(api_key=os.getenv('GOOGLE_API_KEY_Project'))


# login view


def get_tokens_for_user(user):
    """
    Generates SimpleJWT tokens using user instance payload.
    """
    refresh = RefreshToken()
    # Attach custom model fields into JWT payload
    refresh['user_id'] = user.id
    refresh['user_email'] = user.user_email
    refresh['user_token'] = user.user_token

    return {
        'refresh': str(refresh),
        'access': str(refresh.access_token),
    }

#create account using jwt token and create default ai settings for user

@api_view(['POST', 'GET'])
@permission_classes([AllowAny])
def Create_account(request):
    if request.method == 'POST':
        user_name = request.data.get('user_name')
        user_email = request.data.get('user_email')
        user_password = request.data.get('user_password')

        # check required fields
        if not user_name or not user_email or not user_password:
            return Response({'message': 'user_name, user_email and user_password are required.'},
                            status=status.HTTP_400_BAD_REQUEST)

        # check duplicate email
        if User.objects.filter(email=user_email).exists():
            return Response({'message': 'User email already exists.'},
                            status=status.HTTP_400_BAD_REQUEST)
        #create user token id
        create_user_token_id = user_email + datetime.now().strftime("%Y%m%d%H%M%S%f")  # Unique token based on timestamp
        # create user in auth_user (password is hashed automatically)
        user = User.objects.create_user(
            username=user_name,
            email=user_email,
            password=user_password,

        )

        # create default AI settings for this user
        
        chat_instruction.objects.create(
            user_instruction_id=user.id,
        )
        chat_title.objects.create(
            user_chat_title_id=user.id,
        )

        # JWT tokens for instant auto-login
        refresh = RefreshToken.for_user(user)

        return Response({
            'message': 'User account created successfully.',
            'value':'True',
            'jwt_tokens': {
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            }
        }, status=status.HTTP_201_CREATED)

    return Response({'message': 'Please send a POST request with user details to create an account.'},
                    status=status.HTTP_200_OK)



# login view using jwt token
@api_view(['POST'])
@permission_classes([AllowAny])
def login_account(request):
    if request.method == 'POST':
        user_email = request.data.get('user_email')
        user_password = request.data.get('user_password')

        if not user_email or not user_password:
            return Response({'message': 'user_email and user_password are required.'},
                            status=status.HTTP_400_BAD_REQUEST)

        try:
            user = User.objects.get(email=user_email)
        except User.DoesNotExist:
            return Response({'message': 'User does not exist.'},
                            status=status.HTTP_404_NOT_FOUND)

        # correct way to verify the password
        if not user.check_password(user_password):
            return Response({'message': 'Invalid credentials.'},
                            status=status.HTTP_401_UNAUTHORIZED)

        refresh = RefreshToken.for_user(user)

        return Response({
            'message': 'User logged in successfully.',
            'user_name':user.username,
            'user_email':user.email,
            'value':'True',
            'jwt_tokens': {
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            }
        }, status=status.HTTP_200_OK)

    return Response({'message': 'Please send a POST request with login details.'},
                    status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def verify_user(request):
    user = request.user
    if user.is_authenticated:
        return Response({
            'message': 'User is authenticated.',
            'user_email': user.email,
            'user_name': user.username,
            'user_verified': "True",
        }, status=status.HTTP_200_OK)
    else:
        return Response({'message': 'User is not authenticated.','verified': "False"},
                        status=status.HTTP_401_UNAUTHORIZED)




#update user instruction settings
@api_view(['PUT', 'GET'])
@permission_classes([IsAuthenticated])
def system_instruction(request):
    user = request.user
    if request.method == 'PUT':
        temperature= float(request.data.get('temperature_instruction'))
        system = str(request.data.get('system_instruction'))

        
        chat_instruction.objects.filter(user_instruction_id=user.id).update(
            temperature_instruction=temperature,
            user_system_instruction=system
        )
            
          
        return Response({'message': 'User Instruction Updated Successfully.','update':'True'},
                        status=status.HTTP_200_OK)

    if request.method == 'GET':
        try:
            instruction_data = chat_instruction.objects.get(user_instruction_id=user.id)
            return Response({'temperature_instruction': instruction_data.temperature_instruction, 'system_instruction': instruction_data.user_system_instruction,}, status=status.HTTP_200_OK)
        except chat_instruction.DoesNotExist:
            return Response({'message': 'User instruction not found.'},
                            status=status.HTTP_404_NOT_FOUND)




#create new chat history for user
@api_view(['POST', 'GET','DELETE'])
@permission_classes([IsAuthenticated])
def new_chat(request):
    user = request.user
    if request.method == 'POST':
        chat_title_text = str(request.data.get('chat_title'))

        if chat_title_text == "":
            chat_title_text = "Greeting"

        # create new chat title for this user
        new_chat_title = chat_title.objects.create(
            user_chat_title_id=user.id,
            chat_title=chat_title_text
        )

        return Response({'message': 'New chat created successfully.','value':'True', 'chat_title': new_chat_title.chat_title}, status=status.HTTP_201_CREATED)

    if request.method == 'GET':
        #use serializer to get all chat titles for this user
        titles = chat_title.objects.filter(user_chat_title_id=user.id).order_by('-id')
        serializer = chat_title_serializers(titles, many=True)  # Order by id in descending order
        return Response(serializer.data, status=status.HTTP_200_OK)
    if request.method == 'DELETE':
        chat_title_id = int(request.data.get('chat_title_id'))
        try:
            chat_to_delete = chat_title.objects.get(id=chat_title_id, user_chat_title_id=user.id)
            chat_to_delete.delete()
            return Response({'message': 'Chat title deleted successfully.','value':'True'}, status=status.HTTP_200_OK)
        except chat_title.DoesNotExist:
            return Response({'message': 'Chat title not found.'}, status=status.HTTP_404_NOT_FOUND)



# create chat history for user and get chat history for user
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def AskOmy_chat_history(request):
    user = request.user
    if request.method == 'POST':
        chat_title_id = int(request.data.get('chat_title_id'))
        history = chat_history.objects.filter(user_chat_id=user.id, chat_history_title_id=chat_title_id)
        serializer = chat_history_serializers(history, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)




# chat with Omy Ai and get response from google gemini api
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def AskOmy_Ai(request):
    user = request.user
    if request.method == 'POST':
        chat_title_id = int(request.data.get('chat_title_id'))
        user_prompt = request.data.get('user_prompt')
        temperature = chat_instruction.objects.get(user_instruction_id=user.id).temperature_instruction
        system_role = chat_instruction.objects.get(user_instruction_id=user.id).system_instruction
        user_system_role = chat_instruction.objects.get(user_instruction_id=user.id).user_system_instruction

        #add all pesefic chat hostory
        chat = chat_history.objects.filter(user_chat_id=user.id, chat_history_title_id=chat_title_id)
        

        existing_history = []
        for chat_role in chat:
            existing_history.append(
                types.Content(
                    role="user",
                    parts=[types.Part.from_text(text=chat_role.user_chat_prompt)]
                )
            )
            existing_history.append(
                types.Content(
                    role="model",
                    parts=[types.Part.from_text(text=chat_role.askomy_chat_response)]
                )
            )
        existing_history.append(
                        types.Content(
                            role="user",
                            parts=[types.Part.from_text(text=user_prompt)]
                        )
                    )

        print(existing_history)
        #process all data and send to gemini ai and get response 
        gemini_response = client.models.generate_content_stream(
            model="gemini-3.6-flash",
            contents=existing_history,
            config={
                "temperature": temperature,
                "system_instruction": system_role+" "+user_system_role,
            }
        )

        #send gemini response to front-end using api and save to database 
        full_response=""
        for chunk in gemini_response:
            full_response += chunk.text
            
        serializer = chat_history_serializers(
                data={
                    'user_chat_id': user.id,
                    'chat_history_title_id':chat_title_id,
                    'user_chat_prompt' :user_prompt,
                    'askomy_chat_response':full_response,
                },
                partial=True
        )

        if serializer.is_valid():
            serializer.save()

        refresh = RefreshToken.for_user(user)

        return Response({
            'askomy': full_response,
            'jwt_tokens': {
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            }
        }, status=status.HTTP_200_OK)

