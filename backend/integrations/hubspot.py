

import datetime
import json
import secrets
from fastapi import Request, HTTPException
from fastapi.responses import HTMLResponse
import httpx
import asyncio
import base64
import hashlib
import uuid
import requests

from integrations.integration_item import IntegrationItem
from redis_client import add_key_value_redis, get_value_redis, delete_key_redis

# HubSpot OAuth2 Configuration
CLIENT_ID = '38cce2e7-140a-4523-b773-384b578cdb32'  
CLIENT_SECRET = 'd2e71a94-1e51-4191-bbf4-bc7d96a4f136' 
REDIRECT_URI = 'http://localhost:8000/integrations/hubspot/oauth2callback'
AUTHORIZATION_URL = f'https://app-na2.hubspot.com/oauth/authorize?client_id={CLIENT_ID}&redirect_uri={REDIRECT_URI}'

# Scopes for HubSpot API access
SCOPES = 'oauth crm.objects.contacts.read crm.objects.companies.read'

async def authorize_hubspot(user_id: str, org_id: str):
    state = secrets.token_urlsafe(32)
    state_data = {
        "state": state,
        "user_id": user_id,
        "org_id": org_id
    }
    encoded_state = base64.urlsafe_b64encode(json.dumps(state_data).encode()).decode()
    await add_key_value_redis(f"hubspot_state:{org_id}:{user_id}", json.dumps({"state": state}), expire=3600)
    
    scopes = "crm.objects.contacts.read crm.objects.companies.read"
    auth_url = f"https://app.hubspot.com/oauth/authorize?client_id={CLIENT_ID}&redirect_uri={REDIRECT_URI}&scope={scopes}&state={encoded_state}"
    return auth_url

async def oauth2callback_hubspot(request: Request):
    if request.query_params.get('error'):
        raise HTTPException(status_code=400, detail=request.query_params.get('error_description'))
    
    code = request.query_params.get('code')
    encoded_state = request.query_params.get('state')
    state_data = json.loads(base64.urlsafe_b64decode(encoded_state).decode('utf-8'))

    original_state = state_data.get('state')
    user_id = state_data.get('user_id')
    org_id = state_data.get('org_id')
    test_id = state_data.get('test_id')
    test_name = state_data.get('test_name')

    saved_state = await get_value_redis(f'hubspot_state:{org_id}:{user_id}')

    if not saved_state or original_state != json.loads(saved_state).get('state'):
        raise HTTPException(status_code=400, detail='State does not match.')

    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                'https://api.hubapi.com/oauth/v1/token',
                data={
                    'grant_type': 'authorization_code',
                    'client_id': CLIENT_ID,
                    'client_secret': CLIENT_SECRET,
                    'redirect_uri': REDIRECT_URI,
                    'code': code
                },
                headers={
                    'Content-Type': 'application/x-www-form-urlencoded'
                }
            )

            print(f"Token response status: {response.status_code}")
            print(f"Token response: {response.text}")

            if response.status_code != 200:
                error_detail = response.text
                try:
                    error_json = response.json()
                    error_detail = error_json.get('message', error_detail)
                except:
                    pass
                raise HTTPException(status_code=400, detail=f'Failed to get access token: {error_detail}')

            token_data = response.json()
            if not token_data.get('access_token'):
                raise HTTPException(status_code=400, detail='No access token in response')

        await delete_key_redis(f'hubspot_state:{org_id}:{user_id}')
        
    
        token_data['user_id'] = user_id
        token_data['org_id'] = org_id
        token_data['test_id'] = test_id
        token_data['test_name'] = test_name
       
        await add_key_value_redis(f'hubspot_credentials:{org_id}:{user_id}', json.dumps(token_data), expire=3600)
        
        close_window_script = """
        <html>
            <script>
                window.close();
            </script>
        </html>
        """
        return HTMLResponse(content=close_window_script)
    except Exception as e:
        print(f"Error in oauth2callback: {str(e)}")
        raise HTTPException(status_code=400, detail=f'Failed to process OAuth callback: {str(e)}')

async def get_hubspot_credentials(user_id: str, org_id: str):
    credentials = await get_value_redis(f"hubspot_credentials:{org_id}:{user_id}")
    if not credentials:
        raise HTTPException(status_code=404, detail="No credentials found")
    return json.loads(credentials)

async def refresh_hubspot_token(credentials):
    refresh_token = credentials.get('refresh_token')
    if not refresh_token:
        raise HTTPException(status_code=400, detail='No refresh token found.')
    
    async with httpx.AsyncClient() as client:
        response = await client.post(
            'https://api.hubapi.com/oauth/v1/token',
            data={
                'grant_type': 'refresh_token',
                'client_id': CLIENT_ID,
                'client_secret': CLIENT_SECRET,
                'refresh_token': refresh_token
            },
            headers={
                'Content-Type': 'application/x-www-form-urlencoded'
            }
        )
        
        if response.status_code != 200:
            raise HTTPException(status_code=400, detail='Failed to refresh token.')
        
        return response.json()

async def get_items_hubspot(credentials: str):
    try:
        credentials = json.loads(credentials)
        access_token = credentials.get("access_token")
        if not access_token:
            raise HTTPException(status_code=400, detail="No access token found in credentials")
        
        # Fetch contacts
        contacts_response = requests.get(
            "https://api.hubapi.com/crm/v3/objects/contacts",
            headers={"Authorization": f"Bearer {access_token}"}
        )
        contacts = contacts_response.json().get("results", [])
        
        # Fetch companies
        companies_response = requests.get(
            "https://api.hubapi.com/crm/v3/objects/companies",
            headers={"Authorization": f"Bearer {access_token}"}
        )
        companies = companies_response.json().get("results", [])
        
        return {
            "contacts": contacts,
            "companies": companies
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

async def create_integration_item_metadata_object(response_json):
    # TODO
    pass