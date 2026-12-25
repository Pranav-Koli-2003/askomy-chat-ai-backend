# Omy AI – Backend API

A Django REST Framework backend for **Omy AI**, a multi-chat AI assistant powered by Google Gemini. It provides JWT-based authentication, per-user AI settings (system instruction and temperature), multiple chat threads, and persistent chat history.

## Features

- User registration and login with **JWT** (SimpleJWT) access/refresh tokens
- Auto-login check for authenticated users
- Per-user AI settings: **system instruction** and **temperature**
- Create, list, and delete **chat threads** (chat titles)
- Fetch the **message history** of any chat thread
- Send a prompt and get a Gemini response, with the full chat history sent as context
- Every prompt/response pair is saved to the database

## Tech Stack

| Layer | Technology |
|-------|------------|
| Framework | Django, Django REST Framework |
| Auth | `djangorestframework-simplejwt`, Django `User` model |
| AI | Google Gemini via the `google-genai` SDK |
| Config | `python-dotenv` |

## Project Structure (views file)

```
views.py
├── Create_account      # Register user + default settings + JWT
├── login_account       # Login with email/password + JWT
├── auto_login          # Verify token, return user info
├── system_instruction  # Get/update AI system prompt and temperature
├── new_chat            # Create / list / delete chat threads
├── AskOmy_chat_history # Get messages of one chat thread
└── AskOmy_Ai           # Send prompt to Gemini and save the reply
```

It also depends on `models.py` (`chat_instruction`, `chat_title`, `chat_history`) and `serializers.py` (`chat_title_serializers`, `chat_history_serializers`).

## Installation

```bash


python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install django djangorestframework djangorestframework-simplejwt \
            google-genai python-dotenv
```

## Environment Variables

Create a `.env` file in the project root:

```env
GOOGLE_API_KEY_Project=your_gemini_api_key_here
```

> Never commit `.env` to version control. Add it to `.gitignore`.

## Django Settings

Make sure `settings.py` includes:

```python
INSTALLED_APPS = [
    ...
    'rest_framework',
    'rest_framework_simplejwt',
    'ai_chat',
]

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ),
}
```

## Run the Project

```bash
python manage.py makemigrations
python manage.py migrate
python manage.py runserver
```

## API Endpoints

> Replace the URL paths below with the ones defined in your `urls.py`.
> Protected endpoints require the header: `Authorization: Bearer <access_token>`

### Authentication

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/create-account/` | No | Create a new account |
| POST | `/login/` | No | Log in and receive JWT tokens |
| GET | `/auto-login/` | Yes | Check that the token is valid |

**Create account – request**
```json
{
  "user_name": "john",
  "user_email": "john@example.com",
  "user_password": "StrongPass123"
}
```

**Response (201)**
```json
{
  "message": "User account created successfully.",
  "jwt_tokens": { "refresh": "...", "access": "..." }
}
```

**Login – request**
```json
{
  "user_email": "john@example.com",
  "user_password": "StrongPass123"
}
```

**Auto-login – response (200)**
```json
{
  "message": "User is authenticated.",
  "user_email": "john@example.com",
  "user_name": "john",
  "user_verified": "True"
}
```

### AI Settings

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/system-instruction/` | Yes | Get current temperature and system instruction |
| PUT | `/system-instruction/` | Yes | Update them |

**PUT – request**
```json
{
  "temperature_instruction": 0.7,
  "system_instruction": "You are a helpful coding assistant."
}
```
If `system_instruction` is an empty string, it resets to the default: *"You are a helpful assistant. Give accurate, concise, short summary type responses."*

### Chats

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/new-chat/` | Yes | Create a chat thread |
| GET | `/new-chat/` | Yes | List all your chat threads (newest first) |
| DELETE | `/new-chat/` | Yes | Delete a chat thread |
| POST | `/chat-history/` | Yes | Get messages for a chat thread |
| POST | `/ask-omy/` | Yes | Send a prompt and get an AI response |

**Create chat – request** (empty title becomes `"Greeting"`)
```json
{ "chat_title": "Python help" }
```

**Delete chat – request**
```json
{ "chat_title_id": 3 }
```

**Chat history – request**
```json
{ "chat_title_id": 3 }
```

**Ask Omy – request**
```json
{
  "chat_title_id": 3,
  "user_prompt": "Explain Django serializers in simple words."
}
```

**Response (200)**
```json
{ "askomy": "Serializers convert model data to JSON and back..." }
```

## How the Chat Flow Works

1. The user sends `chat_title_id` and `user_prompt` to the ask endpoint.
2. The backend loads the user's temperature and system instruction.
3. All previous messages in that chat are rebuilt as Gemini `Content` objects (`user` / `model` roles) and the new prompt is appended.
4. The request goes to Gemini using `generate_content_stream`, and the chunks are joined into one full response.
5. The prompt and response are saved to `chat_history`, and the response is returned as JSON.

## Data Models (expected)

| Model | Purpose |
|-------|---------|
| `chat_instruction` | Per-user `temperature_instruction` and `system_instruction` |
| `chat_title` | Chat threads (`user_chat_title_id`, `chat_title`) |
| `chat_history` | Messages (`user_chat_id`, `chat_history_title_id`, `user_chat_prompt`, `askomy_chat_response`) |

## Known Issues and Improvements

- **Duplicate title on signup:** `Create_account` creates an empty `chat_title` row for every new user, which will appear in the chat list. Consider removing it or giving it a default title.
- **Unused code:** `get_tokens_for_user` and `create_user_token_id` are never used, and the referenced `user_token` field does not exist on Django's default `User`.
- **Streaming is not exposed to the client:** the response is streamed from Gemini but fully collected before being returned. `StreamingHttpResponse` is imported but unused.
- **Validation:** `float(...)`, `int(...)` and `str(...)` on request data can raise errors or save `"None"` when fields are missing. Validate inputs first.
- **Ownership check:** `AskOmy_Ai` does not verify that `chat_title_id` belongs to the user.
- **Error handling:** wrap the Gemini call in `try/except` so API failures return a clean error response.
- **Model name:** confirm the model string (`gemini-3.6-flash`) is valid for your account, and consider moving it to settings or `.env`.
- **Cleanup:** remove `print(existing_history)` and `from .models import *` wildcard imports in production code.
- **Signup:** user lookup is by email but `username` must also be unique, so duplicate usernames will raise an error.

## License

