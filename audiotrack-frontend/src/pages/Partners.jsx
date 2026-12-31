
import { useEffect, useState } from "react";
import {
  Box, Button, Card, Chip, CircularProgress, Dialog,
  DialogTitle, DialogContent, DialogActions,
  IconButton, Stack, Table, TableBody, TableCell,
  TableContainer, TableHead, TableRow, TextField,
  Typography, Alert
} from "@mui/material";

import AddIcon from "@mui/icons-material/Add";
import RefreshIcon from "@mui/icons-material/Refresh";
import api from "../services/api";

export default function Partners() {
  const [partners, setPartners] = useState([]);
  const [loading, setLoading] = useState(true);
  const [open, setOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  const [form, setForm] = useState({
    partnerName: "",
    email: "",
    phone: ""
  });

  const fetchPartners = async () => {
    try {
      setLoading(true);
      setError("");
      const response = await api.get("/api/partners");
      setPartners(response.data);
    } catch (err) {
      setError("Unable to load partners.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchPartners();
  }, []);

  const handleCreate = async () => {
    if (!form.partnerName.trim()) {
      setError("Partner name is required.");
      return;
    }

    try {
      setSaving(true);
      setError("");

      await api.post("/api/partners", {
        partnerName: form.partnerName.trim(),
        email: form.email.trim(),
        phone: form.phone.trim(),
        status: "ACTIVE"
      });

      setOpen(false);
      setForm({ partnerName: "", email: "", phone: "" });
      await fetchPartners();
    } catch (err) {
      setError(
        err.response?.data?.message || "Unable to create partner."
      );
    } finally {
      setSaving(false);
    }
  };

  return (
    <Box>
      <Stack
        direction="row"
        justifyContent="space-between"
        alignItems="center"
        mb={3}
      >
        <Box>
          <Typography variant="h4" fontWeight="bold" color="#243B64">
            Partners
          </Typography>
          <Typography color="text.secondary">
            Manage your media distribution partners.
          </Typography>
        </Box>

        <Stack direction="row" spacing={1}>
          <IconButton onClick={fetchPartners}>
            <RefreshIcon />
          </IconButton>

          <Button
            variant="contained"
            startIcon={<AddIcon />}
            onClick={() => {
              setError("");
              setOpen(true);
            }}
          >
            Add Partner
          </Button>
        </Stack>
      </Stack>

      {error && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {error}
        </Alert>
      )}

      <Card sx={{ borderRadius: 3 }}>
        {loading ? (
          <Box display="flex" justifyContent="center" p={5}>
            <CircularProgress />
          </Box>
        ) : (
          <TableContainer>
            <Table>
              <TableHead>
                <TableRow sx={{ bgcolor: "#F4F6FA" }}>
                  <TableCell><b>ID</b></TableCell>
                  <TableCell><b>Partner Code</b></TableCell>
                  <TableCell><b>Partner Name</b></TableCell>
                  <TableCell><b>Email</b></TableCell>
                  <TableCell><b>Phone</b></TableCell>
                  <TableCell><b>Status</b></TableCell>
                </TableRow>
              </TableHead>

              <TableBody>
                {partners.map((partner) => (
                  <TableRow key={partner.id} hover>
                    <TableCell>{partner.id}</TableCell>
                    <TableCell>{partner.partnerCode}</TableCell>
                    <TableCell>{partner.partnerName}</TableCell>
                    <TableCell>{partner.email || "-"}</TableCell>
                    <TableCell>{partner.phone || "-"}</TableCell>
                    <TableCell>
                      <Chip
                        label={partner.status}
                        color={
                          partner.status === "ACTIVE"
                            ? "success"
                            : "default"
                        }
                        size="small"
                      />
                    </TableCell>
                  </TableRow>
                ))}

                {partners.length === 0 && (
                  <TableRow>
                    <TableCell colSpan={6} align="center">
                      No partners found.
                    </TableCell>
                  </TableRow>
                )}
              </TableBody>
            </Table>
          </TableContainer>
        )}
      </Card>

      <Dialog
        open={open}
        onClose={() => setOpen(false)}
        fullWidth
        maxWidth="sm"
      >
        <DialogTitle>Add New Partner</DialogTitle>

        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            <TextField
              label="Partner Name"
              fullWidth
              required
              value={form.partnerName}
              onChange={(e) =>
                setForm({ ...form, partnerName: e.target.value })
              }
            />

            <TextField
              label="Email"
              type="email"
              fullWidth
              value={form.email}
              onChange={(e) =>
                setForm({ ...form, email: e.target.value })
              }
            />

            <TextField
              label="Phone"
              fullWidth
              value={form.phone}
              onChange={(e) =>
                setForm({ ...form, phone: e.target.value })
              }
            />
          </Stack>
        </DialogContent>

        <DialogActions sx={{ p: 2 }}>
          <Button onClick={() => setOpen(false)}>Cancel</Button>
          <Button
            variant="contained"
            onClick={handleCreate}
            disabled={saving}
          >
            {saving ? "Saving..." : "Create Partner"}
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
}
