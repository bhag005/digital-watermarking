package com.audiotrack.service;

import com.audiotrack.beans.AssetDelivery;
import com.audiotrack.beans.MediaAsset;
import com.audiotrack.beans.WatermarkRegistry;
import com.audiotrack.repository.AssetDeliveryRepository;
import com.audiotrack.repository.WatermarkRegistryRepository;

import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.io.IOException;
import java.nio.file.Path;
import java.util.Locale;

@Service
public class WatermarkProcessingService {

    private final AssetDeliveryRepository deliveryRepository;
    private final WatermarkRegistryRepository registryRepository;
    private final PayloadEncryptionService encryptionService;
    private final MediaStorageService storageService;
    private final MediaGuardEngineService engineService;
    private final AuditLogService auditLogService;

    public WatermarkProcessingService(AssetDeliveryRepository deliveryRepository, WatermarkRegistryRepository registryRepository, PayloadEncryptionService encryptionService, MediaStorageService storageService, MediaGuardEngineService engineService, AuditLogService auditLogService) {

        this.deliveryRepository = deliveryRepository;
        this.registryRepository = registryRepository;
        this.encryptionService = encryptionService;
        this.storageService = storageService;
        this.engineService = engineService;
        this.auditLogService = auditLogService;
    }

    @Transactional
    public String processWatermark(Long deliveryId) throws IOException {

        AssetDelivery delivery = deliveryRepository.findById(deliveryId).orElseThrow(() -> new IllegalArgumentException("Delivery not found"));

        WatermarkRegistry registry = registryRepository.findByAssetDelivery(delivery).orElseThrow(() -> new IllegalArgumentException("Watermark not found"));

        MediaAsset asset = delivery.getMediaAsset();

        String mediaType = asset.getMediaType();
        String originalFileName = asset.getOriginalFileName();

        String payload = encryptionService.decrypt(registry.getEncryptedPayload());

        Path originalMedia = storageService.getOriginalMediaPath(asset.getStoredFileName());

        byte[] watermarkedBytes = null;
        String watermarkedFileName;
        String extension = getFileExtension(originalFileName);

        if ("IMAGE".equalsIgnoreCase(mediaType)) {

            watermarkedBytes = engineService.embedImageWatermark(originalMedia, payload);
            watermarkedFileName = storageService.storeWatermarkedMedia(watermarkedBytes, originalFileName, registry.getWatermarkCode(), extension);

        } else if ("AUDIO".equalsIgnoreCase(mediaType)) {

            watermarkedBytes = engineService.embedAudioWatermark(originalMedia, payload);
            watermarkedFileName = storageService.storeWatermarkedMedia(watermarkedBytes, originalFileName, registry.getWatermarkCode(), extension);

        } else if ("VIDEO".equalsIgnoreCase(mediaType)) {

            Path temp = java.nio.file.Files.createTempFile("mediaguard-video-", ".tmp");

            try {
                engineService.embedVideoWatermark(originalMedia, payload, temp);
                watermarkedFileName = storageService.storeWatermarkedMedia(temp, originalFileName, registry.getWatermarkCode(), extension);
            } finally {
                java.nio.file.Files.deleteIfExists(temp);
            }

        } else {

            throw new IllegalArgumentException("Unsupported media type: " + mediaType);
        }

        delivery.setStatus("WATERMARKED");
        deliveryRepository.save(delivery);

        auditLogService.log("WATERMARK_PROCESSED", "Watermark " + registry.getWatermarkCode() + " processed successfully for delivery " + delivery.getDeliveryCode() + ". Output file: " + watermarkedFileName, "DELIVERY", delivery.getId());

        return watermarkedFileName;
    }

    private String getFileExtension(String fileName) {

        int dotIndex = fileName.lastIndexOf('.');

        if (dotIndex <= 0 || dotIndex == fileName.length() - 1) {
            throw new IllegalArgumentException("Invalid media file extension");
        }

        return fileName.substring(dotIndex + 1).toLowerCase(Locale.ROOT);
    }

    @Transactional
    public String processImageWatermark(Long deliveryId) throws IOException {
        return processWatermark(deliveryId);
    }
}
