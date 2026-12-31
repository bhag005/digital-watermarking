
package com.audiotrack.service;

import java.security.SecureRandom;
import java.util.Base64;

public class PayloadKeyGenerator {

    public static void main(String[] args) {

        byte[] key = new byte[32];

        new SecureRandom().nextBytes(key);

        String encodedKey =
                Base64.getEncoder().encodeToString(key);

        System.out.println("AES-256 Key:");
        System.out.println(encodedKey);

        System.out.println("Decoded key length: "
                + Base64.getDecoder().decode(encodedKey).length);
    }
}
