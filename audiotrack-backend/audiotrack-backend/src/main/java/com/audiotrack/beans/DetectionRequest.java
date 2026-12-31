package com.audiotrack.beans;

import jakarta.persistence.*;
import java.time.LocalDateTime;

@Entity
@Table(name = "detection_requests")
public class DetectionRequest {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    private String uploadedFileName;

    private String extractedPayload;

    private String payloadHash;

    private Boolean detected = false;

    private Long deliveryId;

    @Column(columnDefinition = "TEXT")
    private String detectionMessage;

    private LocalDateTime detectedAt;

    @PrePersist
    public void onCreate() {
        detectedAt = LocalDateTime.now();
    }

    // Getters and Setters

    public Long getId() {
        return id;
    }

    public String getUploadedFileName() {
        return uploadedFileName;
    }

    public void setUploadedFileName(String uploadedFileName) {
        this.uploadedFileName = uploadedFileName;
    }

    public String getExtractedPayload() {
        return extractedPayload;
    }

    public void setExtractedPayload(String extractedPayload) {
        this.extractedPayload = extractedPayload;
    }

    public String getPayloadHash() {
        return payloadHash;
    }

    public void setPayloadHash(String payloadHash) {
        this.payloadHash = payloadHash;
    }

    public Boolean getDetected() {
        return detected;
    }

    public void setDetected(Boolean detected) {
        this.detected = detected;
    }

    public Long getDeliveryId() {
        return deliveryId;
    }

    public void setDeliveryId(Long deliveryId) {
        this.deliveryId = deliveryId;
    }

    public String getDetectionMessage() {
        return detectionMessage;
    }

    public void setDetectionMessage(String detectionMessage) {
        this.detectionMessage = detectionMessage;
    }

    public LocalDateTime getDetectedAt() {
        return detectedAt;
    }
}