
package com.audiotrack.config;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;

@Component
public class AudioStorageProperties {

    @Value("${audiotrack.storage.original}")
    private String originalStoragePath;

    @Value("${audiotrack.storage.watermarked}")
    private String watermarkedStoragePath;

    public String getOriginalStoragePath() {
        return originalStoragePath;
    }

    public String getWatermarkedStoragePath() {
        return watermarkedStoragePath;
    }
}
