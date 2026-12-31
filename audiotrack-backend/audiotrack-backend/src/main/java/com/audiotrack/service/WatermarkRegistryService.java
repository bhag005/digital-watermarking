package com.audiotrack.service;

import com.audiotrack.beans.AssetDelivery;
import com.audiotrack.beans.WatermarkRegistry;

import com.audiotrack.repository.AssetDeliveryRepository;
import com.audiotrack.repository.WatermarkRegistryRepository;

import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.UUID;

@Service
public class WatermarkRegistryService {

    private final WatermarkRegistryRepository registryRepository;
    private final AssetDeliveryRepository deliveryRepository;
    private final WatermarkPayloadService payloadService;
    private final PayloadEncryptionService encryptionService;
    private final AuditLogService auditLogService;

    public WatermarkRegistryService(WatermarkRegistryRepository registryRepository, AssetDeliveryRepository deliveryRepository, WatermarkPayloadService payloadService, PayloadEncryptionService encryptionService, AuditLogService auditLogService) {

        this.registryRepository = registryRepository;
        this.deliveryRepository = deliveryRepository;
        this.payloadService = payloadService;
        this.encryptionService = encryptionService;
        this.auditLogService = auditLogService;
    }

    @Transactional
    public WatermarkRegistry generateWatermark(Long deliveryId) {

        AssetDelivery delivery = deliveryRepository.findById(deliveryId).orElseThrow(() -> new IllegalArgumentException("Delivery not found"));

        if (registryRepository.existsByAssetDelivery(delivery)) {
            throw new IllegalArgumentException("Watermark already exists for this delivery");
        }

        String payload = payloadService.generatePayload();

        String payloadHash = payloadService.generatePayloadHash(payload);

        String encryptedPayload = encryptionService.encrypt(payload);

        WatermarkRegistry registry = new WatermarkRegistry();

        registry.setWatermarkCode("SME_" + UUID.randomUUID().toString().substring(0, 16).toUpperCase());

        registry.setAssetDelivery(delivery);
        registry.setPayloadHash(payloadHash);
        registry.setEncryptedPayload(encryptedPayload);
        registry.setStatus("GENERATED");

        WatermarkRegistry savedRegistry = registryRepository.save(registry);

        // Audit log for watermark generation
        auditLogService.log("WATERMARK_GENERATED", "Watermark " + savedRegistry.getWatermarkCode() + " generated for delivery " + delivery.getDeliveryCode(), "DELIVERY", delivery.getId());

        return savedRegistry;
    }

    public WatermarkRegistry getWatermarkByDeliveryId(Long deliveryId) {

        AssetDelivery delivery = deliveryRepository.findById(deliveryId).orElseThrow(() -> new IllegalArgumentException("Delivery not found"));

        return registryRepository.findByAssetDelivery(delivery).orElseThrow(() -> new IllegalArgumentException("Watermark not found"));
    }
}
