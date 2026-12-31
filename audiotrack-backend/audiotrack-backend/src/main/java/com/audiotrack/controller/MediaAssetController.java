package com.audiotrack.controller;

import com.audiotrack.beans.MediaAsset;
import com.audiotrack.service.MediaAssetService;

import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.util.List;

@RestController
@RequestMapping("/api/assets")
public class MediaAssetController {

    private final MediaAssetService mediaAssetService;

    public MediaAssetController(MediaAssetService mediaAssetService) {
        this.mediaAssetService = mediaAssetService;
    }

    @GetMapping
    public ResponseEntity<List<MediaAsset>> getAllAssets() {
        return ResponseEntity.ok(mediaAssetService.getAllAssets());
    }

    @GetMapping("/{id}")
    public ResponseEntity<MediaAsset> getAssetById(@PathVariable Long id) {

        return mediaAssetService.getAssetById(id).map(ResponseEntity::ok).orElse(ResponseEntity.notFound().build());
    }

    @GetMapping("/code/{assetCode}")
    public ResponseEntity<MediaAsset> getAssetByCode(@PathVariable String assetCode) {

        return mediaAssetService.getAssetByCode(assetCode).map(ResponseEntity::ok).orElse(ResponseEntity.notFound().build());
    }

    @PostMapping(value = "/upload", consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
    public ResponseEntity<MediaAsset> uploadMedia(@RequestParam("file") MultipartFile file) throws IOException {

        MediaAsset uploadedAsset = mediaAssetService.uploadMedia(file);

        return ResponseEntity.ok(uploadedAsset);
    }
}
