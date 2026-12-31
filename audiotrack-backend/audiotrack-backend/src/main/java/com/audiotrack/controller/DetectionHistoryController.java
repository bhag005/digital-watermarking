package com.audiotrack.controller;

import com.audiotrack.beans.DetectionRequest;
import com.audiotrack.repository.DetectionRequestRepository;

import org.springframework.format.annotation.DateTimeFormat;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.time.LocalDateTime;
import java.util.List;

@RestController
@RequestMapping("/api/detections/history")
public class DetectionHistoryController {

    private final DetectionRequestRepository detectionRepository;

    public DetectionHistoryController(DetectionRequestRepository detectionRepository) {
        this.detectionRepository = detectionRepository;
    }

    // Get all detection history
    @GetMapping
    public ResponseEntity<List<DetectionRequest>> getAllDetectionHistory() {
        return ResponseEntity.ok(detectionRepository.findAll());
    }

    // Get detection history by ID
    @GetMapping("/{id}")
    public ResponseEntity<DetectionRequest> getDetectionHistoryById(@PathVariable Long id) {

        return detectionRepository.findById(id).map(ResponseEntity::ok).orElse(ResponseEntity.notFound().build());
    }

    // Filter by delivery ID
    @GetMapping("/delivery/{deliveryId}")
    public ResponseEntity<List<DetectionRequest>> getByDeliveryId(@PathVariable Long deliveryId) {

        return ResponseEntity.ok(detectionRepository.findByDeliveryId(deliveryId));
    }

    // Filter by detection status
    @GetMapping("/status/{detected}")
    public ResponseEntity<List<DetectionRequest>> getByStatus(@PathVariable Boolean detected) {

        return ResponseEntity.ok(detectionRepository.findByDetected(detected));
    }

    // Filter by date range
    @GetMapping("/date-range")
    public ResponseEntity<List<DetectionRequest>> getByDateRange(@RequestParam @DateTimeFormat(iso = DateTimeFormat.ISO.DATE_TIME) LocalDateTime startDate,

                                                                 @RequestParam @DateTimeFormat(iso = DateTimeFormat.ISO.DATE_TIME) LocalDateTime endDate) {

        if (startDate.isAfter(endDate)) {
            return ResponseEntity.badRequest().build();
        }

        return ResponseEntity.ok(detectionRepository.findByDetectedAtBetween(startDate, endDate));
    }

    // Filter by delivery ID and detection status
    @GetMapping("/delivery/{deliveryId}/status/{detected}")
    public ResponseEntity<List<DetectionRequest>> getByDeliveryAndStatus(@PathVariable Long deliveryId, @PathVariable Boolean detected) {

        return ResponseEntity.ok(detectionRepository.findByDeliveryIdAndDetected(deliveryId, detected));
    }
}
