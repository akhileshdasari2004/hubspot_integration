# Integrations Technical Assessment

A full-stack application demonstrating integrations with various third-party services including HubSpot, Airtable, Notion, and Slack.

## Project Structure

```
integrations_technical_assessment/
├── backend/                 # Python Flask backend
│   ├── integrations/       # Integration modules
│   │   ├── airtable.py
│   │   ├── hubspot.py
│   │   ├── notion.py
│   │   └── integration_item.py
│   ├── main.py            # Flask application entry point
│   ├── redis_client.py    # Redis client for caching
│   └── requirements.txt   # Python dependencies
└── frontend/              # React frontend
    ├── src/
    │   ├── components/    # React components
    │   ├── integrations/  # Integration-specific components
    │   └── utils/         # Utility functions
    ├── package.json       # Node.js dependencies
    └── tailwind.config.js # Tailwind CSS configuration
```

## Features

- **HubSpot Integration**: Contact management and CRM operations
- **Airtable Integration**: Database operations and record management
- **Notion Integration**: Page and database operations
- **Slack Integration**: Message sending and channel management
- **Modern UI**: Built with React and Tailwind CSS
- **Caching**: Redis-based caching for improved performance
- **Real-time Updates**: WebSocket support for live data updates

## Backend Setup

1. Navigate to the backend directory:
   ```bash
   cd backend
   ```

2. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Start the Flask server:
   ```bash
   python main.py
   ```

The backend will run on `http://localhost:5000`

## Frontend Setup

1. Navigate to the frontend directory:
   ```bash
   cd frontend
   ```

2. Install Node.js dependencies:
   ```bash
   npm install
   ```

3. Start the development server:
   ```bash
   npm start
   ```

The frontend will run on `http://localhost:3000`

## Environment Variables

Create a `.env` file in the backend directory with the following variables:

```env
HUBSPOT_API_KEY=your_hubspot_api_key
AIRTABLE_API_KEY=your_airtable_api_key
NOTION_API_KEY=your_notion_api_key
SLACK_BOT_TOKEN=your_slack_bot_token
REDIS_URL=redis://localhost:6379
```

## API Endpoints

### HubSpot Integration
- `GET /api/hubspot/contacts` - Get all contacts
- `POST /api/hubspot/contacts` - Create a new contact
- `PUT /api/hubspot/contacts/:id` - Update a contact
- `DELETE /api/hubspot/contacts/:id` - Delete a contact

### Airtable Integration
- `GET /api/airtable/records` - Get all records
- `POST /api/airtable/records` - Create a new record
- `PUT /api/airtable/records/:id` - Update a record
- `DELETE /api/airtable/records/:id` - Delete a record

### Notion Integration
- `GET /api/notion/pages` - Get all pages
- `POST /api/notion/pages` - Create a new page
- `PUT /api/notion/pages/:id` - Update a page
- `DELETE /api/notion/pages/:id` - Delete a page

### Slack Integration
- `POST /api/slack/messages` - Send a message to a channel
- `GET /api/slack/channels` - Get all channels

## Technologies Used

### Backend
- **Python Flask**: Web framework
- **Redis**: Caching and session management
- **Requests**: HTTP client for API calls
- **Python-dotenv**: Environment variable management

### Frontend
- **React**: UI framework
- **Tailwind CSS**: Styling framework
- **Axios**: HTTP client
- **React Router**: Client-side routing

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is licensed under the MIT License. 