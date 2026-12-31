package com.audiotrack.service;

import com.audiotrack.config.AudioStorageProperties;
import org.springframework.stereotype.Service;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.nio.file.StandardCopyOption;
import java.util.UUID;

@Service
public class AudioStorageService {

    private final Path originalStorageLocation;

    public AudioStorageService(AudioStorageProperties properties) throws IOException {

        this.originalStorageLocation = Paths.get(properties.getOriginalStoragePath()).toAbsolutePath().normalize();

        Files.createDirectories(originalStorageLocation);
    }

    public String storeOriginalAudio(MultipartFile file) throws IOException {

        if (file == null || file.isEmpty()) {
            throw new IllegalArgumentException("Audio file cannot be empty");
        }

        String originalFileName = file.getOriginalFilename();

        if (originalFileName == null || originalFileName.isBlank()) {
            throw new IllegalArgumentException("Invalid audio filename");
        }

        String extension = originalFileName.substring(originalFileName.lastIndexOf('.') + 1).toLowerCase();

        if (!extension.matches("mp3|wav|flac|m4a|ogg")) {
            throw new IllegalArgumentException("Unsupported audio format: " + extension);
        }

        String storedFileName = UUID.randomUUID() + "." + extension;

        Path destination = originalStorageLocation.resolve(storedFileName).normalize();

        if (!destination.startsWith(originalStorageLocation)) {
            throw new IllegalArgumentException("Invalid file path");
        }

        Files.copy(file.getInputStream(), destination, StandardCopyOption.REPLACE_EXISTING);

        return storedFileName;
    }

    public Path getOriginalAudioPath(String storedFileName) {

        Path filePath = originalStorageLocation.resolve(storedFileName).normalize();

        if (!filePath.startsWith(originalStorageLocation)) {
            throw new IllegalArgumentException("Invalid file path");
        }

        if (!Files.exists(filePath)) {
            throw new IllegalArgumentException("Audio file not found");
        }

        return filePath;
    }
}
