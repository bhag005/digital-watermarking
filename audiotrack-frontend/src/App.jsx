
import { useCallback, useEffect, useState } from "react";

import {
  Alert,
  AppBar,
  Avatar,
  Box,
  Button,
  Card,
  CardContent,
  CircularProgress,
  CssBaseline,
  Drawer,
  Grid,
  IconButton,
  List,
  ListItemButton,
  ListItemIcon,
  ListItemText,
  Stack,
  Toolbar,
  Tooltip,
  Typography,
  ThemeProvider,
  createTheme,
  Divider,
} from "@mui/material";

import DashboardRoundedIcon from "@mui/icons-material/DashboardRounded";
import PeopleAltRoundedIcon from "@mui/icons-material/PeopleAltRounded";
import PermMediaRoundedIcon from "@mui/icons-material/PermMediaRounded";
import SecurityRoundedIcon from "@mui/icons-material/SecurityRounded";
import HistoryRoundedIcon from "@mui/icons-material/HistoryRounded";
import RefreshRoundedIcon from "@mui/icons-material/RefreshRounded";
import ShieldRoundedIcon from "@mui/icons-material/ShieldRounded";
import AudioFileRoundedIcon from "@mui/icons-material/AudioFileRounded";
import ImageRoundedIcon from "@mui/icons-material/ImageRounded";
import CheckCircleRoundedIcon from "@mui/icons-material/CheckCircleRounded";
import MenuRoundedIcon from "@mui/icons-material/MenuRounded";
import MediaAssets from "./pages/MediaAssets";

import api from "./services/api";
import Partners from "./pages/Partners";
import WatermarkDetection from "./pages/WatermarkDetection";

import DetectionHistory from "./pages/DetectionHistory";
const drawerWidth = 250;

const theme = createTheme({
  palette: {
    mode: "light",
    primary: {
      main: "#244579",
    },
    secondary: {
      main: "#64748B",
    },
    background: {
      default: "#F5F7FB",
      paper: "#FFFFFF",
    },
  },
  typography: {
    fontFamily: "'Inter', 'Roboto', Arial, sans-serif",
    h4: {
      fontWeight: 750,
      letterSpacing: "-0.8px",
    },
    h6: {
      fontWeight: 700,
    },
  },
  shape: {
    borderRadius: 12,
  },
});

const menuItems = [
  {
    title: "Dashboard",
    icon: <DashboardRoundedIcon />,
  },
  {
    title: "Partners",
    icon: <PeopleAltRoundedIcon />,
  },
  {
    title: "Media Assets",
    icon: <PermMediaRoundedIcon />,
  },
  {
    title: "Watermark & Detection",
    icon: <SecurityRoundedIcon />,
  },
  {
    title: "Detection History",
    icon: <HistoryRoundedIcon />,
  },
];

const statisticStyles = [
  {
    title: "Total Media Assets",
    key: "assets",
    icon: <PermMediaRoundedIcon />,
    color: "#2563EB",
    background: "#EAF1FF",
  },
  {
    title: "Registered Partners",
    key: "partners",
    icon: <PeopleAltRoundedIcon />,
    color: "#08916B",
    background: "#E6F7F1",
  },
  {
    title: "Total Deliveries",
    key: "deliveries",
    icon: <SecurityRoundedIcon />,
    color: "#A16207",
    background: "#FFF5DC",
  },
  {
    title: "Successful Detections",
    key: "detections",
    icon: <CheckCircleRoundedIcon />,
    color: "#7C3AED",
    background: "#F1EAFF",
  },
];

function App() {
  const [activePage, setActivePage] = useState("Dashboard");
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const [statistics, setStatistics] = useState({
    assets: 0,
    partners: 0,
    deliveries: 0,
    detections: 0,
  });

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchDashboardData = useCallback(async () => {
    try {
      setLoading(true);
      setError("");

      const [
        assetsResponse,
        partnersResponse,
        deliveriesResponse,
        detectionsResponse,
      ] = await Promise.all([
        api.get("/api/assets"),
        api.get("/api/partners"),
        api.get("/api/deliveries"),
        api.get("/api/detections/history/status/true"),
      ]);

      const getCount = (response) =>
        Array.isArray(response.data) ? response.data.length : 0;

      setStatistics({
        assets: getCount(assetsResponse),
        partners: getCount(partnersResponse),
        deliveries: getCount(deliveriesResponse),
        detections: getCount(detectionsResponse),
      });
    } catch (err) {
      console.error("Dashboard API error:", err);

      setError(
        err.response?.status === 401
          ? "Authentication failed. Check your backend credentials."
          : "Unable to load dashboard statistics. Please check the backend connection."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchDashboardData();
  }, [fetchDashboardData]);

  const handleNavigation = (page) => {
    setActivePage(page);
    setMobileMenuOpen(false);
  };

  const renderDashboard = () => (
    <Box>
      {/* Dashboard Heading */}
      <Stack
        direction={{ xs: "column", sm: "row" }}
        justifyContent="space-between"
        alignItems={{ xs: "flex-start", sm: "center" }}
        spacing={2}
        mb={4}
      >
        <Box>
          <Typography variant="h4" color="#1E3154">
            Dashboard
          </Typography>

          <Typography color="text.secondary" mt={1}>
            Monitor and manage your digital media protection activities.
          </Typography>
        </Box>

        <Button
          variant="outlined"
          startIcon={
            loading ? (
              <CircularProgress size={17} />
            ) : (
              <RefreshRoundedIcon />
            )
          }
          onClick={fetchDashboardData}
          disabled={loading}
          sx={{
            textTransform: "none",
            borderRadius: 2,
            px: 2.5,
            fontWeight: 600,
          }}
        >
          Refresh Data
        </Button>
      </Stack>

      {/* Error Message */}
      {error && (
        <Alert
          severity="error"
          sx={{ mb: 3, borderRadius: 2 }}
          action={
            <Button
              color="inherit"
              size="small"
              onClick={fetchDashboardData}
            >
              Retry
            </Button>
          }
        >
          {error}
        </Alert>
      )}

      {/* Statistics */}
      <Grid container spacing={3}>
        {statisticStyles.map((item) => (
          <Grid item xs={12} sm={6} lg={3} key={item.key}>
            <Card
              elevation={0}
              sx={{
                height: "100%",
                border: "1px solid #E8EDF5",
                borderRadius: 3,
                transition: "0.25s",
                "&:hover": {
                  transform: "translateY(-4px)",
                  boxShadow: "0 10px 25px rgba(30,50,80,0.08)",
                },
              }}
            >
              <CardContent sx={{ p: 3 }}>
                <Stack
                  direction="row"
                  justifyContent="space-between"
                  alignItems="center"
                >
                  <Typography
                    color="text.secondary"
                    fontWeight={600}
                    variant="body2"
                  >
                    {item.title}
                  </Typography>

                  <Avatar
                    sx={{
                      bgcolor: item.background,
                      color: item.color,
                      width: 45,
                      height: 45,
                    }}
                  >
                    {item.icon}
                  </Avatar>
                </Stack>

                {loading ? (
                  <CircularProgress size={26} sx={{ mt: 3 }} />
                ) : (
                  <Typography
                    variant="h3"
                    fontWeight={750}
                    color="#1E3154"
                    sx={{ mt: 2 }}
                  >
                    {statistics[item.key]}
                  </Typography>
                )}

                <Typography
                  variant="caption"
                  color="text.secondary"
                  display="block"
                  mt={1}
                >
                  Live system records
                </Typography>
              </CardContent>
            </Card>
          </Grid>
        ))}
      </Grid>

      {/* Welcome Section */}
      <Card
        elevation={0}
        sx={{
          mt: 4,
          borderRadius: 3,
          color: "#FFFFFF",
          background:
            "linear-gradient(115deg, #172B4D 0%, #294E82 100%)",
          overflow: "hidden",
        }}
      >
        <CardContent sx={{ p: { xs: 3, md: 4 } }}>
          <Stack
            direction={{ xs: "column", sm: "row" }}
            justifyContent="space-between"
            alignItems={{ xs: "flex-start", sm: "center" }}
            spacing={3}
          >
            <Box sx={{ maxWidth: 650 }}>
              <Typography variant="h5" fontWeight={700}>
                Welcome to MediaGuard
              </Typography>

              <Typography
                sx={{
                  mt: 1.5,
                  color: "#D6E2F5",
                  lineHeight: 1.8,
                }}
              >
                Your digital media protection platform. Generate
                invisible watermarks, manage partner deliveries,
                and identify the origin of suspected leaked media.
              </Typography>

              <Stack direction="row" spacing={1} mt={3} flexWrap="wrap">
                <Button
                  variant="contained"
                  onClick={() => handleNavigation("Media Assets")}
                  sx={{
                    bgcolor: "#FFFFFF",
                    color: "#1E3154",
                    fontWeight: 700,
                    textTransform: "none",
                    "&:hover": { bgcolor: "#EAF0FA" },
                  }}
                >
                  Manage Media
                </Button>

                <Button
                  variant="outlined"
                  onClick={() =>
                    handleNavigation("Watermark & Detection")
                  }
                  sx={{
                    color: "#FFFFFF",
                    borderColor: "#AFC2E0",
                    textTransform: "none",
                    "&:hover": {
                      borderColor: "#FFFFFF",
                      bgcolor: "#FFFFFF12",
                    },
                  }}
                >
                  Detect Watermark
                </Button>
              </Stack>
            </Box>

            <ShieldRoundedIcon
              sx={{
                fontSize: { xs: 65, md: 110 },
                color: "#AFC9F2",
                opacity: 0.9,
              }}
            />
          </Stack>
        </CardContent>
      </Card>

      {/* Supported Media */}
      <Typography
        variant="h6"
        color="#1E3154"
        mt={4}
        mb={2}
      >
        Media Protection
      </Typography>

      <Grid container spacing={3}>
        <Grid item xs={12} sm={6}>
          <Card
            elevation={0}
            sx={{
              border: "1px solid #E8EDF5",
              borderRadius: 3,
            }}
          >
            <CardContent sx={{ p: 3 }}>
              <Avatar
                sx={{
                  bgcolor: "#EAF1FF",
                  color: "#2563EB",
                  mb: 2,
                }}
              >
                <AudioFileRoundedIcon />
              </Avatar>

              <Typography variant="h6">
                Audio Protection
              </Typography>

              <Typography color="text.secondary" variant="body2" mt={1}>
                Invisible watermark embedding and extraction for
                supported audio files.
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} sm={6}>
          <Card
            elevation={0}
            sx={{
              border: "1px solid #E8EDF5",
              borderRadius: 3,
            }}
          >
            <CardContent sx={{ p: 3 }}>
              <Avatar
                sx={{
                  bgcolor: "#E6F7F1",
                  color: "#08916B",
                  mb: 2,
                }}
              >
                <ImageRoundedIcon />
              </Avatar>

              <Typography variant="h6">
                Image Protection
              </Typography>

              <Typography color="text.secondary" variant="body2" mt={1}>
                Invisible image watermarking and delivery
                verification for supported images.
              </Typography>
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </Box>
  );

  const renderContent = () => {
    switch (activePage) {
      case "Dashboard":
        return renderDashboard();

      case "Partners":
        return <Partners />;

      case "Media Assets":
        return <MediaAssets />;

      case "Watermark & Detection":
        return <WatermarkDetection />;
      case "Detection History":
        return <DetectionHistory />;
        
      default:
        return (
          <Box>
            <Typography variant="h4" color="#1E3154" fontWeight={700}>
              {activePage}
            </Typography>

            <Alert severity="info" sx={{ mt: 3 }}>
              This module is planned for the next prototype development
              step.
            </Alert>
          </Box>
        );
    }
  };

  const sidebar = (
    <Box
      sx={{
        height: "100%",
        display: "flex",
        flexDirection: "column",
        bgcolor: "#172B4D",
        color: "#FFFFFF",
      }}
    >
      <Toolbar sx={{ minHeight: "72px !important" }}>
        <ShieldRoundedIcon sx={{ mr: 1.5, fontSize: 30 }} />

        <Typography variant="h6" fontWeight={750}>
          MediaGuard
        </Typography>
      </Toolbar>

      <Divider sx={{ borderColor: "#FFFFFF1A" }} />

      <Box sx={{ px: 2, pt: 3 }}>
        <Typography
          variant="overline"
          sx={{
            color: "#9DB0CC",
            fontWeight: 700,
            letterSpacing: 1.3,
            px: 1.5,
          }}
        >
          WORKSPACE
        </Typography>

        <List sx={{ mt: 1 }}>
          {menuItems.map((item) => {
            const selected = activePage === item.title;

            return (
              <ListItemButton
                key={item.title}
                selected={selected}
                onClick={() => handleNavigation(item.title)}
                sx={{
                  mb: 1,
                  borderRadius: 2,
                  minHeight: 48,
                  color: selected ? "#FFFFFF" : "#C5D1E2",
                  bgcolor: selected ? "#34527F" : "transparent",
                  "&.Mui-selected": {
                    bgcolor: "#34527F",
                    color: "#FFFFFF",
                  },
                  "&.Mui-selected:hover": {
                    bgcolor: "#3D5F91",
                  },
                  "&:hover": {
                    bgcolor: "#FFFFFF12",
                    color: "#FFFFFF",
                  },
                }}
              >
                <ListItemIcon
                  sx={{
                    color: "inherit",
                    minWidth: 42,
                  }}
                >
                  {item.icon}
                </ListItemIcon>

                <ListItemText
                  primary={item.title}
                  primaryTypographyProps={{
                    fontSize: 14,
                    fontWeight: selected ? 700 : 500,
                  }}
                />
              </ListItemButton>
            );
          })}
        </List>
      </Box>

      <Box sx={{ flexGrow: 1 }} />

      <Box sx={{ p: 2 }}>
        <Divider sx={{ borderColor: "#FFFFFF1A", mb: 2 }} />

        <Stack direction="row" spacing={1.5} alignItems="center">
          <Avatar
            sx={{
              bgcolor: "#DCE8FA",
              color: "#244579",
              fontWeight: 700,
            }}
          >
            A
          </Avatar>

          <Box>
            <Typography variant="body2" fontWeight={700}>
              Administrator
            </Typography>

            <Typography variant="caption" color="#AAB8CF">
              System Manager
            </Typography>
          </Box>
        </Stack>
      </Box>
    </Box>
  );

  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />

      <Box sx={{ display: "flex", minHeight: "100vh" }}>
        {/* Top Navigation */}
        <AppBar
          position="fixed"
          elevation={0}
          sx={{
            zIndex: (theme) => theme.zIndex.drawer + 1,
            bgcolor: "#FFFFFF",
            color: "#1E3154",
            borderBottom: "1px solid #E8EDF5",
          }}
        >
          <Toolbar sx={{ minHeight: "72px !important" }}>
            <IconButton
              onClick={() => setMobileMenuOpen(true)}
              sx={{ display: { xs: "inline-flex", md: "none" }, mr: 1 }}
            >
              <MenuRoundedIcon />
            </IconButton>

            <Typography
              variant="h6"
              fontWeight={750}
              sx={{ display: { xs: "none", md: "block" } }}
            >
              MediaGuard
            </Typography>

            <Box sx={{ flexGrow: 1 }} />

            <Tooltip title="Refresh dashboard data">
              <IconButton
                onClick={fetchDashboardData}
                disabled={loading}
                sx={{ mr: 1 }}
              >
                <RefreshRoundedIcon />
              </IconButton>
            </Tooltip>

            <Avatar
              sx={{
                width: 36,
                height: 36,
                bgcolor: "#244579",
                fontSize: 14,
              }}
            >
              A
            </Avatar>

            <Box sx={{ ml: 1.5, display: { xs: "none", sm: "block" } }}>
              <Typography variant="body2" fontWeight={700}>
                Admin
              </Typography>

              <Typography variant="caption" color="text.secondary">
                Administrator
              </Typography>
            </Box>
          </Toolbar>
        </AppBar>

        {/* Desktop Sidebar */}
        <Drawer
          variant="permanent"
          sx={{
            display: { xs: "none", md: "block" },
            width: drawerWidth,
            flexShrink: 0,
            "& .MuiDrawer-paper": {
              width: drawerWidth,
              boxSizing: "border-box",
              border: "none",
            },
          }}
        >
          {sidebar}
        </Drawer>

        {/* Mobile Sidebar */}
        <Drawer
          variant="temporary"
          open={mobileMenuOpen}
          onClose={() => setMobileMenuOpen(false)}
          sx={{
            display: { xs: "block", md: "none" },
            "& .MuiDrawer-paper": {
              width: drawerWidth,
              border: "none",
            },
          }}
        >
          {sidebar}
        </Drawer>

        {/* Main Content */}
        <Box
          component="main"
          sx={{
            flexGrow: 1,
            minWidth: 0,
            width: { md: `calc(100% - ${drawerWidth}px)` },
            p: { xs: 2, sm: 3, md: 4 },
            bgcolor: "#F5F7FB",
          }}
        >
          <Toolbar sx={{ minHeight: "72px !important" }} />

          {renderContent()}
        </Box>
      </Box>
    </ThemeProvider>
  );
}

export default App;
