package com.audiotrack.service;

import org.springframework.core.io.FileSystemResource;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Service;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.util.MultiValueMap;
import org.springframework.web.client.RestClient;

import java.nio.file.Path;
import java.util.Map;

@Service
public class MediaGuardEngineService {

    private final RestClient restClient;

    public MediaGuardEngineService(RestClient mediaGuardRestClient) {
        this.restClient = mediaGuardRestClient;
    }

    public String checkEngineHealth() {
        return restClient.get().uri("/health").retrieve().body(String.class);
    }

    // Image watermark embedding

    public byte[] embedImageWatermark(Path inputPath, String payload) {

        MultiValueMap<String, Object> body = new LinkedMultiValueMap<>();

        body.add("file", new FileSystemResource(inputPath));
        body.add("payload", payload);

        String extension = org.springframework.util.StringUtils.getFilenameExtension(inputPath.getFileName().toString());

        if (extension == null || extension.isBlank()) {
            throw new IllegalArgumentException("Image extension is missing");
        }

        body.add("output_format", extension.toLowerCase());

        return restClient.post().uri("/watermarks/image/embed").contentType(MediaType.MULTIPART_FORM_DATA).body(body).retrieve().body(byte[].class);
    }

    // Audio watermark embedding
    public byte[] embedAudioWatermark(Path inputPath, String payload) {
        MultiValueMap<String, Object> body = new LinkedMultiValueMap<>();
        body.add("file", new FileSystemResource(inputPath));
        body.add("payload", payload);

        return restClient.post().uri("/watermarks/audio/embed").contentType(MediaType.MULTIPART_FORM_DATA).body(body).retrieve().body(byte[].class);
    }

    // Audio watermark extraction
//    public String extractAudioWatermark(Path inputPath) {
//        MultiValueMap<String, Object> body = new LinkedMultiValueMap<>();
//        body.add("file", new FileSystemResource(inputPath));
//
//        Map response = restClient.post().uri("/watermarks/audio/extract").contentType(MediaType.MULTIPART_FORM_DATA).body(body).retrieve().body(Map.class);
//
//        if (response == null || response.get("payload") == null) {
//            throw new IllegalStateException("Python engine did not return an extracted watermark payload");
//        }
//
//        return response.get("payload").toString();
//    }
// Audio watermark extraction
    public String extractAudioWatermark(Path inputPath) {

        System.out.println("========== AUDIO EXTRACTION DEBUG ==========");
        System.out.println("Input file path: " + inputPath);
        System.out.println("Input file name: " + inputPath.getFileName());
        System.out.println("Input extension: " +
                org.springframework.util.StringUtils
                        .getFilenameExtension(inputPath.getFileName().toString()));
        System.out.println("============================================");

        MultiValueMap<String, Object> body = new LinkedMultiValueMap<>();

        FileSystemResource resource = new FileSystemResource(inputPath);

        System.out.println("Resource filename: " + resource.getFilename());

        body.add("file", resource);

        Map response = restClient.post()
                .uri("/watermarks/audio/extract")
                .contentType(MediaType.MULTIPART_FORM_DATA)
                .body(body)
                .retrieve()
                .body(Map.class);

        if (response == null || response.get("payload") == null) {
            throw new IllegalStateException(
                    "Python engine did not return an extracted watermark payload"
            );
        }

        return response.get("payload").toString();
    }
    // Video watermark embedding (picture + soundtrack)
    // Streamed straight to a file: videos can be several GB, far too big for a byte[].
    public void embedVideoWatermark(Path inputPath, String payload, Path outputPath) {
        MultiValueMap<String, Object> body = new LinkedMultiValueMap<>();
        body.add("file", new FileSystemResource(inputPath));
        body.add("payload", payload);

        restClient.post().uri("/watermarks/video/embed").contentType(MediaType.MULTIPART_FORM_DATA).body(body).exchange((request, response) -> {

            if (response.getStatusCode().isError()) {
                throw new IllegalStateException("Video watermarking failed in the engine: " + new String(response.getBody().readNBytes(2000), java.nio.charset.StandardCharsets.UTF_8));
            }

            try (java.io.InputStream in = response.getBody()) {
                java.nio.file.Files.copy(in, outputPath, java.nio.file.StandardCopyOption.REPLACE_EXISTING);
            }

            return null;
        });
    }

    // Video watermark extraction
    public String extractVideoWatermark(Path inputPath) {
        MultiValueMap<String, Object> body = new LinkedMultiValueMap<>();
        body.add("file", new FileSystemResource(inputPath));

        Map response = restClient.post().uri("/watermarks/video/extract").contentType(MediaType.MULTIPART_FORM_DATA).body(body).retrieve().body(Map.class);

        if (response == null || response.get("payload") == null) {
            throw new IllegalStateException("Python engine did not return an extracted video watermark payload");
        }

        return response.get("payload").toString();
    }

    // Image watermark extraction
    public String extractImageWatermark(Path inputPath) {

        MultiValueMap<String, Object> body = new LinkedMultiValueMap<>();

        body.add("file", new FileSystemResource(inputPath));

        Map response = restClient.post().uri("/watermarks/image/extract").contentType(MediaType.MULTIPART_FORM_DATA).body(body).retrieve().body(Map.class);

        if (response == null || response.get("payload") == null) {
            throw new IllegalStateException("Python engine did not return an extracted image watermark payload");
        }

        return response.get("payload").toString();
    }
}
