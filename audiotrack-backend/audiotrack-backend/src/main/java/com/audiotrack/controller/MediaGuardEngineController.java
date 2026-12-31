
package com.audiotrack.controller;

import com.audiotrack.service.MediaGuardEngineService;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/mediaguard")
public class MediaGuardEngineController {

    private final MediaGuardEngineService engineService;

    public MediaGuardEngineController(MediaGuardEngineService engineService) {
        this.engineService = engineService;
    }

    @GetMapping("/health")
    public String checkEngineHealth() {
        return engineService.checkEngineHealth();
    }
}

