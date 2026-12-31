package com.audiotrack.controller;

import com.audiotrack.beans.Partner;
import com.audiotrack.service.PartnerService;

import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("/api/partners")
public class PartnerController {

    private final PartnerService partnerService;

    public PartnerController(PartnerService partnerService) {
        this.partnerService = partnerService;
    }

    @PostMapping
    public ResponseEntity<Partner> createPartner(@RequestBody Partner partner) {

        Partner createdPartner = partnerService.createPartner(partner);

        return ResponseEntity.ok(createdPartner);
    }

    @GetMapping
    public ResponseEntity<List<Partner>> getAllPartners() {
        return ResponseEntity.ok(partnerService.getAllPartners());
    }

    @GetMapping("/{id}")
    public ResponseEntity<Partner> getPartnerById(@PathVariable Long id) {

        return partnerService.getPartnerById(id).map(ResponseEntity::ok).orElse(ResponseEntity.notFound().build());
    }

    @GetMapping("/code/{partnerCode}")
    public ResponseEntity<Partner> getPartnerByCode(@PathVariable String partnerCode) {

        return partnerService.getPartnerByCode(partnerCode).map(ResponseEntity::ok).orElse(ResponseEntity.notFound().build());
    }
}
