package com.audiotrack.controller;

import com.audiotrack.service.WatermarkProcessingService;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.io.IOException;
import java.util.Map;

@RestController
@RequestMapping("/api/watermarks")
public class WatermarkProcessingController {

    private final WatermarkProcessingService processingService;

    public WatermarkProcessingController(WatermarkProcessingService processingService) {
        this.processingService = processingService;
    }

    @PostMapping("/process/{deliveryId}")
    public ResponseEntity<Map<String, String>> processImage(@PathVariable Long deliveryId) throws IOException {

        String storedFileName = processingService.processImageWatermark(deliveryId);

        return ResponseEntity.ok(Map.of("message", "Watermark processed successfully", "deliveryId", deliveryId.toString(), "watermarkedFileName", storedFileName));
    }
}