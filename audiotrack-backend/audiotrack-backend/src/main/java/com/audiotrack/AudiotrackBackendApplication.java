package com.audiotrack;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

@SpringBootApplication
public class AudiotrackBackendApplication {

	public static void main(String[] args) {
		SpringApplication.run(AudiotrackBackendApplication.class, args);
        System.out.println("Audiotrack Backend Application started successfully.");
	}

}
