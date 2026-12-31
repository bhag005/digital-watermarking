package com.audiotrack.service;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.nio.file.StandardCopyOption;
import java.util.Set;

@Service
public class MediaStorageService {

    private static final Set<String> ALLOWED_FORMATS = Set.of(
            // Images
            "jpg", "jpeg", "png", "webp", "bmp", "tif", "tiff", "gif",

            // Audio
            "mp3", "wav", "m4a", "aac", "flac", "ogg", "wma", "aiff", "aif",

            // Video - upload support only for now
            "mp4", "mov", "avi", "mkv", "webm", "mpeg", "mpg", "m4v"
    );

    private static final Set<String> WATERMARKED_FORMATS = Set.of(
            // Images
            "png", "jpg", "jpeg", "webp", "bmp", "tif", "tiff","gif",

            // Audio
            "wav", "mp3", "m4a", "aac", "flac", "ogg", "wma", "aiff", "aif",

            // Video
            "mp4", "mkv", "mov", "webm", "avi"
    );

    private final Path originalStorageLocation;
    private final Path watermarkedStorageLocation;

    public MediaStorageService(@Value("${audiotrack.storage.original}") String storagePath, @Value("${audiotrack.storage.watermarked}") String watermarkedStoragePath) throws IOException {

        this.originalStorageLocation = Paths.get(storagePath).toAbsolutePath().normalize();

        this.watermarkedStorageLocation = Paths.get(watermarkedStoragePath).toAbsolutePath().normalize();

        Files.createDirectories(originalStorageLocation);
        Files.createDirectories(watermarkedStorageLocation);
    }

    public String storeOriginalMedia(MultipartFile file) throws IOException {

        if (file == null || file.isEmpty()) {
            throw new IllegalArgumentException("Media file cannot be empty");
        }

        String originalFileName = file.getOriginalFilename();

        if (originalFileName == null || originalFileName.isBlank() || originalFileName.contains("/") || originalFileName.contains("\\")) {
            throw new IllegalArgumentException("Invalid filename");
        }

        int dotIndex = originalFileName.lastIndexOf('.');

        if (dotIndex <= 0 || dotIndex == originalFileName.length() - 1) {
            throw new IllegalArgumentException("Invalid file extension");
        }

        String extension = originalFileName.substring(dotIndex + 1).toLowerCase();

        if (!ALLOWED_FORMATS.contains(extension)) {
            throw new IllegalArgumentException("Unsupported media format: " + extension);
        }

        String baseName = originalFileName.substring(0, dotIndex);
        String storedFileName = originalFileName;
        int counter = 2;

        while (Files.exists(originalStorageLocation.resolve(storedFileName))) {

            storedFileName = baseName + "_" + counter + "." + extension;
            counter++;
        }

        Path destination = originalStorageLocation.resolve(storedFileName).normalize();

        if (!destination.startsWith(originalStorageLocation)) {
            throw new IllegalArgumentException("Invalid file path");
        }

        Files.copy(file.getInputStream(), destination);

        return storedFileName;
    }

    public Path getOriginalMediaPath(String storedFileName) {

        Path filePath = originalStorageLocation.resolve(storedFileName).normalize();

        if (!filePath.startsWith(originalStorageLocation) || !Files.isRegularFile(filePath)) {
            throw new IllegalArgumentException("Media file not found");
        }

        return filePath;
    }

    public String storeWatermarkedMedia(byte[] watermarkedBytes, String originalFileName, String watermarkCode, String extension) throws IOException {

        if (watermarkedBytes == null || watermarkedBytes.length == 0) {
            throw new IllegalArgumentException("Watermarked media cannot be empty");
        }

        Path destination = allocateWatermarkedPath(originalFileName, watermarkCode, extension);

        Files.copy(new java.io.ByteArrayInputStream(watermarkedBytes), destination);

        return destination.getFileName().toString();
    }

    // Large files (video): move an already-written file into place.
    public String storeWatermarkedMedia(Path watermarkedFile, String originalFileName, String watermarkCode, String extension) throws IOException {

        if (watermarkedFile == null || !Files.isRegularFile(watermarkedFile) || Files.size(watermarkedFile) == 0) {
            throw new IllegalArgumentException("Watermarked media cannot be empty");
        }

        Path destination = allocateWatermarkedPath(originalFileName, watermarkCode, extension);

        Files.move(watermarkedFile, destination);

        return destination.getFileName().toString();
    }

    private Path allocateWatermarkedPath(String originalFileName, String watermarkCode, String extension) {

        if (originalFileName == null || originalFileName.isBlank() || originalFileName.contains("/") || originalFileName.contains("\\")) {
            throw new IllegalArgumentException("Invalid original filename");
        }

        if (watermarkCode == null || watermarkCode.isBlank()) {
            throw new IllegalArgumentException("Watermark code is required");
        }

        if (extension == null || extension.isBlank()) {
            throw new IllegalArgumentException("File extension is required");
        }

        extension = extension.toLowerCase();

        if (!WATERMARKED_FORMATS.contains(extension)) {
            throw new IllegalArgumentException("Unsupported watermarked format: " + extension);
        }

        int dotIndex = originalFileName.lastIndexOf('.');

        if (dotIndex <= 0) {
            throw new IllegalArgumentException("Invalid original filename");
        }

        String baseName = originalFileName.substring(0, dotIndex);
        String storedFileName = baseName + "." + extension;
        int counter = 2;

        while (Files.exists(watermarkedStorageLocation.resolve(storedFileName))) {

            storedFileName = baseName + "_" + counter + "." + extension;
            counter++;
        }

        Path destination = watermarkedStorageLocation.resolve(storedFileName).normalize();

        if (!destination.startsWith(watermarkedStorageLocation)) {
            throw new IllegalArgumentException("Invalid file path");
        }

        return destination;
    }
}
