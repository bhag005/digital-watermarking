package com.audiotrack.dto;

import java.time.LocalDateTime;

public class WatermarkRegistryResponse {

    private Long id;
    private String watermarkCode;
    private Long deliveryId;
    private String payloadHash;
    private String status;
    private LocalDateTime createdAt;

    public WatermarkRegistryResponse(
            Long id,
            String watermarkCode,
            Long deliveryId,
            String payloadHash,
            String status,
            LocalDateTime createdAt) {

        this.id = id;
        this.watermarkCode = watermarkCode;
        this.deliveryId = deliveryId;
        this.payloadHash = payloadHash;
        this.status = status;
        this.createdAt = createdAt;
    }

    public Long getId() {
        return id;
    }

    public String getWatermarkCode() {
        return watermarkCode;
    }

    public Long getDeliveryId() {
        return deliveryId;
    }

    public String getPayloadHash() {
        return payloadHash;
    }

    public String getStatus() {
        return status;
    }

    public LocalDateTime getCreatedAt() {
        return createdAt;
    }
}