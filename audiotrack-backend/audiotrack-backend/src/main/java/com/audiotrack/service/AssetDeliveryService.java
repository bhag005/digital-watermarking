package com.audiotrack.service;

import com.audiotrack.beans.AssetDelivery;
import com.audiotrack.beans.MediaAsset;
import com.audiotrack.beans.Partner;

import com.audiotrack.repository.AssetDeliveryRepository;
import com.audiotrack.repository.MediaAssetRepository;
import com.audiotrack.repository.PartnerRepository;

import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

@Service
public class AssetDeliveryService {

    private final AssetDeliveryRepository deliveryRepository;
    private final MediaAssetRepository mediaAssetRepository;
    private final PartnerRepository partnerRepository;
    private final AuditLogService auditLogService;

    public AssetDeliveryService(AssetDeliveryRepository deliveryRepository, MediaAssetRepository mediaAssetRepository, PartnerRepository partnerRepository, AuditLogService auditLogService) {
        this.deliveryRepository = deliveryRepository;
        this.mediaAssetRepository = mediaAssetRepository;
        this.partnerRepository = partnerRepository;
        this.auditLogService = auditLogService;
    }

    @Transactional
    public AssetDelivery createDelivery(Long assetId, Long partnerId) {

        MediaAsset mediaAsset = mediaAssetRepository.findById(assetId).orElseThrow(() -> new IllegalArgumentException("Media asset not found"));

        Partner partner = partnerRepository.findById(partnerId).orElseThrow(() -> new IllegalArgumentException("Partner not found"));

        if (!"ACTIVE".equalsIgnoreCase(partner.getStatus())) {
            throw new IllegalArgumentException("Partner is not active");
        }

        AssetDelivery delivery = new AssetDelivery();

        delivery.setDeliveryCode("DLV-" + UUID.randomUUID().toString().substring(0, 8).toUpperCase());

        delivery.setMediaAsset(mediaAsset);
        delivery.setPartner(partner);
        delivery.setStatus("PENDING");

        AssetDelivery savedDelivery = deliveryRepository.save(delivery);

        // Save delivery creation activity in audit_logs
        auditLogService.log("DELIVERY_CREATED", "Delivery " + savedDelivery.getDeliveryCode() + " created for media asset " + mediaAsset.getAssetCode() + " and partner " + partner.getPartnerName(), "DELIVERY", savedDelivery.getId());

        return savedDelivery;
    }

    public List<AssetDelivery> getAllDeliveries() {
        return deliveryRepository.findAllWithDetails();
    }

    public Optional<AssetDelivery> getDeliveryById(Long id) {
        return deliveryRepository.findByIdWithDetails(id);
    }

    public List<AssetDelivery> getDeliveriesByPartner(Long partnerId) {
        return deliveryRepository.findByPartnerId(partnerId);
    }

    public List<AssetDelivery> getDeliveriesByAsset(Long assetId) {
        return deliveryRepository.findByMediaAssetId(assetId);
    }
}
