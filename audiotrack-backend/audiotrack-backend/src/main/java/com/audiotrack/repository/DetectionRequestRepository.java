package com.audiotrack.repository;

import com.audiotrack.beans.DetectionRequest;
import org.springframework.data.jpa.repository.JpaRepository;

import java.time.LocalDateTime;
import java.util.List;

public interface DetectionRequestRepository extends JpaRepository<DetectionRequest, Long> {

    // Find detections by delivery ID
    List<DetectionRequest> findByDeliveryId(Long deliveryId);

    // Find detections by detection status
    List<DetectionRequest> findByDetected(Boolean detected);

    // Find detections within a date range
    List<DetectionRequest> findByDetectedAtBetween(LocalDateTime startDate, LocalDateTime endDate);

    // Find detections by delivery ID and status
    List<DetectionRequest> findByDeliveryIdAndDetected(Long deliveryId, Boolean detected);
}
