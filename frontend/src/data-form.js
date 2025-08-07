import React, { useState } from "react";
import {
  Box,
  Button,
  Typography,
  CircularProgress,
  Alert,
} from "@mui/material";
import axios from "axios";
import { BentoGrid, BentoGridItem } from "./components/ui/bento-grid";
import { IconUser, IconBuilding } from "@tabler/icons-react";

const endpointMapping = {
  Notion: "notion",
  Airtable: "airtable",
  HubSpot: "hubspot",
};

const Skeleton = () => (
  <div className="flex flex-1 w-full h-full min-h-[6rem] rounded-xl bg-gradient-to-br from-neutral-200 dark:from-neutral-900 dark:to-neutral-800 to-neutral-100"></div>
);

const DataDisplay = ({ data }) => {
  const formatMetadata = (metadata) => {
    if (!metadata || typeof metadata !== "object") return null;
    return Object.entries(metadata)
      .filter(([_, value]) => value !== null && value !== undefined)
      .map(([key, value]) => (
        <div key={key} className="text-xs">
          {key.charAt(0).toUpperCase() + key.slice(1)}: {value || "N/A"}
        </div>
      ));
  };

  if (!data) return null;

  const bentoItems = Object.entries(data).flatMap(([type, items]) => {
    if (!Array.isArray(items)) return [];

    return items.map((item) => ({
      title: item.name || "Unnamed Item",
      description: formatMetadata(item.metadata),
      header: <Skeleton />,
      icon:
        type === "contacts" ? (
          <IconUser className="h-4 w-4 text-neutral-500" />
        ) : (
          <IconBuilding className="h-4 w-4 text-neutral-500" />
        ),
      url: item.url,
    }));
  });

  return (
    <Box sx={{ mt: 2 }}>
      <BentoGrid>
        {bentoItems.map((item, i) => (
          <BentoGridItem
            key={i}
            title={item.title}
            description={item.description}
            header={item.header}
            icon={item.icon}
            className={i === 3 || i === 6 ? "md:col-span-2" : ""}
          />
        ))}
      </BentoGrid>
    </Box>
  );
};

export const DataForm = ({ integrationType, credentials }) => {
  const [loadedData, setLoadedData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const endpoint = endpointMapping[integrationType];

  const handleLoad = async () => {
    try {
      setLoading(true);
      setError(null);
      const formData = new FormData();
      formData.append("credentials", JSON.stringify(credentials));
      const response = await axios.post(
        `http://localhost:8000/integrations/${endpoint}/load`,
        formData
      );
      const data = response.data;
      setLoadedData(data);
    } catch (e) {
      setError(e?.response?.data?.detail || "Error loading data");
    } finally {
      setLoading(false);
    }
  };

  return (
    <Box
      display="flex"
      justifyContent="center"
      alignItems="center"
      flexDirection="column"
      width="100%"
    >
      <Box display="flex" flexDirection="column" width="100%">
        <Box display="flex" gap={2} mb={2}>
          <Button
            onClick={handleLoad}
            variant="contained"
            color="primary"
            disabled={loading}
            startIcon={
              loading ? <CircularProgress size={20} color="inherit" /> : null
            }
          >
            {loading ? "Loading..." : "Load Data"}
          </Button>
          <Button
            onClick={() => {
              setLoadedData(null);
              setError(null);
            }}
            variant="outlined"
            color="secondary"
          >
            Clear Data
          </Button>
        </Box>

        {error && (
          <Alert severity="error" sx={{ mb: 2 }}>
            {error}
          </Alert>
        )}

        <DataDisplay data={loadedData} />
      </Box>
    </Box>
  );
};
