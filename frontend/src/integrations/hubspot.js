import React, { useState } from "react";
import {
  Box,
  Button,
  Typography,
  CircularProgress,
  Alert,
  Paper,
} from "@mui/material";

const HubspotIntegration = ({ onDataLoaded }) => {
  const [isConnected, setIsConnected] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  const [data, setData] = useState(null);

  const handleConnectClick = async () => {
    try {
      setIsLoading(true);
      setError(null);

      const response = await fetch("/integrations/hubspot/authorize", {
        method: "POST",
        headers: {
          "Content-Type": "application/x-www-form-urlencoded",
        },
        body: new URLSearchParams({
          user_id: "test_user",
          org_id: "test_org",
        }),
      });

      console.log("Response status:", response.status);
      const responseData = await response.json();
      console.log("Response data:", responseData);

      if (!response.ok) {
        throw new Error("Failed to get authorization URL");
      }

      const url = responseData;

      // Open the authorization window
      const width = 600;
      const height = 600;
      const left = window.screen.width / 2 - width / 2;
      const top = window.screen.height / 2 - height / 2;

      const newWindow = window.open(
        url,
        "HubSpot Authorization",
        `width=${width},height=${height},left=${left},top=${top}`
      );

      // Start checking if the window is closed
      const checkWindow = setInterval(() => {
        if (newWindow.closed) {
          clearInterval(checkWindow);
          handleWindowClosed();
        }
      }, 1000);
    } catch (err) {
      setError(err.message);
      setIsLoading(false);
    }
  };

  const handleWindowClosed = async () => {
    try {
      // Get credentials from Redis
      const response = await fetch("/integrations/hubspot/credentials", {
        method: "POST",
        headers: {
          "Content-Type": "application/x-www-form-urlencoded",
        },
        body: new URLSearchParams({
          user_id: "test_user",
          org_id: "test_org",
        }),
      });

      if (!response.ok) {
        throw new Error("Failed to get credentials");
      }

      const credentials = await response.json();

      if (credentials && credentials.access_token) {
        setIsConnected(true);
        await loadData(credentials);
      } else {
        throw new Error("No valid credentials found");
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setIsLoading(false);
    }
  };

  const loadData = async (credentials) => {
    try {
      const response = await fetch("/integrations/hubspot/load", {
        method: "POST",
        headers: {
          "Content-Type": "application/x-www-form-urlencoded",
        },
        body: new URLSearchParams({
          credentials: JSON.stringify(credentials),
        }),
      });

      if (!response.ok) {
        throw new Error("Failed to load data");
      }

      const data = await response.json();
      setData(data);
      if (onDataLoaded) {
        onDataLoaded(data);
      }
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <Box sx={{ p: 2 }}>
      {error && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {error}
        </Alert>
      )}

      {!isConnected ? (
        <Button
          variant="contained"
          color="primary"
          onClick={handleConnectClick}
          disabled={isLoading}
          startIcon={isLoading ? <CircularProgress size={20} /> : null}
        >
          {isLoading ? "Connecting..." : "Connect to HubSpot"}
        </Button>
      ) : (
        <Typography variant="body1" color="success.main">
          Connected to HubSpot
        </Typography>
      )}

      {data && (
        <Box sx={{ mt: 3 }}>
          <Typography variant="h6" gutterBottom>
            Contacts
          </Typography>
          {data.contacts && data.contacts.length > 0 ? (
            <Box sx={{ display: "flex", flexWrap: "wrap", gap: 2 }}>
              {data.contacts.map((contact, index) => (
                <Paper key={index} sx={{ p: 2, minWidth: 200 }}>
                  <Typography variant="subtitle1">
                    {`${contact.properties.firstname || ""} ${
                      contact.properties.lastname || ""
                    }`}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    {contact.properties.email}
                  </Typography>
                  {contact.properties.company && (
                    <Typography variant="body2" color="text.secondary">
                      {contact.properties.company}
                    </Typography>
                  )}
                </Paper>
              ))}
            </Box>
          ) : (
            <Typography variant="body2" color="text.secondary">
              No contacts found
            </Typography>
          )}

          <Typography variant="h6" sx={{ mt: 3 }} gutterBottom>
            Companies
          </Typography>
          {data.companies && data.companies.length > 0 ? (
            <Box sx={{ display: "flex", flexWrap: "wrap", gap: 2 }}>
              {data.companies.map((company, index) => (
                <Paper key={index} sx={{ p: 2, minWidth: 200 }}>
                  <Typography variant="subtitle1">
                    {company.properties.name}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    {company.properties.domain}
                  </Typography>
                  {company.properties.city && company.properties.state && (
                    <Typography variant="body2" color="text.secondary">
                      {`${company.properties.city}, ${company.properties.state}`}
                    </Typography>
                  )}
                </Paper>
              ))}
            </Box>
          ) : (
            <Typography variant="body2" color="text.secondary">
              No companies found
            </Typography>
          )}
        </Box>
      )}
    </Box>
  );
};

export default HubspotIntegration;
