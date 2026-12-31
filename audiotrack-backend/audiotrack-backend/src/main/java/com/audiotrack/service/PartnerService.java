package com.audiotrack.service;

import com.audiotrack.beans.Partner;
import com.audiotrack.repository.PartnerRepository;

import org.springframework.stereotype.Service;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

@Service
public class PartnerService {

    private final PartnerRepository partnerRepository;
    private final AuditLogService auditLogService;

    public PartnerService(PartnerRepository partnerRepository, AuditLogService auditLogService) {
        this.partnerRepository = partnerRepository;
        this.auditLogService = auditLogService;
    }

    public Partner createPartner(Partner partner) {

        if (partner.getPartnerName() == null || partner.getPartnerName().isBlank()) {
            throw new IllegalArgumentException("Partner name is required");
        }

        partner.setPartnerCode("PTR-" + UUID.randomUUID().toString().substring(0, 8).toUpperCase());

        partner.setStatus("ACTIVE");

        Partner savedPartner = partnerRepository.save(partner);

        auditLogService.log("PARTNER_CREATED", "Partner " + savedPartner.getPartnerName() + " created successfully. Partner code: " + savedPartner.getPartnerCode(), "PARTNER", savedPartner.getId());

        return savedPartner;
    }

    public List<Partner> getAllPartners() {
        return partnerRepository.findAll();
    }

    public Optional<Partner> getPartnerById(Long id) {
        return partnerRepository.findById(id);
    }

    public Optional<Partner> getPartnerByCode(String partnerCode) {
        return partnerRepository.findByPartnerCode(partnerCode);
    }
}
