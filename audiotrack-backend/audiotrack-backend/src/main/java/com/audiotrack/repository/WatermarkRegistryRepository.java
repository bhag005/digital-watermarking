package com.audiotrack.repository;

import com.audiotrack.beans.WatermarkRegistry;
import com.audiotrack.beans.AssetDelivery;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.Optional;

@Repository
public interface WatermarkRegistryRepository
        extends JpaRepository<WatermarkRegistry, Long> {

    Optional<WatermarkRegistry> findByWatermarkCode(String watermarkCode);

    Optional<WatermarkRegistry> findByAssetDelivery(AssetDelivery assetDelivery);

    boolean existsByAssetDelivery(AssetDelivery assetDelivery);

    Optional<WatermarkRegistry> findByPayloadHash(String payloadHash);
}
