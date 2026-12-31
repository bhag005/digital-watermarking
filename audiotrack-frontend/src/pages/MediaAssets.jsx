import { useEffect, useState } from "react";

import {
  Alert,
  Box,
  Button,
  Card,
  Chip,
  CircularProgress,
  IconButton,
  LinearProgress,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Typography,
} from "@mui/material";

import CloudUploadRoundedIcon from "@mui/icons-material/CloudUploadRounded";
import RefreshRoundedIcon from "@mui/icons-material/RefreshRounded";
import AudioFileRoundedIcon from "@mui/icons-material/AudioFileRounded";
import ImageRoundedIcon from "@mui/icons-material/ImageRounded";
import InsertDriveFileRoundedIcon from "@mui/icons-material/InsertDriveFileRounded";

import api from "../services/api";

export default function MediaAssets() {
  const [assets, setAssets] = useState([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const fetchAssets = async () => {
    try {
      setLoading(true);
      setError("");

      const response = await api.get("/api/assets");

      const sortedAssets = [...response.data].sort(
        (a, b) => (b.id || 0) - (a.id || 0),
      );

      setAssets(sortedAssets);
    } catch (err) {
      console.error("Asset loading error:", err);
      setError("Unable to load media assets.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAssets();
  }, []);

  const handleUpload = async (event) => {
    const file = event.target.files?.[0];

    if (!file) return;

    const allowedExtensions = [
      "mp3",
      "wav",
      "m4a",
      "aac",
      "flac",
      "ogg",
      "wma",
      "aiff",
      "aif",
      "png",
      "jpg",
      "jpeg",
      "webp",
      "bmp",
      "tif",
      "tiff",
      "gif",
      "mp4",
      "mkv",
      "mov",
      "webm",
      "avi",
    ];
    const extension = file.name.split(".").pop().toLowerCase();

    if (!allowedExtensions.includes(extension)) {
      setError("Unsupported file format. Please upload a supported image, audio or video file.");
      event.target.value = "";
      return;
    }

    const isVideo = ["mp4", "mkv", "mov", "webm", "avi"].includes(extension);
    const maxBytes = (isVideo ? 4 * 1024 : 500) * 1024 * 1024;

    if (file.size > maxBytes) {
      setError(`File size cannot exceed ${isVideo ? "4 GB" : "500 MB"}.`);
      event.target.value = "";
      return;
    }

    try {
      setUploading(true);
      setError("");
      setSuccess("");

      const formData = new FormData();
      formData.append("file", file);

      await api.post("/api/assets/upload", formData);

      setSuccess(`${file.name} uploaded successfully.`);
      await fetchAssets();
    } catch (err) {
      console.error("Upload error:", err);
      setError(err.response?.data?.message || "Media upload failed.");
    } finally {
      setUploading(false);
      event.target.value = "";
    }
  };

  const getMediaIcon = (mediaType) => {
    const type = mediaType?.toUpperCase();

    if (type === "AUDIO") {
      return <AudioFileRoundedIcon color="primary" />;
    }

    if (type === "IMAGE") {
      return <ImageRoundedIcon color="success" />;
    }

    return <InsertDriveFileRoundedIcon />;
  };

  const getStatusColor = (status) => {
    switch (status?.toUpperCase()) {
      case "UPLOADED":
        return "success";
      case "PROCESSING":
        return "warning";
      case "FAILED":
        return "error";
      default:
        return "default";
    }
  };

  const formatDate = (date) => {
    if (!date) return "-";

    const parsedDate = new Date(date);

    return Number.isNaN(parsedDate.getTime())
      ? date
      : parsedDate.toLocaleString();
  };

  const formatFileSize = (size) => {
    if (size == null) return "-";
    if (size < 1024 * 1024) {
      return `${(size / 1024).toFixed(1)} KB`;
    }
    return `${(size / (1024 * 1024)).toFixed(2)} MB`;
  };

  return (
    <Box sx={{ width: "100%" }}>
      {/* Page Header */}
      <Stack
        direction={{ xs: "column", sm: "row" }}
        justifyContent="space-between"
        alignItems={{ xs: "flex-start", sm: "center" }}
        spacing={2}
        mb={3}
      >
        <Box>
          <Typography variant="h4" fontWeight={750} color="#1E3154">
            Media Assets
          </Typography>

          <Typography color="text.secondary" mt={1}>
            Upload and manage your digital media library.
          </Typography>
        </Box>

        <Stack direction="row" spacing={1}>
          <IconButton onClick={fetchAssets} disabled={loading}>
            <RefreshRoundedIcon />
          </IconButton>

          <Button
            component="label"
            variant="contained"
            startIcon={<CloudUploadRoundedIcon />}
            disabled={uploading}
            sx={{
              textTransform: "none",
              borderRadius: 2,
              px: 2.5,
              py: 1.2,
            }}
          >
            {uploading ? "Uploading..." : "Upload Media"}

            <input
              hidden
              type="file"
              accept=".mp3,.wav,.m4a,.aac,.flac,.ogg,.wma,.aiff,.aif,.png,.jpg,.jpeg,.webp,.bmp,.tif,.tiff,.gif,.mp4,.mkv,.mov,.webm,.avi"
              onChange={handleUpload}
            />
          </Button>
        </Stack>
      </Stack>

      {/* Upload Progress */}
      {uploading && (
        <Card sx={{ p: 2, mb: 2, borderRadius: 2 }}>
          <Typography variant="body2" mb={1}>
            Uploading media file...
          </Typography>
          <LinearProgress />
        </Card>
      )}

      {/* Messages */}
      {error && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError("")}>
          {error}
        </Alert>
      )}

      {success && (
        <Alert severity="success" sx={{ mb: 2 }} onClose={() => setSuccess("")}>
          {success}
        </Alert>
      )}

      {/* Library Summary */}
      <Card
        elevation={0}
        sx={{
          p: 2.5,
          mb: 3,
          border: "1px solid #E8EDF5",
          borderRadius: 3,
        }}
      >
        <Stack direction="row" alignItems="center" spacing={2}>
          <Box
            sx={{
              p: 1.5,
              bgcolor: "#EAF1FF",
              color: "#2563EB",
              borderRadius: 2,
            }}
          >
            <CloudUploadRoundedIcon fontSize="large" />
          </Box>

          <Box>
            <Typography fontWeight={700}>Media Library</Typography>

            <Typography variant="body2" color="text.secondary">
              {assets.length} registered media assets
            </Typography>
          </Box>
        </Stack>
      </Card>

      {/* Assets Table */}
      <Card
        elevation={0}
        sx={{
          border: "1px solid #E8EDF5",
          borderRadius: 3,
          overflow: "hidden",
        }}
      >
        <Box sx={{ p: 2.5 }}>
          <Typography variant="h6" fontWeight={700}>
            Uploaded Media
          </Typography>

          <Typography variant="body2" color="text.secondary">
            Latest uploaded assets appear first.
          </Typography>
        </Box>

        {loading ? (
          <Box display="flex" justifyContent="center" p={5}>
            <CircularProgress />
          </Box>
        ) : (
          <TableContainer sx={{ overflow: "visible" }}>
            <Table
              sx={{
                width: "100%",
                tableLayout: "auto",
              }}
            >
              <TableHead sx={{ bgcolor: "#F5F7FB" }}>
                <TableRow>
                  <TableCell>
                    <b>Asset</b>
                  </TableCell>
                  <TableCell>
                    <b>Asset Code</b>
                  </TableCell>
                  <TableCell>
                    <b>Media Type</b>
                  </TableCell>
                  <TableCell>
                    <b>Format</b>
                  </TableCell>
                  <TableCell>
                    <b>File Size</b>
                  </TableCell>
                  <TableCell>
                    <b>Status</b>
                  </TableCell>
                  <TableCell>
                    <b>Upload Date</b>
                  </TableCell>
                </TableRow>
              </TableHead>

              <TableBody>
                {assets.map((asset) => (
                  <TableRow key={asset.id} hover>
                    <TableCell>
                      <Stack direction="row" alignItems="center" spacing={1.5}>
                        {getMediaIcon(asset.mediaType)}

                        <Box sx={{ minWidth: 0 }}>
                          <Typography
                            variant="body2"
                            fontWeight={600}
                            sx={{
                              overflowWrap: "anywhere",
                            }}
                          >
                            {asset.originalFileName}
                          </Typography>

                          <Typography variant="caption" color="text.secondary">
                            ID: {asset.id}
                          </Typography>
                        </Box>
                      </Stack>
                    </TableCell>

                    <TableCell>
                      <Typography
                        variant="body2"
                        fontWeight={600}
                        color="primary"
                        sx={{ overflowWrap: "anywhere" }}
                      >
                        {asset.assetCode}
                      </Typography>
                    </TableCell>

                    <TableCell>{asset.mediaType || "-"}</TableCell>

                    <TableCell>{asset.fileFormat || "-"}</TableCell>

                    <TableCell>{formatFileSize(asset.fileSize)}</TableCell>

                    <TableCell>
                      <Chip
                        size="small"
                        label={asset.status || "UNKNOWN"}
                        color={getStatusColor(asset.status)}
                      />
                    </TableCell>

                    <TableCell>
                      <Typography variant="body2">
                        {formatDate(asset.uploadDate)}
                      </Typography>
                    </TableCell>
                  </TableRow>
                ))}

                {assets.length === 0 && (
                  <TableRow>
                    <TableCell colSpan={7} align="center">
                      No media assets found. Upload your first file.
                    </TableCell>
                  </TableRow>
                )}
              </TableBody>
            </Table>
          </TableContainer>
        )}
      </Card>
    </Box>
  );
}
