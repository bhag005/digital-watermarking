package com.audiotrack.controller;

import com.audiotrack.beans.WatermarkRegistry;
import com.audiotrack.dto.WatermarkRegistryResponse;
import com.audiotrack.service.WatermarkRegistryService;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/watermarks")
public class WatermarkRegistryController {

    private final WatermarkRegistryService watermarkRegistryService;

    public WatermarkRegistryController(WatermarkRegistryService watermarkRegistryService) {
        this.watermarkRegistryService = watermarkRegistryService;
    }

    @PostMapping("/generate/{deliveryId}")
    public WatermarkRegistryResponse generateWatermark(@PathVariable Long deliveryId) {

        WatermarkRegistry registry = watermarkRegistryService.generateWatermark(deliveryId);

        return new WatermarkRegistryResponse(registry.getId(), registry.getWatermarkCode(), deliveryId, registry.getPayloadHash(), registry.getStatus(), registry.getCreatedAt());
    }

    @GetMapping("/delivery/{deliveryId}")
    public WatermarkRegistryResponse getWatermarkByDeliveryId(@PathVariable Long deliveryId) {

        WatermarkRegistry registry = watermarkRegistryService.getWatermarkByDeliveryId(deliveryId);

        return new WatermarkRegistryResponse(registry.getId(), registry.getWatermarkCode(), deliveryId, registry.getPayloadHash(), registry.getStatus(), registry.getCreatedAt());
    }
}