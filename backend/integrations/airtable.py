import datetime
import json
import secrets
import hashlib
import base64
import urllib.parse
import asyncio
import requests
import httpx

from fastapi import Request, HTTPException
from fastapi.responses import HTMLResponse

from integrations.integration_item import IntegrationItem
from redis_client import add_key_value_redis, get_value_redis, delete_key_redis

# Airtable OAuth credentials
CLIENT_ID = '3ec76c9b-4386-4078-b52b-fb5ddaf8339e'
CLIENT_SECRET = '62fe49b01a02d9b1fab94299d6ef213c43a017695b8bda53a324992951c7b41a'
REDIRECT_URI = 'http://localhost:8000/integrations/airtable/oauth2callback'
SCOPES = 'data.records:read data.records:write schema.bases:read'

# Encoded redirect URI for use in auth URL
encoded_redirect_uri = urllib.parse.quote(REDIRECT_URI)

# Authorization base URL
authorization_base_url = f'https://airtable.com/oauth2/v1/authorize?client_id={CLIENT_ID}&response_type=code&owner=user&redirect_uri={encoded_redirect_uri}'



async def authorize_airtable(user_id: str, org_id: str) -> str:
    state_data = {
        'state': secrets.token_urlsafe(32),
        'user_id': user_id,
        'org_id': org_id
    }
    encoded_state = base64.urlsafe_b64encode(json.dumps(state_data).encode()).decode()

    code_verifier = secrets.token_urlsafe(64)
    code_challenge = base64.urlsafe_b64encode(
        hashlib.sha256(code_verifier.encode()).digest()
    ).decode().replace("=", "")

    auth_url = (
        f'{authorization_base_url}&state={encoded_state}'
        f'&code_challenge={code_challenge}&code_challenge_method=S256&scope={SCOPES}'
    )

    await asyncio.gather(
        add_key_value_redis(f'airtable_state:{org_id}:{user_id}', json.dumps(state_data), expire=600),
        add_key_value_redis(f'airtable_verifier:{org_id}:{user_id}', code_verifier, expire=600),
    )

    return auth_url



async def oauth2callback_airtable(request: Request):
    if request.query_params.get('error'):
        raise HTTPException(status_code=400, detail=request.query_params.get('error_description'))

    code = request.query_params.get('code')
    encoded_state = request.query_params.get('state')
    state_data = json.loads(base64.urlsafe_b64decode(encoded_state).decode())

    original_state = state_data.get('state')
    user_id = state_data.get('user_id')
    org_id = state_data.get('org_id')

    saved_state, code_verifier = await asyncio.gather(
        get_value_redis(f'airtable_state:{org_id}:{user_id}'),
        get_value_redis(f'airtable_verifier:{org_id}:{user_id}'),
    )

    if not saved_state or original_state != json.loads(saved_state).get('state'):
        raise HTTPException(status_code=400, detail='State does not match.')

    async with httpx.AsyncClient() as client:
        response = await client.post(
            'https://airtable.com/oauth2/v1/token',
            data={
                'grant_type': 'authorization_code',
                'code': code,
                'redirect_uri': REDIRECT_URI,
                'client_id': CLIENT_ID,
                'client_secret': CLIENT_SECRET,
                'code_verifier': code_verifier,
            },
            headers={'Content-Type': 'application/x-www-form-urlencoded'}
        )

    if response.status_code != 200:
        raise HTTPException(status_code=400, detail='Failed to get access token from Airtable.')

    await add_key_value_redis(
        f'airtable_credentials:{org_id}:{user_id}',
        json.dumps(response.json()),
        expire=3600
    )

    return HTMLResponse(content="<html><script>window.close();</script></html>")



async def get_airtable_credentials(user_id: str, org_id: str):
    credentials = await get_value_redis(f'airtable_credentials:{org_id}:{user_id}')
    if not credentials:
        raise HTTPException(status_code=400, detail='No credentials found.')

    await delete_key_redis(f'airtable_credentials:{org_id}:{user_id}')
    return json.loads(credentials)



def create_integration_item_metadata_object(
    response_json: dict, item_type: str, parent_id=None, parent_name=None
) -> IntegrationItem:
    parent_id = None if parent_id is None else parent_id + '_Base'
    return IntegrationItem(
        id=response_json.get('id', '') + '_' + item_type,
        name=response_json.get('name', ''),
        type=item_type,
        parent_id=parent_id,
        parent_path_or_name=parent_name,
    )


def fetch_items(access_token: str, url: str, aggregated_response: list, offset: str = None):
    params = {'offset': offset} if offset else {}
    headers = {'Authorization': f'Bearer {access_token}'}

    response = requests.get(url, headers=headers, params=params)
    if response.status_code == 200:
        results = response.json().get('bases', [])
        offset = response.json().get('offset')

        aggregated_response.extend(results)
        if offset:
            fetch_items(access_token, url, aggregated_response, offset)


async def get_items_airtable(credentials: dict) -> list[IntegrationItem]:
    url = 'https://api.airtable.com/v0/meta/bases'
    access_token = credentials.get('access_token')

    bases = []
    fetch_items(access_token, url, bases)

    integration_items = []
    for base in bases:
        integration_items.append(
            create_integration_item_metadata_object(base, 'Base')
        )

        tables_response = requests.get(
            f'https://api.airtable.com/v0/meta/bases/{base.get("id")}/tables',
            headers={'Authorization': f'Bearer {access_token}'},
        )

        if tables_response.status_code == 200:
            for table in tables_response.json().get('tables', []):
                integration_items.append(
                    create_integration_item_metadata_object(
                        table,
                        'Table',
                        base.get('id'),
                        base.get('name'),
                    )
                )

    return integration_items
