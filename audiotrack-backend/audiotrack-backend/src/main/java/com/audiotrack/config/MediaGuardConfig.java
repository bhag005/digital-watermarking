
package com.audiotrack.config;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.web.client.RestClient;

@Configuration
public class MediaGuardConfig {

    @Bean
    public RestClient mediaGuardRestClient(
            @Value("${mediaguard.engine.url}") String engineUrl) {

        return RestClient.builder()
                .baseUrl(engineUrl)
                .build();
    }
}

