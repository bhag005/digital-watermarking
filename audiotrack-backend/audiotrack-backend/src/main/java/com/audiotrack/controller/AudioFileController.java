package com.audiotrack.controller;

import com.audiotrack.beans.AudioFile;
import com.audiotrack.service.AudioFileService;

import com.audiotrack.service.AudioStorageService;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import org.springframework.http.MediaType;
import org.springframework.web.multipart.MultipartFile;
import org.springframework.web.bind.annotation.RequestParam;

import java.io.IOException;

import org.springframework.core.io.Resource;
import org.springframework.core.io.UrlResource;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;

import java.nio.file.Path;

import java.util.List;

@RestController
@RequestMapping("/api/audio")
public class AudioFileController {

    private final AudioFileService audioFileService;
    private final AudioStorageService audioStorageService;

    public AudioFileController(AudioFileService audioFileService, AudioStorageService audioStorageService) {
        this.audioFileService = audioFileService;
        this.audioStorageService = audioStorageService;
    }

    // Get all audio files
    @GetMapping
    public ResponseEntity<List<AudioFile>> getAllAudioFiles() {
        return ResponseEntity.ok(audioFileService.getAllAudioFiles());
    }

    // Get audio by ID
    @GetMapping("/{id}")
    public ResponseEntity<AudioFile> getAudioById(@PathVariable Long id) {
        return audioFileService.getAudioById(id).map(ResponseEntity::ok).orElse(ResponseEntity.notFound().build());
    }

    // Get audio by unique audio code
    @GetMapping("/code/{audioCode}")
    public ResponseEntity<AudioFile> getAudioByCode(@PathVariable String audioCode) {

        return audioFileService.getAudioByCode(audioCode).map(ResponseEntity::ok).orElse(ResponseEntity.notFound().build());
    }


    @PostMapping(value = "/upload", consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
    public ResponseEntity<AudioFile> uploadAudio(@RequestParam("file") MultipartFile file) throws IOException {

        AudioFile savedAudio = audioFileService.uploadAudio(file);

        return ResponseEntity.ok(savedAudio);
    }


    @GetMapping("/{id}/download")
    public ResponseEntity<Resource> downloadAudio(@PathVariable Long id) throws IOException {

        AudioFile audio = audioFileService.getAudioById(id).orElseThrow(() -> new IllegalArgumentException("Audio not found: " + id));

        Path filePath = audioStorageService.getOriginalAudioPath(audio.getStoredFileName());

        Resource resource = new UrlResource(filePath.toUri());

        return ResponseEntity.ok().contentType(MediaType.APPLICATION_OCTET_STREAM).header(HttpHeaders.CONTENT_DISPOSITION, "attachment; filename=\"" + audio.getOriginalFileName() + "\"").body(resource);
    }


    @GetMapping("/{id}/play")
    public ResponseEntity<Resource> playAudio(@PathVariable Long id) throws IOException {

        AudioFile audio = audioFileService.getAudioById(id).orElseThrow(() -> new IllegalArgumentException("Audio not found: " + id));

        Path filePath = audioStorageService.getOriginalAudioPath(audio.getStoredFileName());

        Resource resource = new UrlResource(filePath.toUri());

        MediaType mediaType = switch (audio.getFileFormat().toUpperCase()) {
            case "MP3" -> MediaType.parseMediaType("audio/mpeg");
            case "WAV" -> MediaType.parseMediaType("audio/wav");
            case "OGG" -> MediaType.parseMediaType("audio/ogg");
            default -> MediaType.APPLICATION_OCTET_STREAM;
        };

        return ResponseEntity.ok().contentType(mediaType).header(HttpHeaders.CONTENT_DISPOSITION, "inline").body(resource);
    }

}