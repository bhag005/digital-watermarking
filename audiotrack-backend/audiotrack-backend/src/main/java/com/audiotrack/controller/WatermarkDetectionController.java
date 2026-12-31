package com.audiotrack.controller;

import com.audiotrack.service.WatermarkDetectionService;

import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.util.Map;

@RestController
@RequestMapping("/api/watermarks")
public class WatermarkDetectionController {

    private final WatermarkDetectionService detectionService;

    public WatermarkDetectionController(WatermarkDetectionService detectionService) {
        this.detectionService = detectionService;
    }

    // AUDIO WATERMARK DETECTION

    @PostMapping(value = "/detect/audio", consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
    public ResponseEntity<Map<String, Object>> detectAudioWatermark(@RequestParam("file") MultipartFile file) throws IOException {

        Map<String, Object> result = detectionService.detectAudioWatermark(file);

        return ResponseEntity.ok(result);
    }

    // IMAGE WATERMARK DETECTION

    @PostMapping(value = "/detect/image", consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
    public ResponseEntity<Map<String, Object>> detectImageWatermark(@RequestParam("file") MultipartFile file) throws IOException {

        Map<String, Object> result = detectionService.detectImageWatermark(file);

        return ResponseEntity.ok(result);
    }

    // VIDEO WATERMARK DETECTION

    @PostMapping(value = "/detect/video", consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
    public ResponseEntity<Map<String, Object>> detectVideoWatermark(@RequestParam("file") MultipartFile file) throws IOException {

        Map<String, Object> result = detectionService.detectVideoWatermark(file);

        return ResponseEntity.ok(result);
    }
}
