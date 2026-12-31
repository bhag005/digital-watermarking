package com.audiotrack.repository;

import com.audiotrack.beans.AssetDelivery;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.util.List;
import java.util.Optional;

@Repository
public interface AssetDeliveryRepository extends JpaRepository<AssetDelivery, Long> {

    Optional<AssetDelivery> findByDeliveryCode(String deliveryCode);

    List<AssetDelivery> findByPartnerId(Long partnerId);

    List<AssetDelivery> findByMediaAssetId(Long assetId);

    @Query("""
            SELECT ad FROM AssetDelivery ad
            JOIN FETCH ad.mediaAsset
            JOIN FETCH ad.partner
            """)
    List<AssetDelivery> findAllWithDetails();

    @Query("""
            SELECT ad FROM AssetDelivery ad
            JOIN FETCH ad.mediaAsset
            JOIN FETCH ad.partner
            WHERE ad.id = :id
            """)
    Optional<AssetDelivery> findByIdWithDetails(@Param("id") Long id);
}
