package com.audiotrack.service;

import com.audiotrack.beans.MediaAsset;
import com.audiotrack.repository.MediaAssetRepository;

import org.springframework.stereotype.Service;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

@Service
public class MediaAssetService {

    private final MediaAssetRepository mediaAssetRepository;
    private final MediaStorageService mediaStorageService;

    public MediaAssetService(MediaAssetRepository mediaAssetRepository, MediaStorageService mediaStorageService) {

        this.mediaAssetRepository = mediaAssetRepository;
        this.mediaStorageService = mediaStorageService;
    }

    public List<MediaAsset> getAllAssets() {
        return mediaAssetRepository.findAll();
    }

    public Optional<MediaAsset> getAssetById(Long id) {
        return mediaAssetRepository.findById(id);
    }

    public Optional<MediaAsset> getAssetByCode(String assetCode) {
        return mediaAssetRepository.findByAssetCode(assetCode);
    }

    public MediaAsset uploadMedia(MultipartFile file) throws IOException {

        if (file == null || file.isEmpty()) {
            throw new IllegalArgumentException("Media file is required");
        }

        String originalFileName = file.getOriginalFilename();

        String storedFileName = mediaStorageService.storeOriginalMedia(file);

        String extension = originalFileName.substring(originalFileName.lastIndexOf('.') + 1).toUpperCase();

        String mediaType;

        if (List.of(
                "JPG", "JPEG", "PNG", "WEBP",
                "BMP", "TIF", "TIFF", "GIF"
        ).contains(extension)) {

            mediaType = "IMAGE";

        } else if (List.of(
                "MP3", "WAV", "M4A", "AAC",
                "FLAC", "OGG", "WMA", "AIFF", "AIF"
        ).contains(extension)) {

            mediaType = "AUDIO";

        } else if (List.of(
                "MP4", "MOV", "AVI", "MKV",
                "WEBM", "MPEG", "MPG", "M4V"
        ).contains(extension)) {

            mediaType = "VIDEO";

        } else {
            throw new IllegalArgumentException("Unsupported media format: " + extension);
        }

        MediaAsset asset = new MediaAsset();

        asset.setAssetCode("AST-" + UUID.randomUUID().toString().toUpperCase());

        // Preserve the user's original filename for display.
        asset.setOriginalFileName(originalFileName);

        // Keep the unique internal storage filename for file retrieval.
        asset.setStoredFileName(storedFileName);

        asset.setMediaType(mediaType);
        asset.setFileFormat(extension);
        asset.setFileSize(file.getSize());
        asset.setFilePath(storedFileName);
        asset.setStatus("UPLOADED");

        return mediaAssetRepository.save(asset);
    }
}
