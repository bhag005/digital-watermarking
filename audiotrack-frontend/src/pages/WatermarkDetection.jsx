
import { useEffect, useState } from "react";
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  CircularProgress,
  Divider,
  FormControl,
  InputLabel,
  MenuItem,
  Select,
  Stack,
  Typography,
} from "@mui/material";

import SecurityRoundedIcon from "@mui/icons-material/SecurityRounded";
import UploadFileRoundedIcon from "@mui/icons-material/UploadFileRounded";
import PlayCircleRoundedIcon from "@mui/icons-material/PlayCircleRounded";
import VerifiedRoundedIcon from "@mui/icons-material/VerifiedRounded";
import AudioFileRoundedIcon from "@mui/icons-material/AudioFileRounded";
import ImageRoundedIcon from "@mui/icons-material/ImageRounded";
import CloudUploadRoundedIcon from "@mui/icons-material/CloudUploadRounded";
import LockRoundedIcon from "@mui/icons-material/LockRounded";
import api from "../services/api";

const IMAGE_EXTENSIONS = [
  "png", "jpg", "jpeg", "webp", "bmp", "tif", "tiff", "gif"
];

const AUDIO_EXTENSIONS = [
  "mp3",
  "wav",
  "m4a",
  "aac",
  "flac",
  "ogg",
  "wma",
  "aiff",
  "aif",
];

const VIDEO_EXTENSIONS = ["mp4", "mkv", "mov", "webm", "avi"];

const SUPPORTED_EXTENSIONS = [
  ...IMAGE_EXTENSIONS,
  ...AUDIO_EXTENSIONS,
  ...VIDEO_EXTENSIONS,
];

export default function WatermarkDetection() {
  const [assets, setAssets] = useState([]);
  const [partners, setPartners] = useState([]);
  const [assetId, setAssetId] = useState("");
  const [partnerId, setPartnerId] = useState("");
  const [delivery, setDelivery] = useState(null);
  const [watermark, setWatermark] = useState(null);
  const [processResult, setProcessResult] = useState(null);
  const [detectionResult, setDetectionResult] = useState(null);
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [detecting, setDetecting] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const getData = (response) => response?.data?.data ?? response?.data;

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      setLoading(true);

      const [assetResponse, partnerResponse] = await Promise.all([
        api.get("/api/assets"),
        api.get("/api/partners"),
      ]);

      setAssets(
        Array.isArray(getData(assetResponse))
          ? getData(assetResponse)
          : []
      );

      setPartners(
        Array.isArray(getData(partnerResponse))
          ? getData(partnerResponse)
          : []
      );
    } catch (err) {
      setError(
        "Unable to load assets and partners. Check the backend connection."
      );
    } finally {
      setLoading(false);
    }
  };

  const createDelivery = async () => {
    if (!assetId || !partnerId) {
      setError("Please select both a media asset and a partner.");
      return;
    }

    try {
      setLoading(true);
      setError("");
      setMessage("");
      setDelivery(null);
      setWatermark(null);
      setProcessResult(null);
      setDetectionResult(null);

      const response = await api.post(
        `/api/deliveries?assetId=${assetId}&partnerId=${partnerId}`
      );

      setDelivery(getData(response));
      setMessage("Delivery created successfully.");
    } catch (err) {
      setError(
        err.response?.data?.message || "Failed to create delivery."
      );
    } finally {
      setLoading(false);
    }
  };

  const generateWatermark = async () => {
    if (!delivery?.id) {
      setError("Create a delivery first.");
      return;
    }

    try {
      setLoading(true);
      setError("");

      const response = await api.post(
        `/api/watermarks/generate/${delivery.id}`
      );

      setWatermark(getData(response));
      setMessage("Watermark generated successfully.");
    } catch (err) {
      setError(
        err.response?.data?.message || "Watermark generation failed."
      );
    } finally {
      setLoading(false);
    }
  };

  const processWatermark = async () => {
    if (!delivery?.id) {
      setError("Create a delivery first.");
      return;
    }

    try {
      setLoading(true);
      setError("");

      const response = await api.post(
        `/api/watermarks/process/${delivery.id}`
      );

      const result = getData(response);

      setProcessResult(result);

      // Update delivery status in the UI
      setDelivery((prev) => ({
        ...prev,
        status: "WATERMARKED",
      }));

      setMessage("Watermark processed successfully.");
    } catch (err) {
      setError(
        err.response?.data?.message || "Watermark processing failed."
      );
    } finally {
      setLoading(false);
    }
  };

  const detectWatermark = async () => {
    if (!file) {
      setError("Please select a suspected media file.");
      return;
    }

    const extension = file.name
      .split(".")
      .pop()
      .toLowerCase();

    const isImage = IMAGE_EXTENSIONS.includes(extension);
    const isVideo = VIDEO_EXTENSIONS.includes(extension);

    if (!SUPPORTED_EXTENSIONS.includes(extension)) {
      setError("Please select a supported audio, image or video file.");
      return;
    }

    try {
      setDetecting(true);
      setError("");
      setMessage("");
      setDetectionResult(null);

      const formData = new FormData();
      formData.append("file", file);

      const endpoint = isImage
        ? "/api/watermarks/detect/image"
        : isVideo
          ? "/api/watermarks/detect/video"
          : "/api/watermarks/detect/audio";

      const response = await api.post(endpoint, formData);

      setDetectionResult(getData(response));
      setMessage("Detection request completed.");
    } catch (err) {
      setError(
        err.response?.data?.message ||
        err.response?.data?.error ||
        "Watermark detection failed."
      );
    } finally {
      setDetecting(false);
    }
  };

  const panelStyle = {
    border: "1px solid #E7ECF4",
    borderRadius: 4,
    boxShadow: "0 8px 28px rgba(25, 45, 85, 0.045)",
    height: "100%",
    backgroundColor: "#FFFFFF",
  };

  const sectionTitleStyle = {
    color: "#172B4D",
    fontWeight: 750,
    letterSpacing: "-0.35px",
  };

  const buttonStyle = {
    textTransform: "none",
    fontWeight: 700,
    borderRadius: 2.5,
    px: 2.5,
    py: 1.15,
    boxShadow: "none",
    "&:hover": { boxShadow: "0 5px 14px rgba(31, 78, 160, 0.16)" },
  };

  const stepBadge = (number) => (
    <Box
      sx={{
        width: 38,
        height: 38,
        borderRadius: 2.5,
        display: "grid",
        placeItems: "center",
        flexShrink: 0,
        color: "#2457C5",
        background: "#EAF1FF",
        fontWeight: 800,
        fontSize: 15,
      }}
    >
      {number}
    </Box>
  );

  return (
    <Box
      sx={{
        minHeight: "100%",
        p: { xs: 1, sm: 2.5, md: 3 },
        backgroundColor: "#F6F8FC",
      }}
    >
      {/* Page heading */}
      <Box
        sx={{
          mb: 3,
          p: { xs: 2.5, sm: 3.5 },
          borderRadius: 4,
          color: "#FFFFFF",
          background:
            "linear-gradient(120deg, #142B52 0%, #1D4788 58%, #2866B8 100%)",
          position: "relative",
          overflow: "hidden",
        }}
      >
        <Box
          sx={{
            position: "absolute",
            width: 230,
            height: 230,
            borderRadius: "50%",
            border: "1px solid rgba(255,255,255,0.10)",
            right: -55,
            top: -105,
          }}
        />
        <Box
          sx={{
            position: "absolute",
            width: 170,
            height: 170,
            borderRadius: "50%",
            border: "1px solid rgba(255,255,255,0.10)",
            right: 45,
            bottom: -125,
          }}
        />
        <Stack
          direction={{ xs: "column", sm: "row" }}
          justifyContent="space-between"
          alignItems={{ xs: "flex-start", sm: "center" }}
          spacing={2}
          sx={{ position: "relative" }}
        >
          <Box>
            <Stack direction="row" alignItems="center" spacing={1.2} mb={1}>
              <SecurityRoundedIcon sx={{ fontSize: 29 }} />
              <Typography
                variant="overline"
                sx={{ letterSpacing: 1.5, color: "#C9DAF8", fontWeight: 700 }}
              >
                MEDIA SECURITY CENTER
              </Typography>
            </Stack>
            <Typography
              variant="h4"
              sx={{
                fontWeight: 800,
                letterSpacing: "-0.8px",
                fontSize: { xs: 25, sm: 32 },
              }}
            >
              Watermark & Detection
            </Typography>
            <Typography
              sx={{
                mt: 1,
                maxWidth: 620,
                color: "#D9E6FA",
                fontSize: { xs: 13, sm: 14 },
                lineHeight: 1.7,
              }}
            >
              Protect media shared with partners and verify whether returned
              audio or image files contain a registered watermark. Discrete Cosine Transform (DCT).
            </Typography>
          </Box>

          <Chip
            icon={<LockRoundedIcon />}
            label="Audio & Image Protection"
            sx={{
              color: "#FFFFFF",
              fontWeight: 700,
              backgroundColor: "rgba(255,255,255,0.13)",
              border: "1px solid rgba(255,255,255,0.24)",
              "& .MuiChip-icon": { color: "#FFFFFF" },
            }}
          />
        </Stack>
      </Box>

      {/* Status messages */}
      {error && (
        <Alert
          severity="error"
          sx={{ mb: 2.5, borderRadius: 2.5 }}
          onClose={() => setError("")}
        >
          {error}
        </Alert>
      )}

      {message && (
        <Alert
          severity="success"
          sx={{ mb: 2.5, borderRadius: 2.5 }}
          onClose={() => setMessage("")}
        >
          {message}
        </Alert>
      )}

      {/* Workflow guide */}
      <Box
        sx={{
          display: "grid",
          gridTemplateColumns: { xs: "1fr 1fr", md: "repeat(4, 1fr)" },
          gap: 1.5,
          mb: 3,
        }}
      >
        {[
          ["01", "Select media", "Choose an asset"],
          ["02", "Create delivery", "Assign a partner"],
          ["03", "Apply watermark", "Generate and process"],
          ["04", "Detect watermark", "Verify returned media"],
        ].map(([number, title, description]) => (
          <Box
            key={number}
            sx={{
              p: 1.7,
              borderRadius: 3,
              backgroundColor: "#FFFFFF",
              border: "1px solid #E7ECF4",
              display: "flex",
              alignItems: "center",
              gap: 1.3,
            }}
          >
            <Typography
              sx={{
                color: "#2C63C7",
                fontWeight: 800,
                fontSize: 13,
                backgroundColor: "#EDF3FF",
                borderRadius: 2,
                px: 1,
                py: 0.8,
              }}
            >
              {number}
            </Typography>
            <Box sx={{ minWidth: 0 }}>
              <Typography
                sx={{ color: "#203451", fontSize: 12.5, fontWeight: 750 }}
              >
                {title}
              </Typography>
              <Typography
                sx={{ color: "#8793A6", fontSize: 11, mt: 0.2 }}
              >
                {description}
              </Typography>
            </Box>
          </Box>
        ))}
      </Box>

      {/* Create delivery */}
      <Card sx={panelStyle}>
        <CardContent sx={{ p: { xs: 2.2, sm: 3.2, md: 3.5 } }}>
          <Stack direction="row" alignItems="center" spacing={1.5} mb={1}>
            {stepBadge("1")}
            <Box>
              <Typography variant="h6" sx={sectionTitleStyle}>
                Create Partner Delivery
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Select the original media and the partner receiving the
                protected copy.
              </Typography>
            </Box>
          </Stack>

          <Divider sx={{ my: 2.5, borderColor: "#EEF1F6" }} />

          {loading && !assets.length && !partners.length ? (
            <Stack alignItems="center" spacing={1.5} py={4}>
              <CircularProgress size={30} />
              <Typography color="text.secondary" variant="body2">
                Loading assets and partners...
              </Typography>
            </Stack>
          ) : (
            <Stack spacing={2.2}>
              <Box
                sx={{
                  display: "grid",
                  gridTemplateColumns: { xs: "1fr", md: "1fr 1fr" },
                  gap: 2,
                }}
              >
                <FormControl fullWidth>
                  <InputLabel>Media Asset</InputLabel>
                  <Select
                    value={assetId}
                    label="Media Asset"
                    onChange={(e) => setAssetId(e.target.value)}
                    sx={{
                      borderRadius: 2.5,
                      backgroundColor: "#FBFCFE",
                    }}
                  >
                    {assets.map((asset) => (
                      <MenuItem key={asset.id} value={asset.id}>
                        {asset.originalFileName} ({asset.assetCode})
                      </MenuItem>
                    ))}
                  </Select>
                </FormControl>

                <FormControl fullWidth>
                  <InputLabel>Partner</InputLabel>
                  <Select
                    value={partnerId}
                    label="Partner"
                    onChange={(e) => setPartnerId(e.target.value)}
                    sx={{
                      borderRadius: 2.5,
                      backgroundColor: "#FBFCFE",
                    }}
                  >
                    {partners.map((partner) => (
                      <MenuItem key={partner.id} value={partner.id}>
                        {partner.partnerName} ({partner.partnerCode})
                      </MenuItem>
                    ))}
                  </Select>
                </FormControl>
              </Box>

              <Box>
                <Button
                  variant="contained"
                  onClick={createDelivery}
                  disabled={loading || !assetId || !partnerId}
                  sx={buttonStyle}
                  startIcon={
                    loading ? (
                      <CircularProgress size={17} color="inherit" />
                    ) : (
                      <VerifiedRoundedIcon />
                    )
                  }
                >
                  {loading ? "Please wait..." : "Create Delivery"}
                </Button>
              </Box>
            </Stack>
          )}
        </CardContent>
      </Card>

      {/* Delivery and watermark actions */}
      {delivery && (
        <Card sx={{ ...panelStyle, mt: 3 }}>
          <CardContent sx={{ p: { xs: 2.2, sm: 3.2, md: 3.5 } }}>
            <Stack direction="row" alignItems="center" spacing={1.5}>
              {stepBadge("2")}
              <Box>
                <Typography variant="h6" sx={sectionTitleStyle}>
                  Delivery Created
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  Your partner delivery is ready for watermark protection.
                </Typography>
              </Box>
            </Stack>

            <Box
              sx={{
                mt: 2.5,
                p: 2,
                borderRadius: 2.5,
                backgroundColor: "#F7F9FD",
                border: "1px solid #E9EEF6",
              }}
            >
              <Typography
                variant="caption"
                sx={{
                  color: "#8290A5",
                  fontWeight: 700,
                  letterSpacing: 0.7,
                  textTransform: "uppercase",
                }}
              >
                Delivery information
              </Typography>
              <Stack
                direction="row"
                spacing={1}
                mt={1.2}
                flexWrap="wrap"
                useFlexGap
              >
                <Chip
                  label={`Delivery ID: ${delivery.id}`}
                  sx={{ fontWeight: 650, backgroundColor: "#FFFFFF" }}
                />
                {delivery.deliveryCode && (
                  <Chip
                    label={delivery.deliveryCode}
                    color="primary"
                    variant="outlined"
                    sx={{ fontWeight: 650 }}
                  />
                )}
                {delivery.status && (
                  <Chip
                    label={delivery.status}
                    color={delivery.status === "WATERMARKED" ? "success" : "default"}
                    sx={{ fontWeight: 700 }}
                  />
                )}
              </Stack>
            </Box>

            <Divider sx={{ my: 3, borderColor: "#EEF1F6" }} />

            <Stack direction="row" alignItems="center" spacing={1.5} mb={1}>
              {stepBadge("3")}
              <Box>
                <Typography variant="h6" sx={sectionTitleStyle}>
                  Generate & Process Watermark
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  Generate the watermark, then process it for this delivery.
                </Typography>
              </Box>
            </Stack>

            <Stack
              direction={{ xs: "column", sm: "row" }}
              spacing={1.5}
              mt={2.5}
            >
              <Button
                variant="contained"
                onClick={generateWatermark}
                disabled={loading}
                startIcon={<SecurityRoundedIcon />}
                sx={buttonStyle}
              >
                Generate Watermark
              </Button>

              <Button
                variant="outlined"
                onClick={processWatermark}
                disabled={loading || !watermark}
                startIcon={<PlayCircleRoundedIcon />}
                sx={{
                  ...buttonStyle,
                  borderWidth: 1.5,
                  "&:hover": { borderWidth: 1.5 },
                }}
              >
                Process Watermark
              </Button>
            </Stack>

            {watermark && (
              <Alert severity="success" sx={{ mt: 3, borderRadius: 2.5 }}>
                <Typography fontWeight={700}>
                  Watermark generated successfully
                </Typography>
                <Box
                  component="pre"
                  sx={{
                    whiteSpace: "pre-wrap",
                    overflowWrap: "anywhere",
                    fontSize: 12,
                    lineHeight: 1.6,
                    mt: 1,
                    mb: 0,
                    p: 1.5,
                    borderRadius: 2,
                    backgroundColor: "rgba(255,255,255,0.65)",
                  }}
                >
                  {JSON.stringify(watermark, null, 2)}
                </Box>
              </Alert>
            )}

            {processResult && (
              <Alert severity="success" sx={{ mt: 2, borderRadius: 2.5 }}>
                <Typography fontWeight={700}>
                  Watermark processing completed
                </Typography>
                <Box
                  component="pre"
                  sx={{
                    whiteSpace: "pre-wrap",
                    overflowWrap: "anywhere",
                    fontSize: 12,
                    lineHeight: 1.6,
                    mt: 1,
                    mb: 0,
                    p: 1.5,
                    borderRadius: 2,
                    backgroundColor: "rgba(255,255,255,0.65)",
                  }}
                >
                  {JSON.stringify(processResult, null, 2)}
                </Box>
              </Alert>
            )}
          </CardContent>
        </Card>
      )}

      {/* Detect suspected media */}
      <Card sx={{ ...panelStyle, mt: 3 }}>
        <CardContent sx={{ p: { xs: 2.2, sm: 3.2, md: 3.5 } }}>
          <Stack direction="row" alignItems="center" spacing={1.5} mb={1}>
            {stepBadge("4")}
            <Box>
              <Typography variant="h6" sx={sectionTitleStyle}>
                Detect Suspected Media
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Upload a returned or suspected audio/image/video file to check for a
                registered watermark.
              </Typography>
            </Box>
          </Stack>

          <Divider sx={{ my: 2.5, borderColor: "#EEF1F6" }} />

          <Box
            sx={{
              p: { xs: 2, sm: 3 },
              border: "1.5px dashed #B9C9E3",
              borderRadius: 3,
              backgroundColor: "#F8FAFE",
              textAlign: "center",
            }}
          >
            <Box
              sx={{
                width: 54,
                height: 54,
                mx: "auto",
                mb: 1.5,
                display: "grid",
                placeItems: "center",
                borderRadius: 3,
                backgroundColor: "#EAF1FF",
                color: "#2C63C7",
              }}
            >
              <CloudUploadRoundedIcon sx={{ fontSize: 29 }} />
            </Box>

            <Typography fontWeight={750} color="#203451">
              Upload media for watermark detection
            </Typography>
            <Typography
              variant="body2"
              color="text.secondary"
              sx={{ mt: 0.6, mb: 2 }}
            >
              Supported formats: audio and image files
            </Typography>

            <Button
              component="label"
              variant="outlined"
              startIcon={<UploadFileRoundedIcon />}
              sx={{
                ...buttonStyle,
                backgroundColor: "#FFFFFF",
                borderWidth: 1.5,
                "&:hover": {
                  borderWidth: 1.5,
                  backgroundColor: "#F2F6FF",
                },
              }}
            >
              Select Media File
              <input
                hidden
                type="file"
                accept=".mp3,.wav,.m4a,.aac,.flac,.ogg,.wma,.aiff,.aif,.png,.jpg,.jpeg,.webp,.bmp,.tif,.tiff,.gif,.mp4,.mkv,.mov,.webm,.avi"
                onChange={(e) => {
                  const selectedFile = e.target.files?.[0] || null;

                  setFile(selectedFile);
                  setDetectionResult(null);
                  setError("");
                  setMessage("");
                }}
              />
            </Button>

            {file && (
              <Box
                sx={{
                  mt: 2,
                  mx: "auto",
                  maxWidth: 520,
                  p: 1.5,
                  borderRadius: 2,
                  backgroundColor: "#FFFFFF",
                  border: "1px solid #E3EAF4",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  gap: 1,
                  overflowWrap: "anywhere",
                }}
              >
                {IMAGE_EXTENSIONS.includes(
                  file.name.split(".").pop().toLowerCase()
                ) ? (
                  <ImageRoundedIcon color="primary" />
                ) : (
                  <AudioFileRoundedIcon color="primary" />
                )}
                <Typography
                  variant="body2"
                  sx={{ color: "#344563", fontWeight: 650 }}
                >
                  {file.name}
                </Typography>
              </Box>
            )}
          </Box>

          <Stack
            direction={{ xs: "column", sm: "row" }}
            alignItems={{ xs: "stretch", sm: "center" }}
            justifyContent="space-between"
            spacing={2}
            mt={2.5}
          >
            <Typography variant="caption" color="text.secondary">
              Your selected file will be checked against registered watermark
              data.
            </Typography>
            <Button
              variant="contained"
              color="success"
              onClick={detectWatermark}
              disabled={!file || detecting}
              startIcon={
                detecting ? (
                  <CircularProgress size={17} color="inherit" />
                ) : (
                  <VerifiedRoundedIcon />
                )
              }
              sx={{
                ...buttonStyle,
                backgroundColor: "#16845B",
                "&:hover": { backgroundColor: "#116C4A" },
              }}
            >
              {detecting ? "Detecting..." : "Detect Watermark"}
            </Button>
          </Stack>

          {detectionResult && (
            <Alert
              severity={detectionResult.detected ? "success" : "warning"}
              sx={{ mt: 3, borderRadius: 2.5 }}
            >
              <Typography fontWeight={700}>
                Detection response received
              </Typography>
              <Box
                component="pre"
                sx={{
                  whiteSpace: "pre-wrap",
                  overflowWrap: "anywhere",
                  fontSize: 12,
                  lineHeight: 1.6,
                  mt: 1,
                  mb: 0,
                  p: 1.5,
                  borderRadius: 2,
                  backgroundColor: "rgba(255,255,255,0.65)",
                }}
              >
                {JSON.stringify(detectionResult, null, 2)}
              </Box>
            </Alert>
          )}
        </CardContent>
      </Card>
    </Box>
  );
}
