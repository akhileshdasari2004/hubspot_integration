import React, { useState } from "react";
import {
  Box,
  Autocomplete,
  TextField,
  Card,
  CardContent,
  Typography,
  Button,
  CircularProgress,
} from "@mui/material";
import { AirtableIntegration } from "./integrations/airtable";
import { NotionIntegration } from "./integrations/notion";
import HubspotIntegration from "./integrations/hubspot";
import { DataForm } from "./data-form";

const integrations = [
  { label: "HubSpot", value: "hubspot", component: HubspotIntegration },
  { label: "Notion", value: "notion", component: NotionIntegration },
  { label: "Airtable", value: "airtable", component: AirtableIntegration },
];

const IntegrationForm = () => {
  const [selectedIntegration, setSelectedIntegration] = useState(null);
  const [integrationParams, setIntegrationParams] = useState({});
  const [loading, setLoading] = useState(false);
  const [data, setData] = useState(null);

  const handleIntegrationChange = (event, newValue) => {
    setSelectedIntegration(newValue);
    setIntegrationParams({});
    setData(null);
  };

  const handleLoadData = async () => {
    if (!integrationParams?.credentials) return;

    setLoading(true);
    try {
      const response = await fetch(
        `/integrations/${integrationParams.type}/load`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            credentials: integrationParams.credentials,
          }),
        }
      );
      const data = await response.json();
      setData(data);
    } catch (error) {
      console.error("Error loading data:", error);
    } finally {
      setLoading(false);
    }
  };

  const IntegrationComponent = selectedIntegration?.component;

  return (
    <Box sx={{ width: "100%" }}>
      <Typography variant="h6" gutterBottom>
        Select Integration
      </Typography>
      <Autocomplete
        options={integrations}
        getOptionLabel={(option) => option.label}
        value={selectedIntegration}
        onChange={handleIntegrationChange}
        renderInput={(params) => (
          <TextField
            {...params}
            label="Integration Type"
            variant="outlined"
            fullWidth
          />
        )}
        sx={{ mb: 3 }}
      />
      {IntegrationComponent && (
        <Card>
          <CardContent>
            <IntegrationComponent
              onConnect={(params) => {
                setIntegrationParams(params);
                handleLoadData();
              }}
            />
          </CardContent>
        </Card>
      )}
      {loading && (
        <Box display="flex" justifyContent="center" mt={2}>
          <CircularProgress />
        </Box>
      )}
      {data && (
        <Card sx={{ mt: 3 }}>
          <CardContent>
            <DataForm data={data} />
          </CardContent>
        </Card>
      )}
    </Box>
  );
};

export default IntegrationForm;
