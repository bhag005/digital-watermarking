
import React, { useEffect, useState } from "react";
import {
  Box,
  Typography,
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Chip,
  Button,
  CircularProgress,
  Alert,
  Stack,
  IconButton,
  Tooltip,
} from "@mui/material";

import RefreshIcon from "@mui/icons-material/Refresh";
import VerifiedIcon from "@mui/icons-material/Verified";
import ReportProblemOutlinedIcon from "@mui/icons-material/ReportProblemOutlined";
import api from "../services/api";

export default function DetectionHistory() {
  const [detections, setDetections] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchHistory = async () => {
    try {
      setLoading(true);
      setError("");

      const response = await api.get("/api/detections/history");

      const data = response?.data?.data ?? response?.data;

      setDetections(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(
        err.response?.data?.message ||
        "Unable to load detection history."
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchHistory();
  }, []);

  const verifiedCount = detections.filter(
    (item) => item.detected === true
  ).length;

  const failedCount = detections.length - verifiedCount;

  const formatDate = (date) => {
    if (!date) return "—";

    return new Date(date).toLocaleString("en-IN");
  };

  return (
    <Box sx={{ width: "100%" }}>
      <Stack
        direction="row"
        justifyContent="space-between"
        alignItems="center"
        mb={3}
      >
        <Box>
          <Typography variant="h5" fontWeight={700}>
            Detection History
          </Typography>

          <Typography color="text.secondary" mt={0.5}>
            Monitor and review all watermark detection activities.
          </Typography>
        </Box>

        <Tooltip title="Refresh history">
          <IconButton onClick={fetchHistory} color="primary">
            <RefreshIcon />
          </IconButton>
        </Tooltip>
      </Stack>

      <Stack direction={{ xs: "column", sm: "row" }} spacing={2} mb={3}>
        <Paper sx={{ p: 2.5, flex: 1, borderRadius: 2 }}>
          <Typography color="text.secondary" variant="body2">
            Total Detections
          </Typography>
          <Typography variant="h4" fontWeight={700}>
            {detections.length}
          </Typography>
        </Paper>

        <Paper sx={{ p: 2.5, flex: 1, borderRadius: 2 }}>
          <Typography color="text.secondary" variant="body2">
            Verified
          </Typography>
          <Typography variant="h4" fontWeight={700} color="success.main">
            {verifiedCount}
          </Typography>
        </Paper>

        <Paper sx={{ p: 2.5, flex: 1, borderRadius: 2 }}>
          <Typography color="text.secondary" variant="body2">
            Not Verified
          </Typography>
          <Typography variant="h4" fontWeight={700} color="error.main">
            {failedCount}
          </Typography>
        </Paper>
      </Stack>

      {error && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {error}
        </Alert>
      )}

      <Paper sx={{ borderRadius: 2, overflow: "hidden" }}>
        <Box sx={{ p: 2.5 }}>
          <Typography variant="h6" fontWeight={600}>
            Detection Records
          </Typography>
        </Box>

        {loading ? (
          <Box sx={{ display: "flex", justifyContent: "center", p: 5 }}>
            <CircularProgress />
          </Box>
        ) : (
          <TableContainer sx={{ overflowX: "auto" }}>
            <Table>
              <TableHead>
                <TableRow sx={{ backgroundColor: "action.hover" }}>
                  <TableCell><b>ID</b></TableCell>
                  <TableCell><b>Media File</b></TableCell>
                  <TableCell><b>Extracted Payload</b></TableCell>
                  <TableCell><b>Delivery ID</b></TableCell>
                  <TableCell><b>Status</b></TableCell>
                  <TableCell><b>Message</b></TableCell>
                  <TableCell><b>Detected At</b></TableCell>
                </TableRow>
              </TableHead>

              <TableBody>
                {detections.map((item) => (
                  <TableRow key={item.id} hover>
                    <TableCell>{item.id ?? "—"}</TableCell>

                    <TableCell>
                      {item.uploadedFileName ?? "—"}
                    </TableCell>

                    <TableCell>
                      {item.extractedPayload ?? "—"}
                    </TableCell>

                    <TableCell>
                      {item.deliveryId ?? "—"}
                    </TableCell>

                    <TableCell>
                      <Chip
                        size="small"
                        icon={
                          item.detected
                            ? <VerifiedIcon />
                            : <ReportProblemOutlinedIcon />
                        }
                        label={item.detected ? "Verified" : "Not Verified"}
                        color={item.detected ? "success" : "error"}
                        variant="outlined"
                      />
                    </TableCell>

                    <TableCell>
                      {item.detectionMessage ?? "—"}
                    </TableCell>

                    <TableCell>
                      {formatDate(item.detectedAt)}
                    </TableCell>
                  </TableRow>
                ))}

                {detections.length === 0 && (
                  <TableRow>
                    <TableCell colSpan={7} align="center" sx={{ py: 5 }}>
                      No detection records found.
                    </TableCell>
                  </TableRow>
                )}
              </TableBody>
            </Table>
          </TableContainer>
        )}
      </Paper>
    </Box>
  );
}
