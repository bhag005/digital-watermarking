package com.audiotrack.repository;

import com.audiotrack.beans.MediaAsset;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.Optional;

@Repository
public interface MediaAssetRepository extends JpaRepository<MediaAsset, Long> {

    Optional<MediaAsset> findByAssetCode(String assetCode);

    boolean existsByAssetCode(String assetCode);
}
