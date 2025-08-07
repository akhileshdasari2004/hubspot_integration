import json
import secrets
import base64
import asyncio
import requests
import httpx
import os
from fastapi import Request, HTTPException
from fastapi.responses import HTMLResponse

from integrations.integration_item import IntegrationItem
from redis_client import add_key_value_redis, get_value_redis, delete_key_redis

CLIENT_ID = os.getenv('NOTION_CLIENT_ID', '')
CLIENT_SECRET = os.getenv('NOTION_CLIENT_SECRET', '')

# Secure encoding
encoded_client_id_secret = base64.b64encode(
    f"{CLIENT_ID}:{CLIENT_SECRET}".encode()
).decode()

# Redirect URI
REDIRECT_URI = 'http://localhost:8000/integrations/notion/oauth2callback'

# Correct OAuth URLs
AUTH_URL = "https://www.notion.com/oauth2/v2.0/authorize"
TOKEN_URL = "https://www.notion.com/oauth2/v2.0/token"

# Generate authorization URL
async def authorize_notion(user_id, org_id):
    state_data = {
        'state': secrets.token_urlsafe(32),
        'user_id': user_id,
        'org_id': org_id
    }
    encoded_state = json.dumps(state_data)
    await add_key_value_redis(f'notion_state:{org_id}:{user_id}', encoded_state, expire=600)

    authorization_url = (
        f"{AUTH_URL}"
        f"?client_id={CLIENT_ID}"
        f"&response_type=code"
        f"&owner=user"
        f"&redirect_uri={REDIRECT_URI}"
        f"&state={encoded_state}"
    )

    return authorization_url

# OAuth2 callback handler
async def oauth2callback_notion(request: Request):
    if request.query_params.get('error'):
        raise HTTPException(status_code=400, detail=request.query_params.get('error'))

    code = request.query_params.get('code')
    encoded_state = request.query_params.get('state')
    state_data = json.loads(encoded_state)

    original_state = state_data.get('state')
    user_id = state_data.get('user_id')
    org_id = state_data.get('org_id')

    saved_state = await get_value_redis(f'notion_state:{org_id}:{user_id}')
    if not saved_state or original_state != json.loads(saved_state).get('state'):
        raise HTTPException(status_code=400, detail='State does not match.')

    async with httpx.AsyncClient() as client:
        response, _ = await asyncio.gather(
            client.post(
                TOKEN_URL,
                data={
                    'grant_type': 'authorization_code',
                    'code': code,
                    'redirect_uri': REDIRECT_URI
                },
                headers={
                    'Authorization': f'Basic {encoded_client_id_secret}',
                    'Content-Type': 'application/x-www-form-urlencoded',
                }
            ),
            delete_key_redis(f'notion_state:{org_id}:{user_id}')
        )

    if response.status_code != 200:
        raise HTTPException(status_code=400, detail='Failed to get token from Notion.')

    await add_key_value_redis(
        f'notion_credentials:{org_id}:{user_id}',
        json.dumps(response.json()),
        expire=600
    )

    return HTMLResponse(content="""
        <html><script>window.close();</script></html>
    """)

# Fetch stored credentials
async def get_notion_credentials(user_id, org_id):
    credentials = await get_value_redis(f'notion_credentials:{org_id}:{user_id}')
    if not credentials:
        raise HTTPException(status_code=400, detail='No credentials found.')
    credentials = json.loads(credentials)
    await delete_key_redis(f'notion_credentials:{org_id}:{user_id}')
    return credentials

# Utility to search deeply nested keys
def _recursive_dict_search(data, target_key):
    if target_key in data:
        return data[target_key]
    for value in data.values():
        if isinstance(value, dict):
            result = _recursive_dict_search(value, target_key)
            if result is not None:
                return result
        elif isinstance(value, list):
            for item in value:
                if isinstance(item, dict):
                    result = _recursive_dict_search(item, target_key)
                    if result is not None:
                        return result
    return None

# Create metadata item
def create_integration_item_metadata_object(response_json: dict) -> IntegrationItem:
    name = _recursive_dict_search(response_json.get('properties', {}), 'content')
    parent_type = response_json['parent']['type'] if response_json['parent']['type'] else ''
    parent_id = None if parent_type == 'workspace' else response_json['parent'][parent_type]
    name = name or _recursive_dict_search(response_json, 'content') or 'multi_select'
    name = response_json['object'] + ' ' + name

    return IntegrationItem(
        id=response_json['id'],
        type=response_json['object'],
        name=name,
        creation_time=response_json['created_time'],
        last_modified_time=response_json['last_edited_time'],
        parent_id=parent_id,
    )

# Pull metadata items from Notion
async def get_items_notion(credentials: str) -> list[IntegrationItem]:
    credentials = json.loads(credentials)
    response = requests.post(
        'https://api.notion.com/v1/search',
        headers={
            'Authorization': f'Bearer {credentials.get("access_token")}',
            'Notion-Version': '2022-06-28',
        },
    )

    if response.status_code != 200:
        raise HTTPException(status_code=response.status_code, detail=response.text)

    results = response.json().get('results', [])
    return [create_integration_item_metadata_object(result) for result in results]
