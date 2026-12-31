package com.audiotrack.controller;

import com.audiotrack.beans.AssetDelivery;
import com.audiotrack.service.AssetDeliveryService;

import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("/api/deliveries")
public class AssetDeliveryController {

    private final AssetDeliveryService deliveryService;

    public AssetDeliveryController(AssetDeliveryService deliveryService) {
        this.deliveryService = deliveryService;
    }

    @PostMapping
    public ResponseEntity<AssetDelivery> createDelivery(@RequestParam Long assetId, @RequestParam Long partnerId) {

        AssetDelivery delivery = deliveryService.createDelivery(assetId, partnerId);

        return ResponseEntity.ok(delivery);
    }

    @GetMapping
    public ResponseEntity<List<AssetDelivery>> getAllDeliveries() {
        return ResponseEntity.ok(deliveryService.getAllDeliveries());
    }

    @GetMapping("/{id}")
    public ResponseEntity<AssetDelivery> getDeliveryById(@PathVariable Long id) {

        return deliveryService.getDeliveryById(id).map(ResponseEntity::ok).orElse(ResponseEntity.notFound().build());
    }

    @GetMapping("/partner/{partnerId}")
    public ResponseEntity<List<AssetDelivery>> getByPartner(@PathVariable Long partnerId) {

        return ResponseEntity.ok(deliveryService.getDeliveriesByPartner(partnerId));
    }

    @GetMapping("/asset/{assetId}")
    public ResponseEntity<List<AssetDelivery>> getByAsset(@PathVariable Long assetId) {

        return ResponseEntity.ok(deliveryService.getDeliveriesByAsset(assetId));
    }
}
