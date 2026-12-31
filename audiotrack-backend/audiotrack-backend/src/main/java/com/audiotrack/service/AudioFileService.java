package com.audiotrack.service;

import com.audiotrack.beans.AudioFile;
import com.audiotrack.beans.MediaAsset;

import com.audiotrack.repository.AudioFileRepository;
import com.audiotrack.repository.MediaAssetRepository;

import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

@Service
@Transactional
public class AudioFileService {

    private final AudioFileRepository audioFileRepository;
    private final MediaAssetRepository mediaAssetRepository;
    private final AudioStorageService audioStorageService;
    private final AuditLogService auditLogService;

    public AudioFileService(AudioFileRepository audioFileRepository, MediaAssetRepository mediaAssetRepository, AudioStorageService audioStorageService, AuditLogService auditLogService) {
        this.audioFileRepository = audioFileRepository;
        this.mediaAssetRepository = mediaAssetRepository;
        this.audioStorageService = audioStorageService;
        this.auditLogService = auditLogService;
    }

    public AudioFile uploadAudio(MultipartFile file) throws IOException {

        if (file == null || file.isEmpty()) {
            throw new IllegalArgumentException("Audio file cannot be empty");
        }

        String audioCode = "AUD-" + UUID.randomUUID().toString().substring(0, 8).toUpperCase();

        String storedFileName = audioStorageService.storeOriginalAudio(file);

        try {

            Path originalPath = audioStorageService.getOriginalAudioPath(storedFileName);

            String extension = storedFileName.substring(storedFileName.lastIndexOf('.') + 1).toUpperCase();

            // 1. Save in existing audio_files table
            AudioFile audio = new AudioFile();

            audio.setAudioCode(audioCode);
            audio.setOriginalFileName(file.getOriginalFilename());
            audio.setStoredFileName(storedFileName);
            audio.setFileFormat(extension);
            audio.setFileSize(file.getSize());
            audio.setFilePath(originalPath.toString());
            audio.setStatus("UPLOADED");

            AudioFile savedAudio = audioFileRepository.save(audio);

            // 2. Save in MediaGuard media_assets table
            MediaAsset mediaAsset = new MediaAsset();

            mediaAsset.setAssetCode("AST-" + UUID.randomUUID().toString().substring(0, 8).toUpperCase());

            mediaAsset.setOriginalFileName(file.getOriginalFilename());
            mediaAsset.setStoredFileName(storedFileName);
            mediaAsset.setMediaType("AUDIO");
            mediaAsset.setFileFormat(extension);
            mediaAsset.setFileSize(file.getSize());
            mediaAsset.setFilePath(originalPath.toString());
            mediaAsset.setStatus("UPLOADED");

            MediaAsset savedMediaAsset = mediaAssetRepository.save(mediaAsset);

            // 3. Save upload activity in audit_logs table
            auditLogService.log("MEDIA_ASSET_UPLOADED", "Audio file " + savedMediaAsset.getOriginalFileName() + " uploaded successfully. Asset code: " + savedMediaAsset.getAssetCode(), "MEDIA_ASSET", savedMediaAsset.getId());

            return savedAudio;

        } catch (RuntimeException exception) {

            Files.deleteIfExists(audioStorageService.getOriginalAudioPath(storedFileName));

            throw exception;
        }
    }

    @Transactional(readOnly = true)
    public List<AudioFile> getAllAudioFiles() {
        return audioFileRepository.findAll();
    }

    @Transactional(readOnly = true)
    public Optional<AudioFile> getAudioById(Long id) {
        return audioFileRepository.findById(id);
    }

    @Transactional(readOnly = true)
    public Optional<AudioFile> getAudioByCode(String audioCode) {
        return audioFileRepository.findByAudioCode(audioCode);
    }

    public AudioFile updateAudio(Long id, AudioFile updatedAudio) {

        AudioFile existingAudio = audioFileRepository.findById(id).orElseThrow(() -> new IllegalArgumentException("Audio not found: " + id));

        existingAudio.setOriginalFileName(updatedAudio.getOriginalFileName());

        existingAudio.setFileFormat(updatedAudio.getFileFormat());

        return audioFileRepository.save(existingAudio);
    }

    public void deleteAudio(Long id) {

        AudioFile existingAudio = audioFileRepository.findById(id).orElseThrow(() -> new IllegalArgumentException("Audio not found: " + id));

        try {

            Path filePath = audioStorageService.getOriginalAudioPath(existingAudio.getStoredFileName());

            Files.deleteIfExists(filePath);

        } catch (IOException exception) {

            throw new RuntimeException("Unable to delete audio file", exception);
        }

        audioFileRepository.delete(existingAudio);
    }
}
