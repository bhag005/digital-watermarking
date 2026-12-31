package com.audiotrack.service;

import com.audiotrack.beans.AssetDelivery;
import com.audiotrack.beans.DetectionRequest;
import com.audiotrack.beans.WatermarkRegistry;

import com.audiotrack.repository.DetectionRequestRepository;
import com.audiotrack.repository.WatermarkRegistryRepository;

import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;
import java.util.List;
import java.util.Map;

@Service
public class WatermarkDetectionService {

    private final MediaGuardEngineService engineService;
    private final WatermarkRegistryRepository registryRepository;
    private final DetectionRequestRepository detectionRepository;
    private final AuditLogService auditLogService;

    public WatermarkDetectionService(MediaGuardEngineService engineService, WatermarkRegistryRepository registryRepository, DetectionRequestRepository detectionRepository, AuditLogService auditLogService) {

        this.engineService = engineService;
        this.registryRepository = registryRepository;
        this.detectionRepository = detectionRepository;
        this.auditLogService = auditLogService;
    }

    // AUDIO WATERMARK DETECTION


    @Transactional
    public Map<String, Object> detectAudioWatermark(MultipartFile file)
            throws IOException {

        if (file == null || file.isEmpty()) {
            throw new IllegalArgumentException("Audio file is required");
        }

        String originalFilename = file.getOriginalFilename();

        String extension = ".wav";

        if (originalFilename != null &&
                originalFilename.contains(".")) {

            extension = originalFilename.substring(
                    originalFilename.lastIndexOf(".")
            ).toLowerCase(java.util.Locale.ROOT);
        }

        Path tempFile = Files.createTempFile(
                "mediaguard-detection-", extension
        );

        try {
            file.transferTo(tempFile);

            String extractedPayload =
                    engineService.extractAudioWatermark(tempFile);

            if (extractedPayload == null ||
                    extractedPayload.isBlank()) {
                throw new IllegalStateException(
                        "Audio watermark extraction returned empty payload"
                );
            }

            extractedPayload = extractedPayload.trim()
                    .toUpperCase(java.util.Locale.ROOT);

            return verifyWatermark(file, extractedPayload);

        } finally {
            Files.deleteIfExists(tempFile);
        }
    }

    // IMAGE WATERMARK DETECTION

    @Transactional
    public Map<String, Object> detectImageWatermark(MultipartFile file) throws IOException {

        if (file == null || file.isEmpty()) {
            throw new IllegalArgumentException("Image file is required");
        }

        String originalFilename = file.getOriginalFilename();

        if (originalFilename == null) {
            throw new IllegalArgumentException("Image filename is required");
        }

        String extension = originalFilename.substring(originalFilename.lastIndexOf('.') + 1).toLowerCase();

        if (!List.of("png", "jpg", "jpeg", "webp", "bmp", "tif", "tiff", "gif").contains(extension.toLowerCase())) {

            throw new IllegalArgumentException("Unsupported image format");
        }

        Path tempFile = Files.createTempFile("mediaguard-image-detection-", "." + extension);

        try {
            file.transferTo(tempFile);

            String extractedPayload = engineService.extractImageWatermark(tempFile);

            return verifyWatermark(file, extractedPayload);

        } finally {
            Files.deleteIfExists(tempFile);
        }
    }

    // VIDEO WATERMARK DETECTION

    @Transactional
    public Map<String, Object> detectVideoWatermark(MultipartFile file) throws IOException {

        if (file == null || file.isEmpty()) {
            throw new IllegalArgumentException("Video file is required");
        }

        String originalFilename = file.getOriginalFilename();

        if (originalFilename == null || !originalFilename.contains(".")) {
            throw new IllegalArgumentException("Video filename is required");
        }

        String extension = originalFilename.substring(originalFilename.lastIndexOf('.') + 1).toLowerCase(java.util.Locale.ROOT);

        if (!List.of("mp4", "mkv", "mov", "webm", "avi").contains(extension)) {

            throw new IllegalArgumentException("Unsupported video format");
        }

        Path tempFile = Files.createTempFile("mediaguard-video-detection-", "." + extension);

        try {
            file.transferTo(tempFile);

            String extractedPayload = engineService.extractVideoWatermark(tempFile).trim().toUpperCase(java.util.Locale.ROOT);

            return verifyWatermark(file, extractedPayload);

        } finally {
            Files.deleteIfExists(tempFile);
        }
    }

    // COMMON WATERMARK VERIFICATION

    private Map<String, Object> verifyWatermark(MultipartFile file, String extractedPayload) {

        String extractedHash = calculateSHA256(extractedPayload);

        WatermarkRegistry registry = registryRepository.findByPayloadHash(extractedHash).orElse(null);

        DetectionRequest history = new DetectionRequest();

        history.setUploadedFileName(file.getOriginalFilename());
        history.setExtractedPayload(extractedPayload);
        history.setPayloadHash(extractedHash);

        // WATERMARK NOT FOUND

        if (registry == null) {

            history.setDetected(false);
            history.setDetectionMessage("No matching watermark found");

            detectionRepository.save(history);

            auditLogService.log("WATERMARK_DETECTION_FAILED", "No matching watermark found for uploaded file: " + file.getOriginalFilename(), "DETECTION", null);

            return Map.of("detected", false, "extractedPayload", extractedPayload, "payloadHash", extractedHash, "message", "No matching watermark found");
        }

        // WATERMARK SUCCESSFULLY VERIFIED

        AssetDelivery delivery = registry.getAssetDelivery();

        history.setDetected(true);
        history.setDeliveryId(delivery.getId());
        history.setDetectionMessage("Watermark verified successfully");

        detectionRepository.save(history);

        auditLogService.log("WATERMARK_DETECTED", "Watermark verified for uploaded file: " + file.getOriginalFilename(), "DELIVERY", delivery.getId());

        return Map.of("detected", true, "extractedPayload", extractedPayload, "payloadHash", extractedHash, "watermarkCode", registry.getWatermarkCode(), "deliveryId", delivery.getId(), "deliveryCode", delivery.getDeliveryCode(), "message", "Watermark verified successfully");
    }

    // SHA-256 HASH GENERATION

    private String calculateSHA256(String payload) {

        try {
            MessageDigest digest = MessageDigest.getInstance("SHA-256");

            byte[] hash = digest.digest(payload.getBytes(StandardCharsets.UTF_8));

            return HexFormat.of().formatHex(hash);

        } catch (NoSuchAlgorithmException exception) {
            throw new IllegalStateException("SHA-256 algorithm unavailable", exception);
        }
    }
}
