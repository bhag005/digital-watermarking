package com.audiotrack.service;

import org.springframework.stereotype.Service;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.util.HexFormat;

@Service
public class WatermarkPayloadService {

    private final SecureRandom secureRandom = new SecureRandom();

    // Generate a unique 32-bit hexadecimal payload
    public String generatePayload() {

        int payload = secureRandom.nextInt();

        return String.format("%08X", payload);
    }

    // Generate SHA-256 hash
    public String generatePayloadHash(String payload) {

        try {
            MessageDigest digest = MessageDigest.getInstance("SHA-256");

            byte[] hash = digest.digest(payload.getBytes(StandardCharsets.UTF_8));

            return HexFormat.of().formatHex(hash);

        } catch (Exception exception) {
            throw new IllegalStateException("Unable to generate payload hash", exception);
        }
    }
}
